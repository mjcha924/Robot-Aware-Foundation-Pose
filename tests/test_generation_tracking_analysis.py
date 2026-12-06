import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from analyze_generation_tracking import source_equivalence, validate_records
from run_reserved_generation_tracking import reserved_index


class TrackingEvidenceTests(unittest.TestCase):
    def test_reserved_evaluation_requires_complete_family_and_lighting(self):
        protocol=json.loads((Path(__file__).resolve().parents[1]/'configs/generation/completion_protocol_20261205.json').read_text())
        samples=[]
        for episode in protocol['episodes']:
            if episode['split']!='validation':continue
            for light in ('baseline','weak_diffuse','side'):
                identifier=episode['episode_id']
                samples.append(dict(sequence_id=identifier if light=='baseline' else identifier+'__lighting_'+light,
                    physical_parent_sequence_id=identifier,parent_group_id=episode['parent_group_id'],lighting=light,
                    role='evaluation',split='validation',factors={'robot':episode['robot'],'object':episode['object'],'motion':episode['design']['motion']}))
        index={'samples':samples};self.assertEqual(reserved_index(index,protocol)['physical_sequences'],3)
        with self.assertRaises(ValueError):reserved_index({'samples':samples[:-1]},protocol)
        for field,value in [('role','development'),('parent_group_id','wrong-parent')]:
            bad=copy.deepcopy(index);bad['samples'][1][field]=value
            with self.assertRaises(ValueError):reserved_index(bad,protocol)
        bad=copy.deepcopy(index);bad['samples'][1]['factors']['motion']='compact'
        with self.assertRaises(ValueError):reserved_index(bad,protocol)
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
