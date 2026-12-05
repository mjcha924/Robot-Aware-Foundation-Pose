#!/usr/bin/env python3
"""Comparable sequence rollouts; first-frame pose is supplied and never refined."""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'scripts'))
METHODS = ('hold', 'kinematic', 'visual', 'kinematic-refine', 'learned')


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rollout(reader, initial_pose, method, refine=None, effector_link='link6', policy=None, record=None):
    """Inference only. No target(), phase, contact, or object truth access."""
    import torch
    from robot_conditioned_pose.motion_prior import propagate_pose, validate_pose
    if method not in METHODS:
        raise ValueError('unknown method')
    if method in ('visual', 'kinematic-refine', 'learned') and refine is None:
        raise ValueError('visual methods require a refiner')
    use_motion = method in ('kinematic', 'kinematic-refine')
    if use_motion and not hasattr(reader, 'effector_pose'):
        raise ValueError('kinematic baseline requires measured-state OMY data')
    pose = initial_pose.clone()
    validate_pose(pose)
    with torch.no_grad():
        for i, frame in enumerate(reader.frames):
            if pose.is_cuda: torch.cuda.synchronize()
            start = time.perf_counter()
            if i:
                previous_camera = pose.new_tensor(reader.frames[i-1]['T_world_camera'])
                current_camera = pose.new_tensor(frame['T_world_camera'])
                previous_effector = reader.effector_pose(i-1, effector_link).to(pose) if use_motion else None
                current_effector = reader.effector_pose(i, effector_link).to(pose) if use_motion else None
                if policy is not None:
                    pose = policy(i, pose, previous_camera, current_camera)
                else:
                    pose = propagate_pose(pose, previous_camera, current_camera, previous_effector, current_effector)
                    if record is not None:
                        # exactly the pose handed to the first refinement iteration of frame i
                        record.append(dict(frame_index=i, frame_id=frame['frame_id'], T_camera_mesh=pose.detach().cpu().double().tolist()))
                    if refine is not None:
                        pose = refine(i, pose)
                validate_pose(pose)
            if pose.is_cuda: torch.cuda.synchronize()
            seconds = time.perf_counter()-start
            yield dict(frame_id=frame['frame_id'], frame_index=i, initialized=(i == 0),
                       T_camera_mesh=pose.cpu().tolist(), tracking_seconds=seconds if i else 0.)


def score_predictions(reader, rows, diameter, count=4096):
    """GT is accessed only after the complete prediction pass has finished."""
    import numpy as np
    import torch
    from robot_conditioned_pose.contracts import evaluation_surface
    from robot_conditioned_pose.geometry import pose_loss
    cad = torch.as_tensor(evaluation_surface(reader.mesh, count), dtype=torch.float32)[None]
    records = []
    for i, row in enumerate(rows):
        pose = torch.tensor(row['T_camera_mesh'], dtype=torch.float32)[None]
        error = pose_loss(pose, reader.target(i)[None], cad, [reader.symmetries]).item()
        records.append(dict(frame_id=row['frame_id'], frame_index=i, initialized=(i == 0),
                            symmetry_surface_error_m=error, exceeds_10pct_diameter=bool(error > .1*diameter)))
    errors = np.asarray([r['symmetry_surface_error_m'] for r in records[1:]])
    times = np.asarray([r['tracking_seconds'] for r in rows[1:]])
    if len(errors) == 0:
        raise ValueError('tracking evaluation needs at least two frames')
    return records, dict(tracked_frames=len(errors), initial_error_m=records[0]['symmetry_surface_error_m'],
        mean_error_m=float(errors.mean()), median_error_m=float(np.median(errors)),
        p95_error_m=float(np.percentile(errors, 95)), final_error_m=float(errors[-1]),
        failure_fraction_10pct_diameter=float((errors > .1*diameter).mean()),
        mean_tracking_seconds=float(times.mean()),
        timing_note='Includes frame I/O and inference; excludes setup, scoring and output writes. Not a GPU-only latency benchmark.',
        metric_note='Mean corresponding surface distance minimized over declared mesh symmetries; not ADD-S or BOP AR.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sequence', type=Path)
    p.add_argument('--initial-pose', type=Path, required=True, help='Frame 0: 4x4 .npy T_camera_raw_mesh')
    p.add_argument('--initialization', choices=['external', 'oracle-first-frame'], required=True)
    p.add_argument('--method', choices=METHODS, help='Default: learned with checkpoint, otherwise visual')
    p.add_argument('--effector-link', default='link6', help='Rigid wrist/tool carrier, NOT a moving finger')
    p.add_argument('--checkpoint', type=Path)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--iterations', type=int, default=2)
    p.add_argument('--evaluation-points', type=int, default=4096)
    p.add_argument('--robot-perturbation', default='none',
                   help='Inference-only robot-state mismatch control (see robot_perturbation.py)')
    p.add_argument('--branch-ablation', choices=['none', 'drop-robot-rows', 'bypass-branch'], default='none',
                   help='Inference-only: feed only CAD rows to a trained checkpoint, or skip the point branch entirely')
    p.add_argument('--robot-donor', type=Path, help='Donor sequence for --robot-perturbation swap-sequence')
    p.add_argument('--record-hypotheses', action='store_true',
                   help='Write hypotheses.jsonl: the pose given to the first refinement of every frame (rollout candidate collection)')
    p.add_argument('--policy', choices=['static', 'attach-closed', 'dual', 'dual-hold', 'hide-hold', 'hide-carry', 'gate-hold', 'gate-carry', 'imm', 'imm-corr', 'imm-lr', 'imm-lr-corr', 'imm-bias', 'imm-bias-s', 'imm-bias-sf'], default='static',
                   help='Stage-1 propagation policy for visual/learned methods (src/robot_conditioned_pose/tracking_policy.py)')
    p.add_argument('--policy-calibration', type=Path, help='TRAIN-only thresholds from scripts/calibrate_tracking_policy.py')
    p.add_argument('--grasp-handover', action='store_true',
                   help='Stage 4a (docs/OMY_STAGE4_PLAN.md): set the held / static mode from gripper close / open events (hide-carry, imm-*)')
    p.add_argument('--grasp-links', help='Two finger links whose origin midpoint is the grasp point for --grasp-handover, e.g. rh_p12_rn_l2,rh_p12_rn_r2')
    p.add_argument('--filter-params', type=Path, help='IMM parameters (scripts/build_filter_params.py) for --policy imm/imm-corr/imm-lr*')
    p.add_argument('--r-model', type=Path, help='learned measurement-noise model rnet.pt (scripts/train_learned_r.py) for --policy imm-lr/imm-lr-corr')
    p.add_argument('--gate-override', type=float,
                   help='Inference-only intervention on a gated checkpoint: fix RAW g in [0,1] (multiplier m=2g; 0.5 = ungated strength, 0 = branch off)')
    a = p.parse_args()
    method = a.method or ('learned' if a.checkpoint else 'visual')
    if (method == 'learned') != bool(a.checkpoint):
        p.error('only --method learned accepts/requires --checkpoint')
    if a.iterations < 1 or a.evaluation_points < 1:
        p.error('iterations and evaluation-points must be positive')
    from validate_isaac_export import validate_sequence
    errors = validate_sequence(a.sequence)
    if errors: raise ValueError(errors)
    import numpy as np
    import torch
    from robot_conditioned_pose.omy_sequence import open_sequence
    from robot_conditioned_pose.contracts import mesh_diameter, geometry_record, check_checkpoint, semantic_config
    from robot_conditioned_pose.provenance import source_snapshot
    from robot_conditioned_pose.motion_prior import validate_pose
    np.random.seed(0); torch.manual_seed(0)
    reader = open_sequence(a.sequence)
    if len(reader.frames) < 2: raise ValueError('need at least two frames')
    diameter = mesh_diameter(reader.mesh)
    perturbation = None
    if a.robot_perturbation != 'none' or a.robot_donor:
        from robot_conditioned_pose.robot_perturbation import RobotPerturbation
        if not hasattr(reader, 'set_robot_perturbation'):
            raise ValueError('robot perturbation requires measured-state OMY data')
        perturbation = RobotPerturbation(a.robot_perturbation, a.sequence.name, reader.joint_names, a.robot_donor)
        reader.set_robot_perturbation(perturbation)
    initial = torch.as_tensor(np.load(a.initial_pose, allow_pickle=False), dtype=torch.float32)
    validate_pose(initial)
    refine, cfg, model_mode = None, None, None
    visual = method in ('visual', 'kinematic-refine', 'learned')
    if visual:
        from robot_conditioned_pose.upstream import load_upstream, RenderBridge
        from robot_conditioned_pose.model import RobotConditionedRefiner, MODES, GEOMETRY_MODES
        from robot_conditioned_pose.robot_controls import random_robot_rows, replace_robot_rows
        predictor, cfg = load_upstream(ROOT / 'third_party/FoundationPose')
        from robot_conditioned_pose.model import checkpoint_architecture
        saved = torch.load(a.checkpoint, map_location='cuda', weights_only=True) if a.checkpoint else None
        arch = checkpoint_architecture(saved) if saved else dict(fusion_gate='none')
        model = RobotConditionedRefiner(predictor.model, mode=saved['mode'] if saved and arch['fusion_gate'] != 'none' else 'visual',
                                        fusion_gate=arch['fusion_gate']).cuda().eval()
        if a.gate_override is not None:
            if arch['fusion_gate'] == 'none' or not 0 <= a.gate_override <= 1:
                p.error('--gate-override needs a gated checkpoint and a raw g in [0,1]')
            model.gate_override = a.gate_override
        if a.checkpoint:
            check_checkpoint(saved, cfg)
            missing, unexpected = model.load_state_dict(saved['model'], strict=False)
            if unexpected or any(not k.startswith(('upstream.encodeA.', 'upstream.encodeAB.', 'upstream.pos_embed.')) for k in missing):
                raise ValueError((missing, unexpected))
            if saved['mode'] not in MODES:
                raise ValueError('unknown checkpoint mode: '+repr(saved['mode']))
            model.mode = saved['mode']
            from robot_conditioned_pose.model import CAD_INPUT_POINTS
            if model.mode in CAD_INPUT_POINTS:
                reader.set_input_cad_points(CAD_INPUT_POINTS[model.mode])
        model_mode = model.mode
        if a.branch_ablation != 'none' and model.mode not in GEOMETRY_MODES + ('motion',):
            p.error('branch ablation applies to robot-conditioned checkpoints only')
        bridge = RenderBridge(predictor, reader.mesh)
        from robot_conditioned_pose.model import select_cad_rows
        class Bypass:
            def eval(self): model.eval(); return self
            def __call__(self, x, y, pts): return model(x, y, pts, bypass=True)
        runner = Bypass() if a.branch_ablation == 'bypass-branch' else model
        initial = initial.cuda()
        gate_rows = []
        def refine(i, pose):
            model.gate_log = [] if arch['fusion_gate'] != 'none' else None
            rgb, depth = reader.observation(i)
            # Visual controls do not need robot meshes/FK during refinement.
            def points(h):
                if model.mode == 'visual': return h.new_zeros((1, 1, 11))
                p = reader.points(i, h[0], diameter)[None]
                if model.mode == 'geometry-random-robot':
                    p = replace_robot_rows(p[0], random_robot_rows(a.sequence.name, i))[None]
                return select_cad_rows(p) if a.branch_ablation == 'drop-robot-rows' else p
            out = bridge.refine(runner, rgb, depth, reader.K, pose[None], points, cfg, a.iterations)[0]
            if model.gate_log is not None:
                # one hypothesis per frame; one gate value per refinement iteration (no GT fields here)
                gate_rows.extend(dict(frame_index=i, frame_id=reader.frames[i]['frame_id'], hypothesis_id=0, iteration=k,
                                      g=r['g'][0], m=r['m'][0], alpha=r['alpha'], residual_ratio=r['residual_ratio'][0],
                                      override=r['override']) for k, r in enumerate(model.gate_log))
                model.gate_log = None
            return out
    if method in ('kinematic', 'kinematic-refine'):
        reader.effector_pose(0, a.effector_link)  # fail early on wrong link
    policy, policy_rows, calibration = None, [], None
    if a.policy != 'static':
        if method not in ('visual', 'learned') or not a.policy_calibration:
            p.error('--policy needs --method visual/learned and --policy-calibration')
        from robot_conditioned_pose.tracking_policy import finger_closure, gripper_closed, SurfaceProbe, CarryEvidence, grasp_handover_radius
        evidence = CarryEvidence()
        if a.grasp_handover and not (a.policy == 'hide-carry' or a.policy.startswith('imm')):
            p.error('--grasp-handover applies to hide-carry and imm-* policies')
        grip = {'prev': None}
        if a.grasp_handover and (not a.grasp_links or len(a.grasp_links.split(',')) != 2):
            p.error('--grasp-handover needs --grasp-links A,B')
        filt, filter_params = {}, None
        rnet = None
        if a.policy in ('imm-lr', 'imm-lr-corr'):
            # stage 3b (docs/OMY_LEARNED_R_PLAN.md): same feature code and network class as collection/training
            from collect_measurements_train import probe_stats
            from train_learned_r import RNet, FEATS
            if not a.r_model:
                p.error('--policy imm-lr needs --r-model')
            saved_r = torch.load(a.r_model, map_location='cpu', weights_only=False)   # own file from train_learned_r.py (held-out names are numpy strings)
            if saved_r['feats'] != FEATS:
                raise ValueError('R model feature list mismatch')
            rnet = RNet(saved_r['state']['mean'], saved_r['state']['std']); rnet.load_state_dict(saved_r['state']); rnet.eval()
        elif a.r_model:
            p.error('--r-model applies to --policy imm-lr/imm-lr-corr only')
        bias_params = None
        if a.policy in ('imm', 'imm-corr', 'imm-lr', 'imm-lr-corr', 'imm-bias', 'imm-bias-s', 'imm-bias-sf'):
            from robot_conditioned_pose.imm_filter import IMMFilter, IMMParams, IMMBiasFilter, BiasParams
            if not a.filter_params:
                p.error('--policy imm needs --filter-params')
            fp = json.loads(a.filter_params.read_text())
            filter_params = IMMParams(fp['switch_closed'], fp['switch_open'], {int(k): v for k, v in fp['q_rot_deg'].items()},
                                      {int(k): v for k, v in fp['q_trans_mm'].items()}, fp['r_bins'], fp['r_trans_mm'],
                                      fp['r_rot_deg'], fp.get('r_scale'))
            if a.policy.startswith('imm-bias'):
                bias_params = BiasParams(fp['bias'])   # stage 3c (docs/OMY_BIAS_FILTER_PLAN.md)
            elif 'bias' in fp:
                p.error('bias parameters given to a non-bias policy')
        from robot_conditioned_pose.motion_prior import propagate_pose
        calibration = json.loads(a.policy_calibration.read_text())
        probe = SurfaceProbe(reader.mesh)
        tau = calibration['hidden_tau_fraction_of_diameter'] * diameter
        scorer = None
        if a.policy in ('dual', 'dual-hold'):
            from learning.training.predict_score import ScorePredictor
            scorer = ScorePredictor()
        def policy(i, pose, previous_camera, current_camera):
            state = reader.robot_state(i)
            closed = gripper_closed(list(reader.joint_names), state['joint_positions'], calibration)
            prev_e = reader.effector_pose(i-1, a.effector_link).to(pose); cur_e = reader.effector_pose(i, a.effector_link).to(pose)
            static = propagate_pose(pose, previous_camera, current_camera)
            attached = propagate_pose(pose, previous_camera, current_camera, prev_e, cur_e)
            event = None
            if a.grasp_handover:
                # stage 4a: kinematic grasp / release handover, runtime inputs only (previous estimate, effector FK, gripper)
                if closed and not grip['prev']:
                    links = reader._world_links(i-1)
                    grasp_point = np.mean([np.asarray(links[n], dtype=np.float64)[:3, 3] for n in a.grasp_links.split(',')], axis=0)
                    gap = np.linalg.norm((previous_camera.double() @ pose.double())[:3, 3].cpu().numpy() - grasp_point)
                    if gap < grasp_handover_radius(diameter):
                        event = 'grasp'
                elif grip['prev'] and not closed:
                    event = 'release'
                grip['prev'] = bool(closed)
                if event and a.policy == 'hide-carry':
                    evidence.carried = event == 'grasp'
            if a.policy in ('imm', 'imm-corr', 'imm-lr', 'imm-lr-corr', 'imm-bias', 'imm-bias-s', 'imm-bias-sf'):
                # IMM filter (docs/OMY_IMM_FILTER_PLAN.md): world-frame state; one refinement per frame from the more
                # probable mode's prior; R from the probe hidden fraction at that start pose.
                np64 = lambda t: t.detach().double().cpu().numpy()
                cam0, cam1 = np64(previous_camera), np64(current_camera)
                if 'f' not in filt:
                    filt['f'] = (IMMBiasFilter(filter_params, bias_params, cam0 @ np64(pose), scaled=a.policy in ('imm-bias-s', 'imm-bias-sf'),
                                               freeze_above=calibration['hidden_threshold'] if a.policy == 'imm-bias-sf' else None)   # stage 3d
                                 if bias_params is not None
                                 else IMMFilter(filter_params, cam0 @ np64(pose)))
                if event:
                    filt['f'].mu = np.array([0.01, 0.99]) if event == 'grasp' else np.array([0.99, 0.01])
                M = np64(cur_e) @ np.linalg.inv(np64(prev_e))
                start_w = filt['f'].predict(M, closed)
                start = torch.as_tensor(np.linalg.inv(cam1) @ start_w, dtype=pose.dtype, device=pose.device)
                rgb, depth = reader.observation(i)
                h, counted = probe.hidden_fraction(np64(start), depth, reader.K, tau)
                z = refine(i, start)
                R_learned, extra = None, {}
                if rnet is not None:
                    st, zz = np64(start), np64(z); dm = float(diameter)
                    fs, fz = probe_stats(probe, st, depth, reader.K, tau, dm), probe_stats(probe, zz, depth, reader.K, tau, dm)
                    from robot_conditioned_pose.imm_filter import so3_log
                    ow = cam1 @ st
                    feat = dict(h_s=fs['h'], h_z=fz['h'], counted_s=fs['counted'], counted_z=fz['counted'], res_med_z=fz['res_med'],
                                res_p90_z=fz['res_p90'], innov_rot_deg=float(np.degrees(np.linalg.norm(so3_log(st[:3, :3].T @ zz[:3, :3])))),
                                innov_trans_rel=float(np.linalg.norm(zz[:3, 3]-st[:3, 3])/dm), closed=float(closed),
                                eff_dist_rel=float(np.linalg.norm(np64(cur_e)[:3, 3]-ow[:3, 3])/dm))
                    with torch.no_grad():
                        var = rnet(torch.tensor([[feat[k] for k in FEATS]], dtype=torch.float32))[0].double().numpy()
                    Rc = cam1[:3, :3]
                    R_learned = np.zeros((6, 6))
                    R_learned[:3, :3] = np.diag(np.radians(np.sqrt(var[:3]))**2)            # body rotation, rad^2
                    R_learned[3:, 3:] = Rc @ np.diag(var[3:]/1e6) @ Rc.T                   # camera-frame mm^2 -> world m^2
                    if a.policy == 'imm-lr-corr':
                        kb = min(max(int(np.searchsorted(filter_params.r_bins, h, side='right'))-1, 0), len(filter_params.r_bins)-1)
                        R_learned = R_learned*filter_params.r_scale[kb]
                    extra = dict(r_sigma_rot_deg=np.sqrt(var[:3]).tolist(), r_sigma_trans_mm=np.sqrt(var[3:]).tolist())
                if bias_params is not None:
                    out_w = filt['f'].update(cam1 @ np64(z), h)
                    extra = dict(bias_rot_deg=float(np.degrees(np.linalg.norm(filt['f'].b[int(np.argmax(filt['f'].mu))][:3]))),
                                 bias_trans_mm=float(np.linalg.norm(filt['f'].b[int(np.argmax(filt['f'].mu))][3:])*1000))
                else:
                    out_w = filt['f'].update(cam1 @ np64(z), h, R=R_learned)
                out = torch.as_tensor(np.linalg.inv(cam1) @ out_w, dtype=pose.dtype, device=pose.device)
                policy_rows.append(dict(frame_index=i, closed=bool(closed), hidden_fraction=h, probe_points=counted,
                                        hidden=bool(h > calibration['hidden_threshold']), mu_held=float(filt['f'].mu[1]),
                                        start_mode=int(filt['f'].prior[0]), choice='imm', **({'event': event} if a.grasp_handover else {}), **extra))
                return out
            if a.policy in ('hide-hold', 'hide-carry', 'gate-hold', 'gate-carry'):
                carried = evidence.carried
                hint = attached if (a.policy in ('hide-carry', 'gate-carry') and closed and carried) else static
            else:
                hint = attached if closed else static
            rgb, depth = reader.observation(i)
            hidden_frac, counted = probe.hidden_fraction(hint.detach().cpu().numpy(), depth, reader.K, tau)
            hidden = hidden_frac > calibration['hidden_threshold']
            row = dict(frame_index=i, closed=bool(closed), hidden_fraction=hidden_frac, probe_points=counted, hidden=bool(hidden), **({'event': event} if a.grasp_handover else {}))
            if a.policy in ('hide-hold', 'hide-carry', 'gate-hold', 'gate-carry'):
                row['carried'] = carried
                kind = 'attached' if hint is attached else 'static'
                if hidden and a.policy.startswith('gate'):
                    # measurement gating: refine anyway, keep it only if it stays within tau of the robot prediction
                    cand = refine(i, hint)
                    move = probe.displacement(cand.detach().cpu().numpy(), hint.detach().cpu().numpy())
                    row['innovation_m'] = move
                    if move <= tau:
                        out = cand; row['choice'] = kind + '-gated-refine'
                    else:
                        out = hint; row['choice'] = kind + '-hold'
                elif hidden:
                    out = hint; row['choice'] = kind + '-hold'
                else:
                    out = refine(i, static); row['choice'] = 'static-refine'
                    evidence.update(cur_e.detach().cpu().numpy(), (current_camera.double() @ out.double()).detach().cpu().numpy())
            elif a.policy == 'attach-closed':
                out = refine(i, hint); row['choice'] = 'attached' if closed else 'static'
            elif a.policy == 'dual-hold' and hidden:
                out = hint; row['choice'] = ('attached' if closed else 'static') + '-hold'
            else:
                cand = [refine(i, static), refine(i, attached)]
                if hidden:
                    out = cand[1] if closed else cand[0]; row['choice'] = ('attached' if closed else 'static') + '-hint'
                else:
                    old_type = torch.tensor(0.).type()
                    try:
                        d = depth.copy(); d[d < .001] = 0
                        scores, _ = scorer.predict(rgb=rgb, depth=d, K=reader.K, ob_in_cams=torch.stack(cand).detach().cpu().numpy(),
                                                   mesh=reader.mesh, mesh_tensors=bridge.mesh_tensors, glctx=bridge.context,
                                                   mesh_diameter=np.float64(bridge.diameter))
                    finally:
                        torch.set_default_tensor_type(old_type)
                    k = int(torch.argmax(scores)); out = cand[k]
                    row.update(choice=('static', 'attached')[k] + '-score', scores=[float(x) for x in scores])
            policy_rows.append(row)
            return out
    a.output.mkdir(parents=True, exist_ok=False)
    input_files = [a.sequence/'manifest.json', a.sequence/reader.manifest['frames_file']]
    ext = reader.manifest.get('omy_tracking', {})
    input_files += [a.sequence/ext[k] for k in ('robot_observations_file', 'previous_robot_state_file', 'joint_inventory') if k in ext]
    metadata = dict(protocol_version=2, method=method, model_mode=model_mode, sequence=a.sequence.name,
        initialization=a.initialization, initial_pose_sha256=file_hash(a.initial_pose),
        effector_link=a.effector_link if 'kinematic' in method else None,
        iterations=a.iterations if visual else 0, evaluation_points=a.evaluation_points, evaluation_seed=2026,
        checkpoint_sha256=file_hash(a.checkpoint) if a.checkpoint else None,
        pretrained_sha256=file_hash(cfg['ckpt_dir']) if cfg else None,
        config=semantic_config(cfg) if cfg else None,
        source_commit=subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(),
        source_dirty_diff_sha256=source_snapshot()['source_dirty_diff_sha256'],
        inputs={str(f.relative_to(a.sequence)): file_hash(f) for f in input_files},
        split=ext.get('split', 'legacy'), parent_group=ext.get('parent_group'),
        robot_perturbation=perturbation.describe() if perturbation else None,
        branch_ablation=a.branch_ablation,
        architecture=arch if visual else None, gate_override_raw_g=a.gate_override,
        policy=a.policy, grasp_handover=bool(a.grasp_handover), grasp_links=a.grasp_links, policy_calibration=dict(path=str(a.policy_calibration), sha256=file_hash(a.policy_calibration)) if a.policy_calibration else None,
        filter_params=dict(path=str(a.filter_params), sha256=file_hash(a.filter_params)) if a.filter_params else None,
        r_model=dict(path=str(a.r_model), sha256=file_hash(a.r_model)) if a.r_model else None,
        input_cad_points=len(reader.input_cad) if hasattr(reader, 'input_cad') else None,
        first_frame_policy='supplied pose unchanged; frame 0 excluded from tracking aggregates',
        **geometry_record(reader.mesh, diameter))
    (a.output/'run.json').write_text(json.dumps(metadata, indent=2))
    rows = []
    with (a.output/'poses.jsonl').open('w') as stream:
        hypotheses = [] if a.record_hypotheses else None
        if a.record_hypotheses and (policy is not None or refine is None):
            p.error('--record-hypotheses needs the static policy and a refining method')
        for row in rollout(reader, initial, method, refine, a.effector_link, policy, hypotheses):
            rows.append(row); stream.write(json.dumps(row)+'\n'); stream.flush()
    scores, metrics = score_predictions(reader, rows, diameter, a.evaluation_points)
    (a.output/'frame_metrics.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in scores))
    if hypotheses is not None:
        (a.output/'hypotheses.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in hypotheses))
    if policy_rows:
        (a.output/'policy.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in policy_rows))
    if visual and arch['fusion_gate'] != 'none':
        (a.output/'gate.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in gate_rows))
    (a.output/'summary.json').write_text(json.dumps(dict(**metadata, **metrics), indent=2))
    print(json.dumps(dict(output=str(a.output), **metrics), indent=2))


if __name__ == '__main__':
    main()
