"""Training controls for the robot branch (plan: outputs/omy_validation_5080_007/plan.json).

geometry-random-robot: the robot rows carry no robot information. They are
  replaced by Gaussian xyz (per-axis scale of real robot points in the 003
  training cache), random unit normals, zero motion channels, is_robot = 1.
  Fixed per (sequence, frame index): the same rows in every epoch and at
  evaluation, and the global RNG is never touched.
geometry-shuffled-robot: training/validation robot rows come from a sample of
  a different sequence (real robot shape, wrong state). Evaluation uses the
  measured state, so no evaluation-time change.
"""
import hashlib
import torch
from torch.utils.data import Dataset

# Per-axis mean/std of real robot xyz/diameter in the hypothesis frame,
# 003 training cache (1925 samples), computed before any 007 training.
RANDOM_MEAN = (-0.42, 0.63, -0.04)
RANDOM_STD = (1.20, 0.91, 1.38)
ROBOT_ROWS = 512


def random_robot_rows(sequence, frame_index, count=ROBOT_ROWS):
    seed = int(hashlib.sha256(f'{sequence}:{int(frame_index)}'.encode()).hexdigest()[:15], 16)
    g = torch.Generator().manual_seed(seed)
    xyz = torch.randn((count, 3), generator=g) * torch.tensor(RANDOM_STD) + torch.tensor(RANDOM_MEAN)
    normal = torch.nn.functional.normalize(torch.randn((count, 3), generator=g), dim=-1)
    return torch.cat((xyz, normal, torch.zeros((count, 3)), torch.ones((count, 1)), torch.zeros((count, 1))), -1)


def replace_robot_rows(points, rows):
    """Unbatched [P,11]: robot rows (is_robot == 1) replaced in place order, CAD rows kept."""
    robot = points[:, 9] == 1
    if int(robot.sum()) != len(rows):
        raise ValueError(f'expected {len(rows)} robot rows, got {int(robot.sum())}')
    out = points.clone()
    out[robot] = rows.to(points)
    return out


class RandomRobotDataset(Dataset):
    def __init__(self, base):
        self.base, self.manifest = base, base.manifest
        self.records = self.manifest['sample_records']
        if len(self.records) != len(base): raise ValueError('sample_records do not cover the cache')

    def __len__(self): return len(self.base)

    def __getitem__(self, idx):
        sample = dict(self.base[idx]); r = self.records[idx]
        sample['points'] = replace_robot_rows(sample['points'], random_robot_rows(r['sequence'], r['frame_index']))
        return sample


class ShuffledRobotDataset(Dataset):
    def __init__(self, base):
        self.base, self.manifest = base, base.manifest
        records = self.manifest['sample_records']
        n = len(base)
        if len(records) != n: raise ValueError('sample_records do not cover the cache')
        self.donor = [(i + n // 2) % n for i in range(n)]
        if any(records[i]['sequence'] == records[d]['sequence'] for i, d in enumerate(self.donor)):
            raise ValueError('shuffled donor from the same sequence')

    def __len__(self): return len(self.base)

    def __getitem__(self, idx):
        sample = dict(self.base[idx])
        donor = self.base[self.donor[idx]]['points']
        sample['points'] = replace_robot_rows(sample['points'], donor[donor[:, 9] == 1])
        return sample


TRAINING_VIEWS = {'geometry-random-robot': RandomRobotDataset, 'geometry-shuffled-robot': ShuffledRobotDataset}
