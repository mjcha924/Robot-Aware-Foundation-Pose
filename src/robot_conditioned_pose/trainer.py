"""Training on cached frozen visual tokens; rendering stays outside autograd."""
import json
import random
import time
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader
from .model import RobotConditionedRefiner, CAD_INPUT_POINTS, architecture, checkpoint_architecture
from .geometry import decode_pose, pose_loss
from .data import FeatureDataset, DenseCadDataset, collate, check_splits, AnchorBatchSampler, MixedCandidateDataset
from .contracts import portable_provenance
from .provenance import source_snapshot
from .robot_controls import TRAINING_VIEWS


class CachedHeads(nn.Module):
    """Exact head architecture of pinned upstream RefineNet (axis_angle only).

    Loaded strictly from upstream state_dict; no fabricated pretrained weights.
    """
    def __init__(self):
        super().__init__()
        self.encodeA = nn.Identity()
        self.encodeAB = nn.Identity()
        for name in ('trans_head', 'rot_head'):
            setattr(self, name, nn.Sequential(nn.TransformerEncoderLayer(
                d_model=512, nhead=4, dim_feedforward=512, batch_first=True), nn.Linear(512, 3)))


def device_batch(batch, device):
    return {k: [v.to(device) for v in value] if k == 'symmetries' else value.to(device)
            for k, value in batch.items()}


def batch_loss(model, b, cfg, options=None, parts=None):
    """Surface loss (the selection metric). options (training only) adds the ablation terms:
    rotation_weight * diameter * geodesic angle (min over declared symmetries), and
    aux_weight * smoothL1(aux prediction, robot-object proximity at the target pose) in metres."""
    output = model.forward_tokens(b['visual'], b['points'])
    pose = decode_pose(output, b['hypothesis'], b['diameter'], cfg)
    surface = pose_loss(pose, b['target'], b['cad'], b['symmetries'])
    loss = surface
    if parts is not None:
        parts['surface'] = parts.get('surface', 0.) + surface.item() * len(pose)
    if options and options.get('rotation_weight', 0) > 0:
        rot = torch.stack([rotation_angle(p[:3, :3], g, s) for p, g, s in zip(pose, b['target'], b['symmetries'])])
        term = options['rotation_weight'] * (b['diameter'] * rot).mean()
        loss = loss + term
        if parts is not None:
            parts['rotation_deg'] = parts.get('rotation_deg', 0.) + float(torch.rad2deg(rot.detach()).sum())
    if options and options.get('aux_weight', 0) > 0:
        target = robot_object_proximity(b['points'], b['hypothesis'], b['target'], b['cad'], b['diameter'])
        term = options['aux_weight'] * nn.functional.smooth_l1_loss(output['aux'], target, beta=.005)
        loss = loss + term
        if parts is not None:
            parts['aux_abs_m'] = parts.get('aux_abs_m', 0.) + float((output['aux'].detach() - target).abs().sum())
    return loss


def rotation_angle(predicted, target, symmetries):
    """Geodesic angle (rad) between predicted rotation and the nearest symmetry-equivalent target.
    Chordal form 2*asin(|R1-R2|_F / (2*sqrt(2))) is differentiable at 0 with the eps."""
    equivalent = (target[None] @ symmetries)[:, :3, :3]
    chord = torch.sqrt(((predicted[None] - equivalent) ** 2).sum((-1, -2)) + 1e-12)
    return (2 * torch.asin((chord / (2 * 2 ** .5)).clamp(max=1.))).min()


@torch.no_grad()
def robot_object_proximity(points, hypothesis, target, cad, diameter, clamp=1.):
    """Training label from the cache only: min distance (m) between the robot rows and the CAD
    points at the TARGET pose, both in the hypothesis frame; clamped at `clamp` diameters."""
    out = []
    for pts, h, g, c, d in zip(points, hypothesis, target, cad, diameter):
        robot = pts[pts[:, 9] == 1, :3] * d
        if not len(robot):
            raise ValueError('proximity label needs robot rows')
        rel = torch.linalg.inv(h) @ g
        obj = c @ rel[:3, :3].T + rel[:3, 3]
        out.append(torch.cdist(robot[None], obj[None])[0].min().clamp(max=clamp * d))
    return torch.stack(out).float()


def numpy_state():
    name, keys, pos, has_gauss, cached = np.random.get_state()
    return [name, keys.tolist(), int(pos), int(has_gauss), float(cached)]  # weights_only-loadable


def gate_summary(rows):
    """Statistics of detached per-sample gate logs (no RNG, no graph)."""
    if not rows:
        return {}
    m = np.concatenate([r['m'] for r in rows]); ratio = np.concatenate([r['residual_ratio'] for r in rows])
    out = dict(m_mean=float(m.mean()), m_std=float(m.std()), ratio_mean=float(ratio.mean()), ratio_p95=float(np.percentile(ratio, 95)))
    if rows[0]['g'] is not None:
        g = np.concatenate([r['g'] for r in rows])
        out.update(g_mean=float(g.mean()), g_std=float(g.std()), g_p05=float(np.percentile(g, 5)), g_p50=float(np.median(g)),
                   g_p95=float(np.percentile(g, 95)), g_below_005=float((g < .05).mean()), g_above_095=float((g > .95).mean()))
    return out


def parameter_counts(model):
    """Parameter counts of the robot-conditioned model (encoder / all trainable / total)."""
    count = lambda ps: int(sum(p.numel() for p in ps))
    return dict(point_encoder=count(model.robot_encoder.parameters()),
                trainable=count(p for p in model.parameters() if p.requires_grad),
                total=count(model.parameters()))


def open_tensorboard(root, enabled):
    """Optional TensorBoard writer under <output>/tensorboard; logging only.

    Never changes training: if the package is missing, warn and continue.
    metrics.jsonl stays the authoritative record.
    """
    if not enabled:
        return None
    try:
        from torch.utils.tensorboard import SummaryWriter
    except ImportError:
        print('TensorBoard not installed; skipping event logging (pip install tensorboard)', flush=True)
        return None
    return SummaryWriter(log_dir=str(Path(root) / 'tensorboard'))


def run(args):
    if args.epochs < 1 or args.batch_size < 1 or args.warmup_epochs < 0:
        raise ValueError('invalid training counts')
    torch.manual_seed(args.seed); np.random.seed(args.seed); random.seed(args.seed)
    train, val = FeatureDataset(args.train), FeatureDataset(args.val)
    check_splits(train, val)
    need = CAD_INPUT_POINTS.get(args.mode)
    if need is not None:
        if not getattr(args, 'cad_dataset', None):
            raise ValueError(args.mode + ' requires --cad-dataset (sequence meshes)')
        train, val = (DenseCadDataset(d, args.cad_dataset, need) for d in (train, val))
    if args.mode in TRAINING_VIEWS:
        train, val = TRAINING_VIEWS[args.mode](train), TRAINING_VIEWS[args.mode](val)
    root = Path(args.output); root.mkdir(parents=True, exist_ok=False)
    cfg = train.manifest['cfg']
    base = CachedHeads()
    base.load_state_dict(torch.load(Path(args.train) / 'heads.pt', weights_only=True, map_location='cpu'), strict=True)
    fusion_gate = getattr(args, 'fusion_gate', 'none')
    point_encoder = getattr(args, 'point_encoder', 'pointnet2')
    fusion = getattr(args, 'fusion', 'cross_attention')
    options = dict(freeze_heads=bool(getattr(args, 'freeze_heads', False)), branch_dropout=float(getattr(args, 'branch_dropout', 0.)),
                   rotation_weight=float(getattr(args, 'rotation_weight', 0.)), aux_weight=float(getattr(args, 'aux_weight', 0.)))
    if not 0 <= options['branch_dropout'] < 1 or options['rotation_weight'] < 0 or options['aux_weight'] < 0:
        raise ValueError('invalid training ablation option')
    if any(options.values()) and args.mode not in ('geometry',):
        raise ValueError('training ablation options are defined for geometry mode only')
    arch = architecture(fusion_gate, point_encoder=point_encoder, fusion=fusion, aux_head=options['aux_weight'] > 0)
    model = RobotConditionedRefiner(base, mode=args.mode, fusion_gate=fusion_gate,
                                    point_encoder=point_encoder, fusion=fusion,
                                    aux_head=options['aux_weight'] > 0).to(args.device)
    if options['branch_dropout']:
        model.branch_dropout = options['branch_dropout']
        model.branch_generator = torch.Generator().manual_seed(args.seed + 0x42445231)
    gate_params = list(model.gate.parameters()) if fusion_gate != 'none' else []
    head_params = list(base.trans_head.parameters()) + list(base.rot_head.parameters())
    head_ids = {id(p) for p in head_params}
    new_params = [p for p in model.parameters() if id(p) not in head_ids and p.requires_grad]
    opt = torch.optim.AdamW([{'params': new_params, 'lr': args.lr},
                             {'params': head_params, 'lr': args.head_lr}])
    start, best = 0, float('inf')
    if args.resume:
        ckpt = torch.load(args.resume, map_location=args.device, weights_only=True)
        if ckpt['mode'] != args.mode or portable_provenance(ckpt['provenance']) != portable_provenance(train.manifest):
            raise ValueError('resume mode/data provenance mismatch')
        if checkpoint_architecture(ckpt) != arch:
            raise ValueError(f'resume architecture mismatch: {checkpoint_architecture(ckpt)} vs {arch}')
        model.load_state_dict(ckpt['model']); opt.load_state_dict(ckpt['optimizer'])
        start, best = ckpt['epoch'] + 1, ckpt['best']
        torch.set_rng_state(ckpt['rng_cpu'].cpu())
        if args.device.startswith('cuda') and ckpt['rng_cuda']:
            torch.cuda.set_rng_state_all([s.cpu() for s in ckpt['rng_cuda']])
        # numpy/python RNG are not used by training; restored when present, legacy checkpoints lack them.
        if 'rng_numpy' in ckpt:
            np.random.set_state((ckpt['rng_numpy'][0], np.asarray(ckpt['rng_numpy'][1], dtype=np.uint32), *ckpt['rng_numpy'][2:])); random.setstate(ckpt['rng_python'])
    (root / 'run.json').write_text(json.dumps(dict(vars(args), **source_snapshot(), architecture=arch,
                                                   parameters=parameter_counts(model)), indent=2))
    banks = [FeatureDataset(b) for b in (getattr(args, 'mix_bank', None) or [])]
    for b in banks:
        check_splits(b, val)
        if set(b.manifest.get('splits', [])) - {'train'}:
            raise ValueError('rollout bank must be train-only')
        for key in ('upstream_commit', 'weight_sha256', 'geometry_version'):
            if b.manifest[key] != train.manifest[key]:
                raise ValueError('bank/base cache provenance mismatch: ' + key)
    anchor_log = None
    if banks or getattr(args, 'anchor_log', False):
        if banks and not 0 < args.mix_fraction <= 1:
            raise ValueError('mix_fraction must be in (0,1]')
        anchor_log = (root / 'anchors.jsonl').open('x')
        sampler = AnchorBatchSampler(train, args.batch_size, banks, getattr(args, 'mix_fraction', 0.) if banks else 0.,
                                     getattr(args, 'mix_seed', 0), anchor_log)
        train_loader = DataLoader(MixedCandidateDataset(train, banks), batch_sampler=sampler, collate_fn=collate)
        if args.resume:
            if 'mix_rng_state' not in ckpt:
                raise ValueError('resume of an anchor-sampler run needs a checkpoint that stored the mixing RNG')
            sampler.rng.bit_generator.state = ckpt['mix_rng_state']; sampler.epoch = ckpt['epoch'] + 1
    else:
        sampler = None
        train_loader = DataLoader(train, batch_size=args.batch_size, shuffle=True, collate_fn=collate)
    val_loader = DataLoader(val, batch_size=args.batch_size, collate_fn=collate)
    writer = open_tensorboard(root, getattr(args, 'tensorboard', True))
    step = start * len(train_loader)
    for epoch in range(start, args.epochs):
        model.train()
        model.set_head_training(epoch >= args.warmup_epochs and not options['freeze_heads'])
        if args.mode == 'visual' and epoch < args.warmup_epochs:
            raise ValueError('visual mode requires warmup_epochs=0')
        if args.device.startswith('cuda'):
            torch.cuda.reset_peak_memory_stats(); torch.cuda.synchronize()
        epoch_start = time.perf_counter()
        total, train_gate, gate_grad, parts = 0., [], [], {}
        model.gate_log = train_gate if fusion_gate != 'none' else None
        for raw in train_loader:
            b = device_batch(raw, args.device)
            opt.zero_grad(set_to_none=True)
            # the legacy call signature is kept for the reference arm (no ablation term)
            loss = batch_loss(model, b, cfg, options, parts) if any(options.values()) else batch_loss(model, b, cfg)
            if not torch.isfinite(loss):
                raise RuntimeError('non-finite training loss')
            loss.backward()
            if gate_params:
                gate_grad.append(float(torch.linalg.vector_norm(torch.stack([
                    torch.linalg.vector_norm(q.grad) if q.grad is not None else q.new_zeros(()) for q in gate_params]))))
            nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
            opt.step()
            total += loss.item() * len(b['visual'])  # total objective (= surface when no ablation term)
            if writer is not None:
                writer.add_scalar('step/train_batch_surface_error_mm', loss.item() * 1000, step)
            step += 1
        val_gate = []
        model.gate_log = val_gate
        model.eval(); valid = 0.
        with torch.no_grad():
            for raw in val_loader:
                b = device_batch(raw, args.device)
                loss = batch_loss(model, b, cfg)
                if not torch.isfinite(loss):
                    raise RuntimeError('non-finite validation loss')
                valid += loss.item() * len(b['visual'])
        model.gate_log = None
        valid /= len(val)
        mix_counts = sampler.counts.get(epoch) if sampler is not None else None
        improved = valid < best; best = min(best, valid)
        if args.device.startswith('cuda'): torch.cuda.synchronize()
        record = dict(seconds=time.perf_counter()-epoch_start, peak_cuda_bytes=torch.cuda.max_memory_allocated() if args.device.startswith('cuda') else 0, epoch=epoch, train_surface_error_m=total / len(train), val_surface_error_m=valid,
                      alpha=float(model.residual_scale.detach()), fusion_gate=fusion_gate, point_encoder=point_encoder,
                      val_gate=gate_summary(val_gate), train_gate=gate_summary(train_gate), mix_counts=mix_counts,
                      optimizer_steps=step)
        if any(options.values()):
            record.update(training_options=options, train_objective=total / len(train),
                          train_surface_error_m=parts['surface'] / len(train),
                          **{f'train_{k}_mean': v / len(train) for k, v in parts.items() if k != 'surface'})
        if gate_params:
            record['gate_grad_norm_mean'] = float(np.mean(gate_grad))
            record['gate_param_norm'] = float(torch.linalg.vector_norm(torch.stack([torch.linalg.vector_norm(q.detach()) for q in gate_params])))
        print(json.dumps(record), flush=True)
        with (root / 'metrics.jsonl').open('a') as f:
            f.write(json.dumps(record) + '\n')
        if writer is not None:
            # x axis = epoch index, same as metrics.jsonl (starts at 0).
            writer.add_scalar('epoch/train_surface_error_mm', record['train_surface_error_m'] * 1000, epoch)
            writer.add_scalar('epoch/val_surface_error_mm', valid * 1000, epoch)
            writer.add_scalar('epoch/best_val_surface_error_mm', best * 1000, epoch)
            writer.add_scalar('epoch/seconds', record['seconds'], epoch)
            writer.add_scalar('epoch/peak_cuda_MiB', record['peak_cuda_bytes'] / 2**20, epoch)
            writer.add_scalar('epoch/heads_training', float(epoch >= args.warmup_epochs), epoch)
            writer.add_scalar('lr/new_modules', opt.param_groups[0]['lr'], epoch)
            writer.add_scalar('lr/heads', opt.param_groups[1]['lr'], epoch)
            # Shared fusion scalar (init 0.01); a global weight, not a contact probability.
            if hasattr(model, 'residual_scale'):
                writer.add_scalar('model/residual_scale_alpha', model.residual_scale.item(), epoch)
            for split in ('val_gate', 'train_gate'):
                for k, v in record[split].items():
                    writer.add_scalar(f'gate/{split}_{k}', v, epoch)
            if gate_params:
                writer.add_scalar('gate/grad_norm_mean', record['gate_grad_norm_mean'], epoch)
                writer.add_scalar('gate/param_norm', record['gate_param_norm'], epoch)
            writer.flush()
        ckpt = dict(model=model.state_dict(), optimizer=opt.state_dict(), epoch=epoch, best=best,
                    mode=args.mode, cfg=cfg, provenance=train.manifest, architecture=arch, training_options=options,
                    rng_numpy=numpy_state(), rng_python=random.getstate(),
                    **(dict(mix_rng_state=sampler.rng.bit_generator.state, mix=dict(banks=[str(b) for b in (getattr(args, 'mix_bank', None) or [])],
                                                                                   fraction=getattr(args, 'mix_fraction', 0.), seed=getattr(args, 'mix_seed', 0)))
                       if sampler is not None else {}),
                    rng_cpu=torch.get_rng_state(), rng_cuda=torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [])
        torch.save(ckpt, root / 'last.pt')
        if improved:
            torch.save(ckpt, root / 'best.pt')
    if writer is not None:
        writer.close()
    if anchor_log is not None:
        anchor_log.close()
