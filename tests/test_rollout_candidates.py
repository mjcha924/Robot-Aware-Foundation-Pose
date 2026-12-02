"""Anchor-matched rollout-candidate mixing (docs/OMY_ROLLOUT_CANDIDATE_TRAINING_PLAN.md section 6)."""
import json
import sys
from argparse import Namespace
from pathlib import Path
import pytest
import torch
from torch.utils.data import DataLoader
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from robot_conditioned_pose.data import FeatureDataset, AnchorBatchSampler, MixedCandidateDataset, collate


def _cache(folder, count, seed, records=None, shift=0.):
    from robot_conditioned_pose.trainer import CachedHeads
    cfg = dict(trans_rep='tracknet', rot_rep='axis_angle', trans_normalizer=.1, rot_normalizer=.2)
    folder.mkdir(parents=True)
    g = torch.Generator().manual_seed(seed)
    names, recs = [], []
    for i in range(count):
        pose = torch.eye(4); pose[:3, 3] = torch.randn(3, generator=g) * .01 + shift
        points = torch.randn(24, 11, generator=g) * .1; points[:, 9] = (torch.arange(24) < 16).float()
        torch.save(dict(visual=torch.randn(4, 512, generator=g), points=points, hypothesis=pose, target=torch.eye(4),
                        cad=torch.randn(8, 3, generator=g) * .1, diameter=torch.tensor(.2), symmetries=torch.eye(4)[None]), folder/f'{i}.pt')
        names.append(f'{i}.pt')
        recs.append(records[i] if records else dict(sequence=f'seq{i % 3}', frame_index=1 + 5*i))
    torch.save(CachedHeads().state_dict(), folder/'heads.pt')
    split = 'validation' if 'val' in folder.name else 'train'
    (folder/'manifest.json').write_text(json.dumps(dict(samples=names, sample_records=recs, cfg=cfg, upstream_commit='test', weight_sha256='test',
        sequence_ids=[folder.name], splits=[split], parent_groups=[folder.name], geometry_version='exact-vertex-diameter-v1')))
    return recs


def _setup(root, bank_drop=()):
    recs = _cache(root/'train', 10, 1)
    _cache(root/'val', 4, 2)
    keep = [r for k, r in enumerate(recs) if k not in bank_drop]
    _cache(root/'bankA', len(keep), 3, keep, shift=.05)
    _cache(root/'bankB', len(keep), 4, keep, shift=-.05)


def test_anchor_order_matches_legacy_shuffle(tmp_path):
    _setup(tmp_path)
    base = FeatureDataset(tmp_path/'train')
    torch.manual_seed(5); legacy = []
    for _ in range(3):
        for b in DataLoader(range(len(base)), batch_size=4, shuffle=True):
            legacy.append(b.tolist()); torch.rand(7)  # learner RNG use between batches (dropout)
    legacy_state = torch.get_rng_state()
    torch.manual_seed(5); seq = []
    loader = DataLoader(list(range(len(base))), batch_sampler=_Strip(AnchorBatchSampler(base, 4)))
    for _ in range(3):
        for b in loader:
            seq.append(b.tolist()); torch.rand(7)
    assert seq == legacy
    assert torch.equal(torch.get_rng_state(), legacy_state)


class _Strip:
    def __init__(self, s): self.s = s
    def __len__(self): return len(self.s)
    def __iter__(self):
        for b in self.s: yield [a for a, _, _ in b]


def test_mixing_ratio_same_anchors_and_fallback(tmp_path):
    _setup(tmp_path, bank_drop=(0, 1))
    base = FeatureDataset(tmp_path/'train')
    banks = [FeatureDataset(tmp_path/'bankA'), FeatureDataset(tmp_path/'bankB')]
    torch.manual_seed(9); p = [[a for a, _, _ in b] for b in AnchorBatchSampler(base, 4)]
    torch.manual_seed(9); ms = AnchorBatchSampler(base, 4, banks, .5, mix_seed=3)
    m = list(ms)
    assert [[a for a, _, _ in b] for b in m] == p                     # identical anchor order and batch boundaries
    for b in m:
        assert sum(1 for _, s, _ in b if s >= 0) <= round(.5*len(b))
    c = ms.counts[0]
    assert all(a not in (0, 1) for b in m for a, s, _ in b if s >= 0)  # dropped anchors never get a candidate
    assert c['rollout'] + c['base'] == 10 and c['rollout'] + c['fallback'] == sum(round(.5*len(b)) for b in m)
    data = MixedCandidateDataset(base, banks)
    for b in m:
        for a, s, k in b:
            sample = data[(a, s, k)]
            if s >= 0:
                assert not torch.equal(sample['hypothesis'], base[a]['hypothesis'])
                rec = banks[s].manifest['sample_records'][k]
                assert (rec['sequence'], rec['frame_index']) == (base.manifest['sample_records'][a]['sequence'], base.manifest['sample_records'][a]['frame_index'])
            else:
                assert torch.equal(sample['hypothesis'], base[a]['hypothesis'])
    with pytest.raises(ValueError):
        data[(3, 0, 0)]   # bank index 0 is anchor 2's candidate, not anchor 3's


def _args(root, name, **kw):
    base = dict(train=str(root/'train'), val=str(root/'val'), output=str(root/name), epochs=2, batch_size=4, warmup_epochs=0, seed=3,
                device='cpu', mode='geometry', lr=1e-3, head_lr=1e-4, resume=None, tensorboard=False, fusion_gate='none')
    base.update(kw)
    return Namespace(**base)


def test_P_with_anchor_sampler_equals_legacy_training(tmp_path):
    from robot_conditioned_pose.trainer import run
    torch.set_num_threads(1)
    _setup(tmp_path)
    run(_args(tmp_path, 'legacy'))
    run(_args(tmp_path, 'P', anchor_log=True))
    a = torch.load(tmp_path/'legacy'/'last.pt', weights_only=True)['model']
    b = torch.load(tmp_path/'P'/'last.pt', weights_only=True)['model']
    assert all(torch.equal(a[k], b[k]) for k in a)
    assert len((tmp_path/'P'/'anchors.jsonl').read_text().splitlines()) == 2 * 3


def test_M_steps_metadata_and_resume(tmp_path):
    from robot_conditioned_pose.trainer import run
    torch.set_num_threads(1)
    _setup(tmp_path, bank_drop=(4,))
    banks = [str(tmp_path/'bankA'), str(tmp_path/'bankB')]
    run(_args(tmp_path, 'P', anchor_log=True))
    run(_args(tmp_path, 'M', mix_bank=banks, mix_fraction=.5, mix_seed=11))
    pm = [json.loads(l) for l in (tmp_path/'P'/'metrics.jsonl').read_text().splitlines()]
    mm = [json.loads(l) for l in (tmp_path/'M'/'metrics.jsonl').read_text().splitlines()]
    assert [r['optimizer_steps'] for r in pm] == [r['optimizer_steps'] for r in mm] == [3, 6]
    assert mm[0]['mix_counts']['rollout'] > 0 and pm[0]['mix_counts']['rollout'] == 0
    pa = [[x[0] for x in json.loads(l)['batch']] for l in (tmp_path/'P'/'anchors.jsonl').read_text().splitlines()]
    ma = [[x[0] for x in json.loads(l)['batch']] for l in (tmp_path/'M'/'anchors.jsonl').read_text().splitlines()]
    assert pa == ma
    full = torch.load(tmp_path/'M'/'last.pt', weights_only=True)
    assert full['mix']['fraction'] == .5
    run(_args(tmp_path, 'M1', mix_bank=banks, mix_fraction=.5, mix_seed=11, epochs=1))
    run(_args(tmp_path, 'M2', mix_bank=banks, mix_fraction=.5, mix_seed=11, resume=str(tmp_path/'M1'/'last.pt')))
    resumed = torch.load(tmp_path/'M2'/'last.pt', weights_only=True)
    assert all(torch.equal(full['model'][k], resumed['model'][k]) for k in full['model'])
    assert (tmp_path/'M2'/'anchors.jsonl').read_text().splitlines() == (tmp_path/'M'/'anchors.jsonl').read_text().splitlines()[3:]
