"""Side-by-side tracking videos (MP4 + GIF): FoundationPose (left) vs ours (right) on a test16 clip.

Each panel shows the RGB frame, the method's predicted object silhouette (filled, method color) and the
ground-truth silhouette outline (white). Poses are the recorded eval outputs (poses.jsonl, T_camera_mesh);
GT is frames.jsonl T_world_object_gt with the camera pose. Nothing is re-run.
usage: make_videos.py <clip> [<clip> ...]
"""
import json
import sys
from pathlib import Path
import numpy as np
import cv2
import imageio.v2 as imageio
import imageio_ffmpeg

EVAL = Path('/home/a09/mj-projects/rafp-frame-gate/outputs/omy_maxdata_001/eval/test16/oracle')
DATA = Path('/home/a09/mj-projects/omy-tracking-dataset/outputs/omy_expansion_delivery_20261130_001')
OUT = Path(__file__).resolve().parent/'media'
PANELS = [('FoundationPose', 'static/foundationpose', (224, 125, 37)),           # BGR of #257de0
          ('Ours (robot-aware C + filter)', 'imm-bias-sf/geometry-C-s44', (148, 184, 0))]  # BGR of #00b894


def load_obj(path):
    v, f = [], []
    for line in path.read_text().splitlines():
        p = line.split()
        if p and p[0] == 'v':
            v.append([float(x) for x in p[1:4]])
        elif p and p[0] == 'f':
            f.append([int(x.split('/')[0])-1 for x in p[1:4]])
    return np.array(v), np.array(f)


def silhouette(T_cam_mesh, V, F, K, size):
    P = V@T_cam_mesh[:3, :3].T+T_cam_mesh[:3, 3]
    if (P[:, 2] <= .01).any():
        return np.zeros(size[::-1], np.uint8)
    uv = (P@K.T)[:, :2]/P[:, 2:3]
    mask = np.zeros(size[::-1], np.uint8)
    cv2.fillPoly(mask, np.round(uv[F]*8).astype(np.int32), 1, lineType=cv2.LINE_8, shift=3)
    return mask


def main(clips, zoom=1):
    for clip in clips:
        root = DATA/clip; m = json.loads((root/'manifest.json').read_text())
        K = np.loadtxt(root/'cam_K.txt'); W, H = m['image']['width'], m['image']['height']
        V, F = load_obj(root/m['mesh']['path'])
        T_om = np.asarray(m['mesh'].get('T_object_mesh', np.eye(4)))
        labels = [json.loads(l) for l in (root/m['frames_file']).read_text().splitlines()]
        preds = []
        for _, path, _ in PANELS:
            preds.append({r['frame_id']: np.asarray(r['T_camera_mesh']) for r in map(json.loads, (EVAL/path/clip/'poses.jsonl').read_text().splitlines())})
        errors = [{r['frame_id']: r['symmetry_surface_error_m']*1000 for r in map(json.loads, (EVAL/path/clip/'frame_metrics.jsonl').read_text().splitlines())}
                  for _, path, _ in PANELS]
        tag = f'side_by_side_{clip}'+('_zoom' if zoom > 1 else '')
        PW, PH = W, H  # output panel size; zoom crops a window of W/zoom x H/zoom that follows the object
        if zoom > 1:
            centers = []
            for l in labels:
                T_gt = np.linalg.inv(np.asarray(l['T_world_camera']))@np.asarray(l['T_world_object_gt'])@T_om
                c = K@T_gt[:3, 3]; centers.append(c[:2]/c[2])
            centers = np.array(centers); kernel = np.ones(31)/31
            pad = np.pad(centers, ((15, 15), (0, 0)), mode='edge')
            centers = np.stack([np.convolve(pad[:, j], kernel, 'valid') for j in range(2)], 1)
            cw, ch = int(W/zoom), int(H/zoom)
        mp4 = OUT/f'{tag}.mp4'
        writer = imageio_ffmpeg.write_frames(str(mp4), (2*PW+8, PH+34), fps=30, codec='libx264', pix_fmt_in='rgb24',
                                             pix_fmt_out='yuv420p', quality=8, macro_block_size=1); writer.send(None)
        gif = []
        for i, l in enumerate(labels):
            fid = l['frame_id']
            if fid not in preds[0] or fid not in preds[1]:
                continue
            rgb = cv2.imread(str(root/'rgb'/(fid+'.png')))
            T_gt = np.linalg.inv(np.asarray(l['T_world_camera']))@np.asarray(l['T_world_object_gt'])@T_om
            gt = silhouette(T_gt, V, F, K, (W, H))
            gt_c, _ = cv2.findContours(gt, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            canvas = np.full((PH+34, 2*PW+8, 3), 255, np.uint8)
            for k, ((name, _, color), pred, err) in enumerate(zip(PANELS, preds, errors)):
                pm = silhouette(pred[fid], V, F, K, (W, H)).astype(bool)
                panel = rgb.copy()
                panel[pm] = (.45*panel[pm]+.55*np.array(color)).astype(np.uint8)
                pc, _ = cv2.findContours(pm.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                cv2.drawContours(panel, pc, -1, color, 2, cv2.LINE_AA)
                cv2.drawContours(panel, gt_c, -1, (255, 255, 255), 1, cv2.LINE_AA)
                if zoom > 1:
                    x0 = int(np.clip(centers[i][0]-cw/2, 0, W-cw)); y0 = int(np.clip(centers[i][1]-ch/2, 0, H-ch))
                    panel = cv2.resize(panel[y0:y0+ch, x0:x0+cw], (PW, PH), interpolation=cv2.INTER_CUBIC)
                x = k*(PW+8); canvas[34:, x:x+PW] = panel
                cv2.rectangle(canvas, (x+8, 11), (x+22, 25), color, -1)
                cv2.putText(canvas, f'{name}   error {err[fid]:5.1f} mm', (x+30, 24), cv2.FONT_HERSHEY_SIMPLEX, .55, (25, 25, 25), 1, cv2.LINE_AA)
            cv2.putText(canvas, f't={i/30:4.1f}s  white = ground truth', (2*PW+8-250, PH+26), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 255), 1, cv2.LINE_AA)
            frame = canvas[:, :, ::-1]
            writer.send(np.ascontiguousarray(frame))
            if i % 2 == 0:
                gif.append(cv2.resize(frame, (frame.shape[1]//2, frame.shape[0]//2), interpolation=cv2.INTER_AREA))
        writer.close()
        imageio.mimsave(OUT/f'{tag}.gif', gif, duration=1/15, loop=0)
        print(clip, len(gif)*2, 'frames ->', mp4.name)


if __name__ == '__main__':
    args = [x for x in sys.argv[1:] if not x.startswith('--zoom=')]
    zoom = float(next((x.split('=')[1] for x in sys.argv[1:] if x.startswith('--zoom=')), 1))
    main(args or ['box_full_occlusion_04', 'cylinder_partial_occlusion_04', 'cylinder_full_occlusion_04'], zoom)
