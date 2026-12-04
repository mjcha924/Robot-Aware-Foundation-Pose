"""Fail-closed qualification of lighting-only derivatives; no simulation imports."""
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def photometry(rgb, baseline, mask, policy):
    if rgb.dtype!=np.uint8 or baseline.dtype!=np.uint8 or rgb.shape!=baseline.shape or rgb.ndim!=3 or rgb.shape[2]!=3:
        raise ValueError('Expected aligned RGB8 images')
    if mask.shape!=rgb.shape[:2]:raise ValueError('Mask shape mismatch')
    luma=rgb.astype(float)@np.array([.2126,.7152,.0722])
    reference=baseline.astype(float)@np.array([.2126,.7152,.0722])
    target=luma[mask];visible=len(target)>=policy['minimum_target_pixels']
    m=dict(mean_luma=float(luma.mean()),dark_fraction=float((luma<5).mean()),
           white_fraction=float((luma>250).mean()),visible_target_pixels=len(target),
           target_luma_p90=float(np.percentile(target,90)) if visible else None,
           target_luma_p10=float(np.percentile(target,10)) if visible else None,
           mean_rgb_change_8bit=float(np.abs(rgb.astype(float)-baseline).mean()),
           log_luma_ratio=float(np.log((luma.mean()+1)/(reference.mean()+1))))
    m['passed']=bool(policy['minimum_mean_luma']<=m['mean_luma']<=policy['maximum_mean_luma']
        and m['dark_fraction']<=policy['maximum_dark_fraction'] and m['white_fraction']<=policy['maximum_white_fraction']
        and (not visible or (m['target_luma_p90']>=policy['minimum_target_luma_p90'] and m['target_luma_p10']<=policy['maximum_target_luma_p10'])))
    return m


def temporal_checks(metrics,policy):
    if not metrics:return dict(passed=False,error='No frames')
    ratios=np.asarray([m['log_luma_ratio'] for m in metrics],dtype=float)
    change=float(np.mean([m['mean_rgb_change_8bit'] for m in metrics]))
    jump=float(np.abs(np.diff(ratios)).max()) if len(ratios)>1 else 0.
    return dict(passed=bool(np.isfinite(ratios).all() and jump<=policy['maximum_temporal_log_luma_ratio_jump'] and change>=policy['minimum_mean_rgb_change_8bit']),
                maximum_log_luma_ratio_jump=jump,mean_rgb_change_8bit=change)


def qualify(parent,replay,policy_path):
    parent=Path(parent);replay=Path(replay);policy=read(policy_path)
    if policy!=read(Path(__file__).resolve().parents[2]/'configs/generation/lighting_acceptance.json'):
        raise ValueError('Use the committed versioned lighting policy')
    status=read(parent/'status.json');episode=read(parent/'episode.json');sample=parent/'sample'
    if status.get('accepted') is not True or status['episode_id']!=episode['episode_id']:raise ValueError('Parent is not accepted')
    for path,key in [('delivery_audit.json','passed'),('sample/validation/acceptance.json','technical_pass'),('sample/validation/expansion_acceptance.json','passed')]:
        if read(parent/path).get(key) is not True:raise ValueError('Missing parent acceptance: '+path)
    report=read(replay/'replay_report.json');manifest=read(sample/'manifest.json');n=manifest['frame_count']
    if report.get('schema_version')!=2 or report.get('geometry_consistency_passed') is not True or report.get('physics_resimulated') is not False:raise ValueError('Unverified replay')
    if report['parent_manifest_sha256']!=sha(sample/'manifest.json') or report['parent_episode_sha256']!=sha(parent/'episode.json') or report['source_diagnostics_sha256']!=sha(parent/'raw/diagnostics.json'):raise ValueError('Replay lineage hash mismatch')
    if report['parent_scene_sha256']!=sha(parent/'raw/capture_scene.usda') or report['parent_scene_sha256']!=sha(sample/'validation/capture_scene.usda'):
        raise ValueError('Physical scene changed since parent acceptance')
    variant=report['variant']
    if variant not in episode['variants'][1:] or variant['kind']!='state_replay' or report['episode_id']!=episode['episode_id'] or report['parent_group_id']!=episode['parent_group_id'] or report['split']!=episode['split']:
        raise ValueError('Replay identity/split/variant mismatch')
    if sha(replay/'replay_snapshot.py')!=report['replay_script_sha256']:raise ValueError('Replay generator snapshot mismatch')
    if read(replay/'lighting_config.json')!=variant['lighting']:raise ValueError('Lighting recipe mismatch')
    expected_light_hash=hashlib.sha256(json.dumps(variant['lighting'],sort_keys=True).encode()).hexdigest()
    if report['lighting']!={'name':variant['lighting']['name'],'config_sha256':expected_light_hash,'constant_within_episode':True}:raise ValueError('Applied lighting evidence mismatch')
    expected=[f'{i:06d}' for i in range(n)]
    for root in (sample,replay):
        for folder in ('rgb','depth','masks'):
            if sorted(p.stem for p in (root/folder).glob('*.png'))!=expected:raise ValueError('Incomplete or extra modality frames')
    rows=[json.loads(line) for line in (sample/'frames.jsonl').read_text().splitlines()]
    if len(rows)!=n or len(report['frames'])!=n:raise ValueError('Replay frame inventory mismatch')
    images={};metrics=[]
    for i,(truth,record) in enumerate(zip(rows,report['frames'])):
        stem=f'{i:06d}.png';pose=record['pose_max_abs_error']
        if record['frame_id']!=expected[i] or record['source_frame']!=truth['parent_frame_id'] or not np.isclose(record['timestamp_s'],truth['timestamp_s'],atol=1e-9,rtol=0) or not np.isfinite(pose) or pose<0 or pose>policy['maximum_pose_error'] or record['geometry_passed'] is not True:
            raise ValueError('Replay state/frame mismatch')
        rgb=np.asarray(Image.open(replay/'rgb'/stem));baseline=np.asarray(Image.open(sample/'rgb'/stem))
        if rgb.shape!=(manifest['image']['height'],manifest['image']['width'],3):raise ValueError('RGB resolution differs from parent')
        mask=np.asarray(Image.open(replay/'masks'/stem));oldmask=np.asarray(Image.open(sample/'masks'/stem))
        depth=np.asarray(Image.open(replay/'depth'/stem));olddepth=np.asarray(Image.open(sample/'depth'/stem))
        if mask.dtype!=np.uint8 or not np.isin(mask,[0,255]).all() or depth.dtype!=np.uint16 or depth.shape!=mask.shape or not np.array_equal(mask,oldmask):raise ValueError('Changed geometry masks or malformed images')
        if not np.array_equal(depth>0,olddepth>0):raise ValueError('Changed depth validity')
        valid=depth>0
        if not valid.any():raise ValueError('No valid depth')
        error=np.abs(depth[valid].astype(float)-olddepth[valid])*.001;p95=float(np.percentile(error,95));maximum=float(error.max())
        if p95>policy['maximum_depth_p95_m'] or maximum>policy['maximum_depth_error_m']:raise ValueError('Changed replay depth geometry')
        m=photometry(rgb,baseline,mask>0,policy);m.update(frame_id=expected[i],depth_p95_m=p95,depth_max_m=maximum)
        metrics.append(m)
        for folder in ('rgb','depth','masks'):images[folder+'/'+stem]=sha(replay/folder/stem)
    temporal=temporal_checks(metrics,policy);passed=all(m['passed'] for m in metrics) and temporal['passed']
    return dict(schema_version=1,passed=passed,episode_id=episode['episode_id'],variant=variant,frames=n,
        parent_group_id=episode['parent_group_id'],split=episode['split'],role=episode['role'],independent_episode_increment=0,
        parent_manifest_sha256=sha(sample/'manifest.json'),parent_episode_sha256=sha(parent/'episode.json'),replay_report_sha256=sha(replay/'replay_report.json'),
        policy=policy,policy_sha256=sha(policy_path),all_masks_identical=True,all_depth_validity_identical=True,
        temporal=temporal,frame_metrics=metrics,replay_payload_sha256=images,
        geometry_interpretation='RGB is re-rendered at the recorded states. Canonical delivery retains the original depth, masks, poses and timestamps after exact mask and bounded replay-depth agreement.',
        scope='Development appearance/geometry qualification; not tracking accuracy, real-world realism or independent physics.')
