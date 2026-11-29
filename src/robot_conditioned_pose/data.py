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
