"""AI Worker (SG2) demo videos: FoundationPose (left) vs ours (middle) on the ZED-depth clip, plus the depth the tracker saw (right).

Panels show the RGB frame, the predicted object silhouette (filled, method color) and the ground-truth outline (white).
The status bar shows the clip phase, the gripper state and the filter's P(held) for ours. Poses are the recorded eval
outputs (rafp-frame-gate/outputs/omy_final_001/sg2/eval); nothing is re-run here.

usage: make_sg2_videos.py [--variant=zed|ideal] [--left=<policy>/<model>] [--right=<policy>/<model>] [clip ...]
       clip = p1_grasp, p2_pass, ... (default: all 12)
"""
import json
import sys
from pathlib import Path
import numpy as np
import cv2
import imageio.v2 as imageio
import imageio_ffmpeg
from make_videos import load_obj, silhouette

SG2 = Path('/home/a09/mj-projects/rafp-frame-gate/outputs/omy_final_001/sg2')
DATA = Path('/home/a09/mj-projects/omy-tracking-dataset/outputs/sg2_asset_001/batch_realism_001')
OUT = Path(__file__).resolve().parent/'media_sg2'
BLUE, GREEN = (224, 125, 37), (148, 184, 0)   # BGR of #257de0, #00b894


def records(path):
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def depth_panel(depth_mm, size):
    d = depth_mm.astype(np.float32)
    valid = d > 0
    lo, hi = (np.percentile(d[valid], [2, 98]) if valid.any() else (0, 1))
    n = np.clip((d-lo)/max(hi-lo, 1), 0, 1)
    img = cv2.applyColorMap((255*(1-n)).astype(np.uint8), cv2.COLORMAP_TURBO)
    img[~valid] = (40, 40, 40)
    return cv2.resize(img, size, interpolation=cv2.INTER_NEAREST)


def main(clips, variant, left, right):
    OUT.mkdir(exist_ok=True)
    panels = [('FoundationPose', left, BLUE), ('Ours (robot-aware refiner + filter)', right, GREEN)]
    for clip in clips:
        sub = 'sample_zeddepth' if variant == 'zed' else 'sample'
        root = DATA/clip/sub; name = f'{clip}_{variant}'
        m = json.loads((root/'manifest.json').read_text())
        K = np.loadtxt(root/'cam_K.txt'); W, H = m['image']['width'], m['image']['height']
        V, F = load_obj(root/m['mesh']['path'])
        T_om = np.asarray(m['mesh'].get('T_object_mesh', np.eye(4)))
        labels = records(root/m['frames_file'])
        seg = json.loads((DATA/clip/'sample/validation/segments.json').read_text())
        phase = {}
        for s in seg:
            for k in range(int(s['start_frame_id']), int(s['stop_frame_id_exclusive'])):
                phase[k] = s['phase']
        preds, errs = [], []
        for _, path, _ in panels:
            d = SG2/'eval'/path/name
            preds.append({r['frame_id']: np.asarray(r['T_camera_mesh']) for r in records(d/'poses.jsonl')})
            errs.append({r['frame_id']: r['symmetry_surface_error_m']*1000 for r in records(d/'frame_metrics.jsonl')})
        pol = records(SG2/'eval'/right/name/'policy.jsonl')
        pol = {r['frame_index']: r for r in pol}
        mean = [np.mean(list(e.values())) for e in errs]
        GAP, TOP, BOT = 8, 34, 30
        size = (3*W+2*GAP, H+TOP+BOT)
        mp4 = OUT/f'sg2_{name}.mp4'
        writer = imageio_ffmpeg.write_frames(str(mp4), size, fps=30, codec='libx264', pix_fmt_in='rgb24', pix_fmt_out='yuv420p',
                                             quality=8, macro_block_size=1); writer.send(None)
        gif = []
        for i, l in enumerate(labels):
            fid = l['frame_id']
            if not all(fid in p for p in preds):
                continue
            rgb = cv2.imread(str(root/'rgb'/(fid+'.png')))
            depth = cv2.imread(str(root/'depth'/(fid+'.png')), cv2.IMREAD_UNCHANGED)
            T_gt = np.linalg.inv(np.asarray(l['T_world_camera']))@np.asarray(l['T_world_object_gt'])@T_om
            gt_c, _ = cv2.findContours(silhouette(T_gt, V, F, K, (W, H)), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            canvas = np.full((size[1], size[0], 3), 255, np.uint8)
            for k, ((label, _, color), pred, err) in enumerate(zip(panels, preds, errs)):
                pm = silhouette(pred[fid], V, F, K, (W, H)).astype(bool)
                panel = rgb.copy()
                panel[pm] = (.45*panel[pm]+.55*np.array(color)).astype(np.uint8)
                pc, _ = cv2.findContours(pm.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                cv2.drawContours(panel, pc, -1, color, 2, cv2.LINE_AA)
                cv2.drawContours(panel, gt_c, -1, (255, 255, 255), 1, cv2.LINE_AA)
                x = k*(W+GAP); canvas[TOP:TOP+H, x:x+W] = panel
                cv2.rectangle(canvas, (x+8, 11), (x+22, 25), color, -1)
                cv2.putText(canvas, f'{label}  {err[fid]:4.1f} mm', (x+28, 24), cv2.FONT_HERSHEY_SIMPLEX, .5, (25, 25, 25), 1, cv2.LINE_AA)
            x = 2*(W+GAP); canvas[TOP:TOP+H, x:x+W] = depth_panel(depth, (W, H))
            cv2.putText(canvas, 'depth input (' + ('ZED stereo model' if variant == 'zed' else 'ideal render') + ')', (x+8, 24),
                        cv2.FONT_HERSHEY_SIMPLEX, .5, (25, 25, 25), 1, cv2.LINE_AA)
            p = pol.get(i, {})
            held = p.get('mu_held'); closed = p.get('closed')
            status = (f't={i/30:4.1f}s   phase: {phase.get(i, "-"):9s}   gripper: {"closed" if closed else "open":6s}   '
                      f'P(held) = {held:.2f}' if held is not None else f't={i/30:4.1f}s   phase: {phase.get(i, "-")}')
            cv2.putText(canvas, status, (10, TOP+H+21), cv2.FONT_HERSHEY_SIMPLEX, .52, (25, 25, 25), 1, cv2.LINE_AA)
            cv2.putText(canvas, f'clip mean: FP {mean[0]:.1f} mm / ours {mean[1]:.1f} mm   white = ground truth', (size[0]-470, TOP+H+21),
                        cv2.FONT_HERSHEY_SIMPLEX, .45, (90, 90, 90), 1, cv2.LINE_AA)
            frame = canvas[:, :, ::-1]
            writer.send(np.ascontiguousarray(frame))
            if i % 2 == 0:
                gif.append(cv2.resize(frame, (frame.shape[1]//2, frame.shape[0]//2), interpolation=cv2.INTER_AREA))
        writer.close()
        imageio.mimsave(OUT/f'sg2_{name}.gif', gif, duration=1/15, loop=0)
        print(name, f'FP {mean[0]:.2f} mm, ours {mean[1]:.2f} mm ->', mp4.name)


if __name__ == '__main__':
    opts = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
    clips = [a for a in sys.argv[1:] if not a.startswith('--')]
    chosen = json.loads((SG2/'chosen_checkpoint.json').read_text())['chosen'] if (SG2/'chosen_checkpoint.json').exists() else 'E-s42'
    main(clips or sorted(p.name for p in DATA.iterdir() if p.is_dir()), opts.get('variant', 'zed'),
         opts.get('left', 'static/foundationpose'), opts.get('right', f'imm-bias-sf/{chosen}'))
