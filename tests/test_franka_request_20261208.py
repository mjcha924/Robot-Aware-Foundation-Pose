import json
import unittest
from pathlib import Path

from data_generation.adapters import failed_grasp_arguments, get_adapter
from data_generation.plan import load_plan

REPO = Path(__file__).resolve().parents[1]


class FrankaRequestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        plan = load_plan(REPO/'configs/generation/franka_request_20261208.json')
        cls.episodes = {e['episode_id']: e for e in plan['episodes']}
        cls.adapter = get_adapter('franka_panda', json.loads((REPO/'configs/generation/franka_request_capture_20261208.json').read_text()))

    def command(self, episode_id):
        return self.adapter.capture_command(self.episodes[episode_id], Path('out/raw'), Path('light.json'))

    def test_grip_limit_options_per_robot(self):
        recipe = {'slip': {'start_carry_frame': [30], 'frames': [24], 'torque_Nm': [.1], 'finger_force_N': [.6]}}
        self.assertIn('--held-weak-torque', failed_grasp_arguments(recipe, 'slip', 0))
        self.assertIn('--held-weak-force', failed_grasp_arguments(recipe, 'slip', 0, robot='franka_panda'))

    def test_marker_uses_ycb_asset_and_own_grasp(self):
        cmd = self.command('franka_panda_cylinder_relative_motion_slip_00_compact_workbench_view_baseline')
        self.assertTrue(cmd[cmd.index('--target-usd')+1].endswith('040_large_marker.usd'))
        self.assertEqual(cmd[cmd.index('--target-mass')+1], '0.03')
        self.assertIn('--held-weak-force', cmd)

    def test_box_keeps_workstation_asset(self):
        cmd = self.command('franka_panda_box_relative_motion_push_00_compact_workbench_view_baseline')
        self.assertNotIn('--target-usd', cmd)
        self.assertIn('--disturbance-force-world-n', cmd)

    def test_partial_occlusion_offset(self):
        test2 = {e['episode_id']: e for e in load_plan(REPO/'configs/generation/franka_test2_20261208.json')['episodes']}
        cmd = self.adapter.capture_command(test2['franka_panda_box_partial_occlusion_00_compact_workbench_view_baseline'], Path('out/raw'), Path('light.json'))
        self.assertEqual(cmd[cmd.index('--occlusion-offset')+1], '0.005')
        self.assertEqual([cmd[i+1] for i, x in enumerate(cmd) if x == '--grasp-yaw'][-1], '0.0')
        cmd = self.command('franka_panda_box_relative_motion_push_00_compact_workbench_view_baseline')
        self.assertNotEqual(cmd[cmd.index('--occlusion-offset')+1], '0.005')

    def test_full_occlusion_hand_yaw_by_kind(self):
        def yaws(cmd):
            return [cmd[i+1] for i, x in enumerate(cmd) if x == '--grasp-yaw']
        # Long sweeps turn the hand to yaw 0; short sweeps keep the object's grasp yaw (90 for the box),
        # because at yaw 0 the short sweep's hand never reached the camera ray (franka_005c).
        self.assertEqual(yaws(self.command('franka_panda_box_full_occlusion_long_00_compact_workbench_view_overhead'))[-1], '0.0')
        self.assertEqual(yaws(self.command('franka_panda_box_full_occlusion_short_00_compact_workbench_view_overhead')), [])  # script default 90
        self.assertEqual(yaws(self.command('franka_panda_cylinder_full_occlusion_short_00_compact_workbench_view_overhead')), ['90'])

    def test_full_occlusion_sweep_and_interval(self):
        episode = self.episodes['franka_panda_box_full_occlusion_short_00_compact_workbench_view_overhead']
        cmd = self.command(episode['episode_id'])
        frames = int(cmd[cmd.index('--sweep-frames')+1])
        self.assertEqual(cmd[cmd.index('--occlusion-offset')+1], '0')
        records = [{'phase': 'approach'}]*40 + [{'phase': 'noncontact_sweep'}]*frames
        self.assertEqual(self.adapter.select_interval(episode, records), (40, 40+frames))
        with self.assertRaises(ValueError):
            self.adapter.select_interval(episode, records[:-1])


if __name__ == '__main__':
    unittest.main()
