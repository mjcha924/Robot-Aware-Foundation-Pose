import json
import pytest
import torch
from robot_conditioned_pose.contracts import GEOMETRY_VERSION
from robot_conditioned_pose.data import open_feature_cache, FeatureDataset, ConcatFeatureDataset


def _cache(root, name, n, commit='c'):
    root.mkdir()
    files = []
    for k in range(n):
        torch.save({'x': torch.tensor([float(k)]), 'tag': torch.tensor([len(name)])}, root/f'{k:07d}.pt'); files.append(f'{k:07d}.pt')
    (root/'manifest.json').write_text(json.dumps(dict(format_version=3, geometry_version=GEOMETRY_VERSION, upstream_commit=commit,
        weight_sha256='w', hypothesis_mode='previous', cfg={'a': 1, 'ckpt_dir': str(root)}, geometries=[{'sequence': name}],
        sequence_ids=[name], parent_groups=['g'+name], splits=['train'], samples=files,
        sample_records=[dict(sequence=name, frame_index=k) for k in range(n)])))


def test_single_root_is_plain_cache(tmp_path):
    _cache(tmp_path/'a', 'a', 2)
    assert type(open_feature_cache(tmp_path/'a')) is FeatureDataset


def test_concat_reads_all_and_merges_lists(tmp_path):
    _cache(tmp_path/'a', 'a', 2); _cache(tmp_path/'bb', 'bb', 3)
    d = open_feature_cache(f"{tmp_path/'a'},{tmp_path/'bb'}")
    assert isinstance(d, ConcatFeatureDataset) and len(d) == 5
    assert [float(d[i]['x']) for i in range(5)] == [0, 1, 0, 1, 2]
    assert d.manifest['sequence_ids'] == ['a', 'bb'] and d.manifest['splits'] == ['train', 'train']
    assert len(d.manifest['sample_records']) == 5


def test_concat_rejects_mismatch_and_duplicates(tmp_path):
    _cache(tmp_path/'a', 'a', 1); _cache(tmp_path/'b', 'b', 1, commit='other'); _cache(tmp_path/'a2', 'a', 1)
    with pytest.raises(ValueError):
        open_feature_cache(f"{tmp_path/'a'},{tmp_path/'b'}")
    with pytest.raises(ValueError):
        open_feature_cache(f"{tmp_path/'a'},{tmp_path/'a2'}")


def test_concat_allows_repeats_inside_one_cache(tmp_path):
    _cache(tmp_path/'a', 'a', 1); _cache(tmp_path/'b', 'b', 1)
    m = json.loads((tmp_path/'b'/'manifest.json').read_text()); m['sequence_ids'] = ['b', 'b']
    (tmp_path/'b'/'manifest.json').write_text(json.dumps(m))
    assert len(open_feature_cache(f"{tmp_path/'a'},{tmp_path/'b'}")) == 2
