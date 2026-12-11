"""Run an SG2 clip batch defined in a config (e.g. configs/sg2/batch_realism_001.json), one clip at a time.

Per clip (pose x scenario): capture -> export right-arm geometry -> package -> check_sg2_clip -> check_sg2_grasp
(grasp scenarios) -> fk_sg2 -> replay_sg2_fk -> preview -> ZED depth variant -> check_sg2_clip on the variant, then
the batch's own acceptance items (head motion during carry, depth-model consistency). Every step's log is kept next
to its output. A clip whose result.json exists is skipped, so the batch can be resumed. Writes <out>/batch_report.json.

Isaac steps (capture, geometry export, FK replay) take the shared generation GPU lock themselves.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
from scipy.spatial.transform import Rotation

REPO = Path(__file__).resolve().parents[2]


def run(cmd, log, env=None):
    t0 = time.time()
    with open(log, 'w') as f:
        code = subprocess.run([str(c) for c in cmd], cwd=REPO, stdout=f, stderr=subprocess.STDOUT, env=env).returncode
    return {'exit': code, 'seconds': round(time.time()-t0, 1), 'log': str(log)}


def report(path):
    return json.loads(Path(path).read_text()) if Path(path).exists() else None


def camera_rotation_during_carry(sample):
    m = json.loads((sample/'manifest.json').read_text())
    obs = [json.loads(x) for x in (sample/'robot_observations.jsonl').read_text().splitlines()]
    seg = json.loads((sample/m['robot_tracking']['segments_file']).read_text())
    idx = {s['phase']: (int(s['start_frame_id']), int(s['stop_frame_id_exclusive'])) for s in seg}
    ref = np.asarray(obs[idx['hold'][1]-1]['T_world_camera'])[:3, :3]
    rot = [np.rad2deg(Rotation.from_matrix(ref.T@np.asarray(obs[i]['T_world_camera'])[:3, :3]).magnitude())
           for i in range(idx['lift'][0], idx['place'][1])]
    return float(max(rot))


def depth_model_consistency(variant):
    rec = json.loads((variant/'validation/zed_depth_model.json').read_text())
    frames = [f for f in rec['frames'] if f['box_samples'] > 50]
    n = np.array([f['box_samples'] for f in frames], dtype=float)
    std = np.sqrt(np.sum(n*np.array([f['box_residual_std_mm'] for f in frames])**2)/n.sum())
    sigma = float(np.median([f['box_predicted_sigma_median_mm'] for f in frames]))
    median = float(np.median([f['box_residual_median_mm'] for f in frames]))
    return {'frames_used': len(frames), 'pooled_residual_std_mm': float(std), 'predicted_sigma_mm': sigma,
            'ratio': float(std/sigma), 'median_residual_mm': median,
            'mean_box_valid_fraction': float(np.mean([f['box_valid_fraction'] for f in rec['frames']])),
            'mean_occluded_fraction': float(np.mean([f['occluded_in_right_view_fraction'] for f in rec['frames']])),
            'mean_outside_right_view_fraction': float(np.mean([f['outside_right_view_fraction'] for f in rec['frames']]))}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('config', type=Path)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--asset-dir', type=Path, default=REPO/'outputs/sg2_asset_001')
    p.add_argument('--model', type=Path, default=REPO/'outputs/omy_target_model_001')
    p.add_argument('--isaac-python', default=os.environ.get('SG2_ISAAC_PYTHON'), help='Isaac Sim 6.2 python (or SG2_ISAAC_PYTHON)')
    p.add_argument('--python', default=sys.executable, help='Python with numpy/scipy/opencv/matplotlib')
    p.add_argument('--only', nargs='*', help='Clip ids to run (default all), e.g. p1_grasp')
    a = p.parse_args()
    if not a.isaac_python:
        raise SystemExit('Give --isaac-python or set SG2_ISAAC_PYTHON')
    cfg = json.loads(a.config.read_text()); acc = cfg['acceptance']
    env = dict(os.environ, OMNI_KIT_ACCEPT_EULA='YES')
    A = a.asset_dir; out = a.output; out.mkdir(parents=True, exist_ok=True)
    clips = [(f'{pk}_{sk}', pk, sk) for pk in cfg['poses'] for sk in cfg['scenarios']]
    results = {}
    for cid, pk, sk in clips:
        if a.only and cid not in a.only:
            continue
        d = out/cid; d.mkdir(exist_ok=True)
        if (d/'result.json').exists():
            results[cid] = json.loads((d/'result.json').read_text()); continue
        pose, sc = cfg['poses'][pk], cfg['scenarios'][sk]
        cap, geo, smp, var = d/'capture', d/'geometry', d/'sample', d/'sample_zeddepth'
        seq = f"{cfg['batch_id']}_{cid}"
        steps = {}; r = {'clip': cid, 'pose': pose, 'scenario': sk, 'sequence_id': seq}
        print('CLIP', cid, flush=True)
        if not (cap/'diagnostics.json').exists():
            if cap.exists():
                cap.rename(d/f'capture_failed_{int(time.time())}')
            steps['capture'] = run([a.isaac_python, 'scripts/sg2/capture_sg2_head.py', '--mode', sc['mode'],
                                    '--box-xy', *pose['box_xy'], '--box-yaw-deg', pose['box_yaw_deg'],
                                    *cfg['common_capture_args'], *sc['args'],
                                    '--asset', A/'convert_001/usd/ffw_sg2_follower/ffw_sg2_follower.usda',
                                    '--asset-record', A/'convert_001/asset_record.json', '--output', cap], d/'capture.log', env)
            if steps['capture']['exit'] != 0:
                r.update(steps=steps, passed=False, failed_step='capture'); results[cid] = r
                (d/'result.json').write_text(json.dumps(r, indent=1)); continue
        links = json.loads((cap/'diagnostics.json').read_text())['right_arm_hand_links']
        if not (geo/'manifest.json').exists():
            steps['geometry'] = run([a.isaac_python, 'scripts/export_robot_geometry.py', '--scene', cap/'capture_scene.usda',
                                     '--inventory', cap/'joint_inventory.json', '--output', geo, '--links', *links, '--skip-empty'], d/'geometry.log', env)
        if not (smp/'manifest.json').exists():
            steps['package'] = run([a.python, 'scripts/sg2/package_sg2_clip.py', cap, smp, '--robot-geometry', geo,
                                    '--model', a.model, '--sequence-id', seq], d/'package.log')
        if not (smp/'manifest.json').exists():
            r.update(steps=steps, passed=False, failed_step='package'); results[cid] = r
            (d/'result.json').write_text(json.dumps(r, indent=1)); continue
        steps['check_clip'] = run([a.python, 'scripts/sg2/check_sg2_clip.py', smp], d/'check_clip.log')
        if sc['mode'] == 'grasp':
            steps['check_grasp'] = run([a.python, 'scripts/sg2/check_sg2_grasp.py', smp], d/'check_grasp.log')
        steps['fk'] = run([a.python, 'scripts/sg2/fk_sg2.py', smp, '--raw', cap], d/'fk.log')
        steps['replay'] = run([a.isaac_python, 'scripts/sg2/replay_sg2_fk.py', smp, '--raw', cap], d/'replay.log', env)
        steps['preview'] = run([a.python, 'scripts/sg2/preview_sg2_clip.py', smp, '--sheet', smp/'validation/rgbd_preview_sheet.png'], d/'preview.log')
        if not (var/'manifest.json').exists():
            steps['zed_depth'] = run([a.python, 'scripts/sg2/zed_depth_model.py', smp, var], d/'zed_depth.log')
        steps['check_clip_zeddepth'] = run([a.python, 'scripts/sg2/check_sg2_clip.py', var], d/'check_clip_zeddepth.log')
        checks = {'check_sg2_clip': bool((report(smp/'validation/clip_check.json') or {}).get('passed')),
                  'fk_sg2': bool((report(smp/'validation/fk/fk_report.json') or {}).get('passed')),
                  'replay_sg2_fk': bool((report(smp/'validation/fk_replay/report.json') or {}).get('passed')),
                  'zed_depth_check_sg2_clip': bool((report(var/'validation/clip_check.json') or {}).get('passed'))}
        details = {}
        if sc['mode'] == 'grasp':
            g = report(smp/'validation/grasp_check.json') or {}
            checks['check_sg2_grasp'] = bool(g.get('passed')); details['grasp_checks'] = g.get('checks')
            if g:
                gd = g['details']
                details['grasp'] = {'slip_mm': gd['hand_object_relative_motion']['max_translation_mm'],
                                    'slip_deg': gd['hand_object_relative_motion']['max_rotation_deg'],
                                    'lift_m': gd['lift']['box_rise_m'], 'place_error_mm': gd['placement']['position_error_mm'],
                                    'tilt_deg': gd['placement']['tilt_deg']}
        if '--carry-head-yaw' in sc['args']:
            rot = camera_rotation_during_carry(smp); details['camera_rotation_during_carry_deg'] = rot
            checks['camera_moves_during_carry'] = rot >= acc['grasp_head_clips']['camera_rotation_during_carry_min_deg']
        if (var/'validation/zed_depth_model.json').exists():
            dm = depth_model_consistency(var); details['zed_depth'] = dm
            lo, hi = acc['zed_depth_variant']['residual_std_over_predicted_sigma']
            checks['zed_depth_model_consistency'] = (lo <= dm['ratio'] <= hi and
                                                    abs(dm['median_residual_mm']) <= acc['zed_depth_variant']['residual_median_max_abs_mm'])
        r.update(steps=steps, checks=checks, details=details, passed=all(checks.values()))
        results[cid] = r
        (d/'result.json').write_text(json.dumps(r, indent=1))
        print('RESULT', cid, 'PASS' if r['passed'] else 'FAIL', json.dumps(checks), flush=True)
    summary = {'batch_id': cfg['batch_id'], 'config': str(a.config), 'clips': len(results),
               'passed': sorted(k for k, v in results.items() if v.get('passed')),
               'failed': sorted(k for k, v in results.items() if not v.get('passed')), 'results': results}
    (out/'batch_report.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: summary[k] for k in ('clips', 'passed', 'failed')}, indent=1))


if __name__ == '__main__':
    main()
