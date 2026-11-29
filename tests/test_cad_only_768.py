"""cad-only-768: only the model-input CAD rows change; loss points and robot rows stay."""
import json
import sys
from pathlib import Path
import pytest
import torch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
sys.path.insert(0, str(ROOT/'tests'))
from robot_conditioned_pose.omy_sequence import OmySequence
from robot_conditioned_pose.model import RobotConditionedRefiner, select_cad_rows
from robot_conditioned_pose.contracts import geometry_record, mesh_diameter
from robot_conditioned_pose.data import DenseCadDataset
from test_omy_training_integration import fixture


@pytest.fixture
def seq(tmp_path):
    root = tmp_path/'seq'; root.mkdir(); fixture(root); return root


def test_reader_input_cad_count(seq):
    clean, dense = OmySequence(seq), OmySequence(seq)
    dense.set_input_cad_points(768)
    a, b = clean.points(1, torch.eye(4), 1.), dense.points(1, torch.eye(4), 1.)
    assert a.shape == (768, 11) and b.shape == (1280, 11)
    torch.testing.assert_close(b[:512], a[:512])            # robot rows unchanged
    assert (b[512:, 9] == 0).all() and (b[512:, 3:] [:, 3:] == 0).all()
    torch.testing.assert_close(dense.cad, clean.cad)        # loss points stay 256
    dense.set_input_cad_points(256)
    torch.testing.assert_close(dense.points(1, torch.eye(4), 1.), a)


class Heads(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.encodeA, self.encodeAB = torch.nn.Identity(), torch.nn.Identity()
        self.trans_head, self.rot_head = torch.nn.Linear(512, 3), torch.nn.Linear(512, 3)


def test_model_requires_768_cad_rows(seq):
    reader = OmySequence(seq)
    model = RobotConditionedRefiner(Heads(), mode='cad-only-768').eval()
    visual = torch.zeros(1, 4, 512)
    with pytest.raises(ValueError, match='768'):
        model.forward_tokens(visual, reader.points(1, torch.eye(4), 1.)[None])
    reader.set_input_cad_points(768)
    dense = reader.points(1, torch.eye(4), 1.)[None]
    out = model.forward_tokens(visual, dense)
    # Robot rows have no effect: same output with robot rows removed.
    torch.testing.assert_close(model.forward_tokens(visual, select_cad_rows(dense)), out)


def test_dense_dataset_replaces_only_cad_input(seq, tmp_path):
    reader = OmySequence(seq)
    diameter = mesh_diameter(reader.mesh)
    sample = dict(visual=torch.randn(4, 512), points=reader.points(1, torch.eye(4), diameter),
                  hypothesis=torch.eye(4), target=torch.eye(4), cad=reader.cad, diameter=torch.tensor(diameter))
    class Base:
        manifest = dict(sample_records=[dict(sequence='seq', frame_index=1)],
                        geometries=[dict(sequence='seq', **geometry_record(reader.mesh, diameter))])
        def __len__(self): return 1
        def __getitem__(self, i): return sample
    view = DenseCadDataset(Base(), tmp_path, 768)
    out = view[0]
    assert out['points'].shape == (1280, 11)
    torch.testing.assert_close(out['points'][:512], sample['points'][:512])
    for k in ('visual', 'hypothesis', 'target', 'cad', 'diameter'):
        assert out[k] is sample[k]
    reader.set_input_cad_points(768)
    torch.testing.assert_close(out['points'], reader.points(1, torch.eye(4), diameter), rtol=0, atol=0)
    # A cache whose CAD rows do not match the resample is rejected.
    sample['points'] = sample['points'].clone(); sample['points'][600, 0] += 1e-3
    with pytest.raises(ValueError, match='reproduce'):
        DenseCadDataset(Base(), tmp_path, 768)
