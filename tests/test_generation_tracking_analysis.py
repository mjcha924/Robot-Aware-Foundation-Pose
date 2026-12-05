import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from analyze_generation_tracking import source_equivalence, validate_records


class TrackingEvidenceTests(unittest.TestCase):
    def records(self):
        frames = [{'frame_id': str(i)} for i in range(2)]
        metrics = [dict(frame_id=str(i), frame_index=i, symmetry_surface_error_m=.001) for i in range(2)]
        poses = [dict(frame_id=str(i), frame_index=i, T_camera_mesh=np.eye(4).tolist()) for i in range(2)]
        return frames, metrics, poses

    def test_same_length_wrong_frames_are_rejected(self):
        records = self.records()
        validate_records(*records)
        for output in (1, 2):
            bad = copy.deepcopy(records)
            bad[output][1]['frame_id'] = 'different-source-frame'
            with self.assertRaisesRegex(ValueError, 'mismatched'):
                validate_records(*bad)

    def test_partial_or_nonfinite_output_cannot_enter_aggregate(self):
        frames, metrics, poses = self.records()
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            validate_records(frames, metrics[:-1], poses)
        metrics[1]['symmetry_surface_error_m'] = float('nan')
        with self.assertRaisesRegex(ValueError, 'metric'):
            validate_records(frames, metrics, poses)
        frames, metrics, poses = self.records()
        poses[1]['T_camera_mesh'][0][0] = float('nan')
        with self.assertRaisesRegex(ValueError, 'pose'):
            validate_records(frames, metrics, poses)

    def test_equivalence_rejects_runtime_change_and_unsafe_revision(self):
        with patch('analyze_generation_tracking.subprocess.check_output', return_value='scripts/analyze_newdata.py\n'):
            proof = source_equivalence('/repo', 'a' * 40, 'b' * 40)
            self.assertEqual(proof['changed_files'], ['scripts/analyze_newdata.py'])
        with patch('analyze_generation_tracking.subprocess.check_output', return_value='src/tracker.py\n'):
            with self.assertRaisesRegex(ValueError, 'runtime changed'):
                source_equivalence('/repo', 'a' * 40, 'b' * 40)
        with self.assertRaisesRegex(ValueError, 'Invalid source'):
            source_equivalence('/repo', '--invalid', 'b' * 40)


if __name__ == '__main__':
    unittest.main()
