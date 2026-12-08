"""2026-12-08 tracking request: new plan scenarios, test2 split and disk trimming."""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from data_generation.plan import DELIVERED, MECHANISM, SCENARIOS, build_plan
from data_generation.trim import plan_trim, trim_capture


def base_config(**changes):
    config = {'version': 1, 'role': 'development', 'robot': 'omy', 'objects': ['box'],
              'scenarios': ['relative_motion_push'], 'repetitions': 1, 'seed': 5, 'split': 'train',
              'lighting': [{'name': 'baseline', 'lights': []}]}
    config.update(changes)
    return config


class PlanTests(unittest.TestCase):
    def test_variants_keep_tracker_labels(self):
        self.assertEqual(DELIVERED['relative_motion_slip'], 'relative_motion')
        self.assertEqual(DELIVERED['full_occlusion_long'], 'full_occlusion')
        self.assertEqual(DELIVERED['hidden_grasp'], 'grasp_transport')
        self.assertEqual(DELIVERED['grasp_transport'], 'grasp_transport')
        self.assertEqual(MECHANISM['relative_motion_regrasp'], 'regrasp')
        self.assertEqual(set(DELIVERED), set(SCENARIOS))
        self.assertTrue(set(DELIVERED.values()) <= {'partial_occlusion', 'full_occlusion', 'relative_motion',
                                                     'grasp_transport', 'release_retreat'})

    def test_test2_split_allowed_only_for_evaluation(self):
        plan = build_plan(base_config(role='evaluation', split='test2', scenarios=list(SCENARIOS)))
        self.assertTrue(all(e['split'] == 'test2' for e in plan['episodes']))
        with self.assertRaises(ValueError):
            build_plan(base_config(split='test2'))
        with self.assertRaises(ValueError):
            build_plan(base_config(role='evaluation', split='test'))

    def test_seeds_and_groups_differ_between_splits(self):
        train = build_plan(base_config())
        test = build_plan(base_config(role='evaluation', split='test2', seed=6))
        self.assertFalse({e['parent_group_id'] for e in train['episodes']} &
                         {e['parent_group_id'] for e in test['episodes']})


class TrimTests(unittest.TestCase):
    def make_capture(self, root, delivered=range(2, 6), frames=8):
        raw, sample = root / 'raw', root / 'sample'
        for folder in ('rgb', 'depth', 'masks'):
            (raw / folder).mkdir(parents=True)
            (sample / folder).mkdir(parents=True)
            for i in range(frames):
                (raw / folder / f'{i:06d}.png').write_bytes(bytes([i]) * 10)
            for j, i in enumerate(delivered):
                os.link(raw / folder / f'{i:06d}.png', sample / folder / f'{j:06d}.png')
        (raw / 'diagnostics.json').write_text('{}')
        return raw, sample

    def test_accepted_keeps_delivered_and_first_last(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            raw, sample = self.make_capture(root)
            record = trim_capture(root, accepted=True)
            left = sorted(p.name for p in (raw / 'rgb').iterdir())
            self.assertEqual(left, [f'{i:06d}.png' for i in (0, 2, 3, 4, 5, 7)])
            self.assertEqual(sorted(p.name for p in (raw / 'depth').iterdir()), [f'{i:06d}.png' for i in range(2, 6)])
            self.assertEqual(len(list((sample / 'rgb').iterdir())), 4)
            self.assertEqual(record['removed_files'], 2 + 4 + 4)
            self.assertTrue((raw / 'diagnostics.json').exists())
            with self.assertRaises(FileExistsError):
                trim_capture(root, accepted=True)

    def test_rejected_removes_all_frames_but_reports(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            raw, sample = self.make_capture(root)
            record = trim_capture(root, accepted=False)
            self.assertEqual(list(raw.glob('*/*.png')) + list(sample.glob('*/*.png')), [])
            self.assertTrue((raw / 'diagnostics.json').exists())
            self.assertEqual(json.loads((root / 'trim_record.json').read_text())['removed_files'], record['removed_files'])

    def test_dry_run_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            raw, _ = self.make_capture(root)
            before = sorted(raw.rglob('*'))
            trim_capture(root, accepted=True, dry_run=True)
            self.assertEqual(before, sorted(raw.rglob('*')))
            self.assertFalse((root / 'trim_record.json').exists())


if __name__ == '__main__':
    unittest.main()
