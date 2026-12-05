"""Prepared feature cache. Trusted local .pt files only; no arbitrary pickle."""
import json
from pathlib import Path
import torch
from torch.utils.data import Dataset
from .contracts import GEOMETRY_VERSION, semantic_config


class FeatureDataset(Dataset):
    def __init__(self, root):
        self.root = Path(root)
        self.manifest = json.loads((self.root / 'manifest.json').read_text())
        if self.manifest.get('geometry_version') != GEOMETRY_VERSION:
            raise ValueError('old geometry convention: rebuild caches and retrain')
        self.files = self.manifest['samples']
        if not self.files:
            raise ValueError('empty cache')

    def __len__(self):
        return len(self.files)

    def __getitem__(self, idx):
        path = (self.root / self.files[idx]).resolve()
        if self.root.resolve() not in path.parents:
            raise ValueError('sample outside cache')
        return torch.load(path, map_location='cpu', weights_only=True)


class ConcatFeatureDataset(Dataset):
    """Several prepared caches read as one (stage 4b). Each cache is read in place, unchanged.

    Provenance scalars (format, geometry, upstream commit, weights, hypothesis mode, cfg) must match; per-sequence lists are
    concatenated; samples are named '<cache index>:<file>'. heads.pt must be identical across caches (checked by caller).
    """
    LIST_KEYS = ('geometries', 'sequence_ids', 'parent_groups', 'splits', 'sample_records')

    def __init__(self, roots):
        self.parts = [FeatureDataset(r) for r in roots]
        first = self.parts[0].manifest
        for part in self.parts[1:]:
            for key in ('format_version', 'geometry_version', 'upstream_commit', 'weight_sha256', 'hypothesis_mode'):
                if part.manifest.get(key) != first.get(key):
                    raise ValueError('cache provenance mismatch across train caches: ' + key)
            if semantic_config(part.manifest['cfg']) != semantic_config(first['cfg']):
                raise ValueError('cache provenance mismatch across train caches: cfg')
        self.manifest = {k: v for k, v in first.items() if k not in self.LIST_KEYS + ('samples',)}
        for key in self.LIST_KEYS:
            if any(key in p.manifest for p in self.parts):
                self.manifest[key] = [x for p in self.parts for x in p.manifest.get(key, [])]
        self.manifest['samples'] = [f'{i}:{n}' for i, p in enumerate(self.parts) for n in p.files]
        self.manifest['concatenated_roots'] = [str(p.root) for p in self.parts]
        # lighting derivatives share their parent's frames file (same GT), so ids may repeat inside one cache; only
        # overlap between caches is an error
        seen = set()
        for part in self.parts:
            ids = set(part.manifest['sequence_ids'])
            if ids & seen:
                raise ValueError('duplicate sequence across train caches')
            seen |= ids
        self.index = [(i, k) for i, p in enumerate(self.parts) for k in range(len(p))]
        self.files = self.manifest['samples']

    def __len__(self):
        return len(self.index)

    def __getitem__(self, idx):
        i, k = self.index[idx]
        return self.parts[i][k]


def open_feature_cache(spec):
    """One cache directory, or several separated by commas (ConcatFeatureDataset)."""
    roots = [r for r in str(spec).split(',') if r]
    return FeatureDataset(roots[0]) if len(roots) == 1 else ConcatFeatureDataset(roots)


class DenseCadDataset(Dataset):
    """Cache view for cad-only-768: CAD input rows resampled at `count` points.

    Only sample['points'] changes: the cached robot rows are kept (the model
    drops them by flag, as in cad-only) and the 256 cached CAD rows are replaced
    by `count` rows from the same sampling procedure. Visual tokens, hypothesis,
    target and the 256 loss points are untouched. Before use, a 256-point
    resample must reproduce the cached CAD rows exactly for every sequence.
    """
    def __init__(self, base, dataset_dir, count):
        import trimesh
        from .contracts import geometry_record, mesh_diameter
        from .omy_sequence import sample_cad
        self.base, self.manifest, self.count = base, base.manifest, count
        records = self.manifest['sample_records']
        if len(records) != len(base):
            raise ValueError('sample_records do not cover the cache')
        geometry = {g['sequence']: g for g in self.manifest['geometries']}
        self.rows, self.sequence = {}, [r['sequence'] for r in records]
        for name in sorted(set(self.sequence)):
            seq = Path(dataset_dir) / name
            mesh_rel = json.loads((seq / 'manifest.json').read_text())['mesh']['path']
            mesh = trimesh.load(seq / mesh_rel, force='mesh', process=False)
            diameter = mesh_diameter(mesh)
            if geometry_record(mesh, diameter) != {k: geometry[name][k] for k in ('geometry_version', 'mesh_sha256', 'diameter_m')}:
                raise ValueError('mesh differs from cache geometry: ' + name)
            cached = base[self.sequence.index(name)]['points']
            cached = cached[cached[:, 9] == 0]
            if not torch.equal(self._rows(*sample_cad(mesh, 256), diameter), cached):
                raise ValueError('256-point CAD resample does not reproduce the cache: ' + name)
            self.rows[name] = self._rows(*sample_cad(mesh, count), diameter)

    @staticmethod
    def _rows(cad, normals, diameter):
        return torch.cat((cad / diameter, normals, torch.zeros((len(cad), 5))), -1)

    def __len__(self):
        return len(self.base)

    def __getitem__(self, idx):
        sample = dict(self.base[idx])
        robot = sample['points'][sample['points'][:, 9] == 1]
        sample['points'] = torch.cat((robot, self.rows[self.sequence[idx]]))
        return sample


def collate(samples):
    return {k: [s[k] for s in samples] if k == 'symmetries' else
            torch.stack([s[k] for s in samples]) for k in samples[0]}


def check_splits(train, val):
    if set(train.manifest.get('parent_groups', [])) & set(val.manifest.get('parent_groups', [])):
        raise ValueError('train/validation physical parent overlap')
    if train.manifest.get('splits') and set(train.manifest['splits']) - {'train', 'legacy'}:
        raise ValueError('non-train sequence in training cache')
    if val.manifest.get('splits') and set(val.manifest['splits']) - {'validation', 'legacy'}:
        raise ValueError('non-validation sequence in validation cache')
    for key in ('upstream_commit', 'weight_sha256', 'geometry_version'):
        if train.manifest[key] != val.manifest[key]:
            raise ValueError('cache provenance mismatch: ' + key)
    if semantic_config(train.manifest['cfg']) != semantic_config(val.manifest['cfg']):
        raise ValueError('cache provenance mismatch: cfg')
    if set(train.manifest['sequence_ids']) & set(val.manifest['sequence_ids']):
        raise ValueError('train/validation sequence overlap')


class AnchorBatchSampler:
    """Batches of (anchor index, source) with the legacy shuffle order.

    The anchor permutation comes from torch.utils.data.RandomSampler over the base cache,
    created lazily at the first batch exactly like DataLoader(shuffle=True), so the global
    torch RNG is consumed identically and the anchor order equals the legacy run for the
    same seed. When rollout banks are given, a separate numpy Generator (never the learner
    RNG) picks round(fraction * batch) slots per batch to replace with a rollout candidate
    of the same anchor (sequence, frame_index), and picks the producer with equal probability.
    Anchors without a valid candidate keep the base candidate and are counted as fallback.
    """
    def __init__(self, base, batch_size, banks=(), fraction=0., mix_seed=0, log=None):
        import numpy as np
        self.base, self.batch_size, self.fraction, self.log = base, batch_size, fraction, log
        self.banks = list(banks)
        self.rng = np.random.default_rng(mix_seed)
        self.epoch = 0
        keys = [(r['sequence'], r['frame_index']) for r in base.manifest['sample_records']]
        self.lookup = []
        for bank in self.banks:
            index = {(r['sequence'], r['frame_index']): k for k, r in enumerate(bank.manifest['sample_records'])}
            self.lookup.append([index.get(key) for key in keys])
        self.counts = {}

    def __len__(self):
        return (len(self.base) + self.batch_size - 1) // self.batch_size

    def __iter__(self):
        from torch.utils.data import RandomSampler
        import numpy as np
        order = iter(RandomSampler(self.base))
        counts = {'base': 0, 'rollout': 0, 'fallback': 0, **{f'producer{k}': 0 for k in range(len(self.banks))}}
        batch = []
        def emit(batch):
            n = len(batch); want = int(round(self.fraction * n)) if self.banks else 0
            slots = set(self.rng.choice(n, size=want, replace=False).tolist()) if want else set()
            out = []
            for pos, anchor in enumerate(batch):
                if pos in slots:
                    order_p = self.rng.permutation(len(self.banks))
                    chosen = next((int(b) for b in order_p if self.lookup[b][anchor] is not None), None)
                    if chosen is None:
                        counts['fallback'] += 1; counts['base'] += 1; out.append((anchor, -1, None))
                    else:
                        counts['rollout'] += 1; counts[f'producer{chosen}'] += 1; out.append((anchor, chosen, self.lookup[chosen][anchor]))
                else:
                    counts['base'] += 1; out.append((anchor, -1, None))
            if self.log is not None:
                self.log.write(json.dumps(dict(epoch=self.epoch, batch=[[a, s] for a, s, _ in out])) + '\n')
            return out
        for anchor in order:
            batch.append(anchor)
            if len(batch) == self.batch_size:
                yield emit(batch); batch = []
        if batch:
            yield emit(batch)
        self.counts[self.epoch] = counts
        self.epoch += 1


class MixedCandidateDataset(Dataset):
    """Item (anchor, source, bank_index): base cache sample, or the rollout candidate of that anchor."""
    def __init__(self, base, banks=()):
        self.base, self.banks, self.manifest = base, list(banks), base.manifest

    def __len__(self):
        return len(self.base)

    def __getitem__(self, item):
        anchor, source, index = item
        sample = self.base[anchor] if source < 0 else self.banks[source][index]
        if source >= 0:
            ref = self.base.manifest['sample_records'][anchor]; got = self.banks[source].manifest['sample_records'][index]
            if (ref['sequence'], ref['frame_index']) != (got['sequence'], got['frame_index']):
                raise ValueError('rollout candidate does not match its anchor')
        return sample
