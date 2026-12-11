"""Derive a ZED-like stereo depth variant of a packaged SG2 clip.

The base sample's depth is the simulator's ideal render. The stock AI Worker config runs the ZED Mini at VGA with
depth off (ffw_bringup/config/common/common_stereo.yaml: depth_mode NONE), so a tracker on the real robot would
use ZED stereo depth once it is turned on. This script writes a second sample whose depth/ is a parametric model of
that stereo depth; every other tracker input is the base sample's (hard links for images and meshes). The ideal
depth stays available as validation/depth_ideal/.

Model, per frame (depth z in metres, left optical frame):
1. Left-right occlusion. Each left pixel is back-projected and projected into the right camera, rendered with the
   capture (same K, the URDF's ZED Mini baseline). It is invalid where it falls outside the right image, or where the
   right view's rendered depth is nearer than the point by more than `occlusion_tolerance` (hidden from the right
   camera). The ZED SDK leaves such pixels invalid unless fill mode is on (stock: off).
2. Edge fattening. Within `edge_px` of a depth discontinuity (a nearer pixel more than `edge_jump` of the depth
   closer), a pixel takes the nearer depth, as window-based matching does at object borders.
3. Disparity noise. d = fx*B/z; d' = d + sigma_d*n with n a unit-variance Gaussian field correlated over
   `correlation_px` (matching windows and the neural refinement correlate neighbouring pixels); z' = fx*B/d'.
   sigma_d = 0.10 px reproduces the ZED Mini datasheet accuracy at the VGA focal length, read as one standard
   deviation: 1.5 % at 3 m (2018 datasheet), 1.0 % at 2 m and 1.8 % at 4 m (later Stereolabs figures). If those
   figures were measured at a higher resolution, VGA depth is noisier than this. Noise is independent per frame
   (the SDK's temporal depth stabilization is not modelled).
4. Range. Invalid outside [min_depth, max_depth] = [0.1, 10] m (stock zedm.yaml).
5. Rounded to uint16 millimetres, 0 = invalid.

The ZED SDK's confidence filtering (stock depth_confidence 95, texture confidence 100) removes few pixels and is not
modelled; nor are textureless-surface failures, which the SDK's neural depth mode largely fills.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import zlib

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, minimum_filter

DEFAULTS = {'sigma_disparity_px': .10, 'correlation_px': 2., 'edge_px': 1, 'edge_jump': .03,
            'occlusion_tolerance_m': .005, 'occlusion_tolerance_rel': .01, 'min_depth_m': .1, 'max_depth_m': 10.}
# Copied (small, may be rewritten by later checks) or hard-linked (large, immutable) from the base sample.
LINK_DIRS = ['rgb', 'masks', 'mesh', 'robot', 'validation/masks', 'validation/right_arm_masks',
             'validation/right_camera/rgb', 'validation/right_camera/depth']
COPY_FILES = ['cam_K.txt', 'robot_observations.jsonl', 'previous_robot_state.json', 'frames.jsonl',
              'validation/contacts.jsonl', 'validation/segments.json', 'validation/camera.json', 'validation/articulation.json',
              'validation/diagnostics.json', 'validation/capture_provenance.json', 'validation/generator_snapshot.py']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def model_frame(z, z_right, K, T_right_left, params, rng):
    """Returns (model depth in metres, 0 = invalid; dict of boolean masks by cause)."""
    H, W = z.shape; fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
    B = float(np.linalg.norm(T_right_left[:3, 3]))
    valid = z > 0
    v, u = np.mgrid[0:H, 0:W].astype(np.float64)
    X = np.stack([(u-cx)/fx*z, (v-cy)/fy*z, z], axis=-1)
    Xr = X@T_right_left[:3, :3].T+T_right_left[:3, 3]
    with np.errstate(divide='ignore', invalid='ignore'):
        ur = fx*Xr[..., 0]/Xr[..., 2]+cx; vr = fy*Xr[..., 1]/Xr[..., 2]+cy
    ui = np.rint(ur).astype(np.int64); vi = np.rint(vr).astype(np.int64)
    inside = valid & (ui >= 0) & (ui < W) & (vi >= 0) & (vi < H)
    outside = valid & ~inside
    zr = np.zeros_like(z); zr[inside] = z_right[vi[inside], ui[inside]]
    tol = params['occlusion_tolerance_m']+params['occlusion_tolerance_rel']*Xr[..., 2]
    occluded = inside & (zr > 0) & (zr < Xr[..., 2]-tol)
    # edge fattening on the ideal depth (invalid pixels never pull: they are set far for the minimum)
    far = np.where(valid, z, np.inf)
    near = minimum_filter(far, size=2*params['edge_px']+1, mode='nearest')
    fattened = valid & np.isfinite(near) & (z-near > params['edge_jump']*z)
    zf = np.where(fattened, near, z)
    # correlated disparity noise
    n = gaussian_filter(rng.standard_normal((H, W)), params['correlation_px'], mode='reflect')
    n /= n.std()
    with np.errstate(divide='ignore', invalid='ignore'):
        d = fx*B/zf
        dn = d+params['sigma_disparity_px']*n
        zn = np.where(valid & (dn > 0), fx*B/dn, 0.)
    out_of_range = valid & ((zn < params['min_depth_m']) | (zn > params['max_depth_m']))
    invalid = ~valid | outside | occluded | out_of_range
    return np.where(invalid, 0., zn), {'outside_right_view': outside, 'occluded_in_right_view': occluded,
                                        'out_of_range': out_of_range, 'fattened': fattened, 'baseline_m': B}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('base', type=Path, help='Packaged sample with validation/right_camera/')
    p.add_argument('output', type=Path)
    p.add_argument('--suffix', default='_zeddepth', help='Appended to the base sequence id')
    p.add_argument('--seed', type=int, default=20261211)
    for k, v in DEFAULTS.items():
        p.add_argument('--'+k.replace('_', '-'), type=type(v), default=v)
    a = p.parse_args()
    params = {k: getattr(a, k) for k in DEFAULTS}
    base, out = a.base, a.output
    m = json.loads((base/'manifest.json').read_text())
    camera = json.loads((base/'validation/camera.json').read_text())
    if not camera.get('right'):
        raise SystemExit('Base capture has no right camera (capture with --right-camera)')
    K = np.asarray(m['camera']['K'], dtype=np.float64)
    T_right_left = np.linalg.inv(np.asarray(camera['right']['T_left_optical_right_optical']))
    out.mkdir(parents=True, exist_ok=False)
    for d in LINK_DIRS:
        if not (base/d).is_dir():
            continue
        (out/d).mkdir(parents=True, exist_ok=True)
        for f in sorted((base/d).iterdir()):
            os.link(f, out/d/f.name)
    for f in COPY_FILES:
        if (base/f).exists():
            (out/f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(base/f, out/f)
    (out/'depth').mkdir(); (out/'validation/depth_ideal').mkdir()
    labels = [json.loads(x) for x in (base/m['frames_file']).read_text().splitlines()]
    stats = []
    seq_key = zlib.crc32(m['sequence_id'].encode())
    for i, l in enumerate(labels):
        fid = l['frame_id']
        os.link(base/'depth'/(fid+'.png'), out/'validation/depth_ideal'/(fid+'.png'))
        z = np.asarray(Image.open(base/'depth'/(fid+'.png')), dtype=np.float64)/1000.
        zr = np.asarray(Image.open(base/'validation/right_camera/depth'/(fid+'.png')), dtype=np.float64)/1000.
        rng = np.random.default_rng([a.seed, seq_key, i])
        zm, causes = model_frame(z, zr, K, T_right_left, params, rng)
        mm = np.zeros(z.shape, dtype=np.uint16); ok = zm > 0
        mm[ok] = np.clip(np.rint(zm[ok]*1000), 1, 65535).astype(np.uint16)
        Image.fromarray(mm).save(out/'depth'/(fid+'.png'), compress_level=1)
        box = np.asarray(Image.open(base/'validation/masks'/(fid+'.png'))) > 0
        both = box & ok & (z > 0) & ~causes['fattened']
        res = (mm[both].astype(np.float64)-np.rint(z[both]*1000)) if both.any() else np.zeros(0)
        sigma_pred = (z[both]**2/(K[0, 0]*causes['baseline_m'])*params['sigma_disparity_px']*1000) if both.any() else np.zeros(0)
        valid = z > 0
        stats.append({'frame_id': fid, 'ideal_valid_pixels': int(valid.sum()),
                      **{f'{k}_fraction': float(causes[k].sum()/max(valid.sum(), 1)) for k in ('outside_right_view', 'occluded_in_right_view', 'out_of_range', 'fattened')},
                      'model_valid_fraction': float(ok.sum()/max(valid.sum(), 1)),
                      'box_pixels': int(box.sum()), 'box_valid_fraction': float((box & ok).sum()/max(box.sum(), 1)),
                      'box_residual_median_mm': float(np.median(res)) if res.size else None,
                      'box_residual_std_mm': float(res.std()) if res.size > 1 else None,
                      'box_predicted_sigma_median_mm': float(np.median(sigma_pred)) if res.size else None,
                      'box_samples': int(res.size)})
        if i % 60 == 0:
            print('frame', fid, json.dumps({k: round(v, 4) if isinstance(v, float) else v for k, v in stats[-1].items()}), flush=True)
    record = {'model': 'parametric ZED stereo depth (see scripts/sg2/zed_depth_model.py docstring)', 'parameters': params,
              'seed': a.seed, 'baseline_m': float(np.linalg.norm(T_right_left[:3, 3])), 'K': K.tolist(),
              'base_sample': str(base.resolve()), 'base_sequence_id': m['sequence_id'], 'base_manifest_sha256': sha(base/'manifest.json'),
              'generator_sha256': sha(__file__), 'frames': stats}
    (out/'validation/zed_depth_model.json').write_text(json.dumps(record, indent=1))
    m['sequence_id'] = m['sequence_id']+a.suffix
    m['camera']['depth'] = ('simulated ZED Mini stereo depth (parametric model: right-view occlusion holes, edge fattening, disparity noise '
                            f"sigma {params['sigma_disparity_px']} px correlated over {params['correlation_px']} px, range "
                            f"{params['min_depth_m']}-{params['max_depth_m']} m); optical-axis z in uint16 millimetres, 0 = invalid. "
                            'Ideal render in validation/depth_ideal/')
    m['derived_variant'] = {'type': 'zed_stereo_depth_model', 'base_sequence_id': record['base_sequence_id'],
                            'base_manifest_sha256': record['base_manifest_sha256'], 'changed': ['depth/'],
                            'ideal_depth': 'validation/depth_ideal/', 'model_record': 'validation/zed_depth_model.json'}
    (out/'manifest.json').write_text(json.dumps(m, indent=1))
    files = sorted(x for x in out.rglob('*') if x.is_file() and x.name != 'file_hashes.json')
    (out/'file_hashes.json').write_text(json.dumps({str(x.relative_to(out)): sha(x) for x in files}, indent=0))
    agg = {k: float(np.nanmean([s[k] for s in stats if s[k] is not None])) for k in
           ('outside_right_view_fraction', 'occluded_in_right_view_fraction', 'fattened_fraction', 'model_valid_fraction', 'box_valid_fraction',
            'box_residual_median_mm', 'box_residual_std_mm', 'box_predicted_sigma_median_mm')}
    print(json.dumps({'output': str(out), 'frames': len(stats), 'mean_over_frames': agg}, indent=1))


if __name__ == '__main__':
    main()
