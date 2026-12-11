"""RGB-D preview of a packaged SG2 clip: RGB | colorized depth (turbo, near=warm), segment label per frame.

Writes <sample>/validation/preview/rgbd_preview.mp4 and a contact sheet (one frame per segment, plus the
frame where the box is least visible) to --sheet.
"""
import argparse
import json
from pathlib import Path
import numpy as np
import cv2
import imageio_ffmpeg
from PIL import Image


def depth_color(depth_mm, near=300, far=1500):
    d = depth_mm.astype(np.float32)
    scaled = np.clip((far-d)/(far-near), 0, 1)
    color = cv2.applyColorMap((scaled*255).astype(np.uint8), cv2.COLORMAP_TURBO)[:, :, ::-1]
    color[d == 0] = 0
    return color


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sample', type=Path)
    p.add_argument('--sheet', type=Path, required=True)
    a = p.parse_args()
    root = a.sample; m = json.loads((root/'manifest.json').read_text()); ext = m['robot_tracking']
    obs = [json.loads(x) for x in (root/ext['robot_observations_file']).read_text().splitlines()]
    segments = json.loads((root/ext['segments_file']).read_text())
    phase = {}
    for s in segments:
        for i in range(int(s['start_frame_id']), int(s['stop_frame_id_exclusive'])):
            phase[i] = s['phase']
    out = root/'validation/preview'; out.mkdir(parents=True, exist_ok=True)
    W, H = m['image']['width'], m['image']['height']
    writer = imageio_ffmpeg.write_frames(str(out/'rgbd_preview.mp4'), (2*W, H), fps=30, codec='libx264', pix_fmt_in='rgb24',
                                         pix_fmt_out='yuv420p', quality=8, macro_block_size=1); writer.send(None)
    frames = {}
    visible = [int((np.asarray(Image.open(root/'validation/masks'/(o['frame_id']+'.png'))) > 0).sum()) for o in obs]
    picks = {int(s['start_frame_id'])+(int(s['stop_frame_id_exclusive'])-int(s['start_frame_id']))//2: s['phase'] for s in segments}
    picks[int(np.argmin(visible))] = 'least box visible'
    for i, o in enumerate(obs):
        rgb = np.asarray(Image.open(root/'rgb'/(o['frame_id']+'.png')))[:, :, :3]
        depth = np.asarray(Image.open(root/'depth'/(o['frame_id']+'.png')))
        frame = np.concatenate([rgb, depth_color(depth)], axis=1).copy()
        cv2.putText(frame, f"{o['frame_id']}  t={o['timestamp_s']:5.2f}s  {phase.get(i, '')}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 0), 1, cv2.LINE_AA)
        cv2.putText(frame, 'depth 0.3 m (red) - 1.5 m (blue)', (W+8, 22), cv2.FONT_HERSHEY_SIMPLEX, .55, (255, 255, 255), 1, cv2.LINE_AA)
        writer.send(np.ascontiguousarray(frame))
        if i in picks:
            frames[i] = (picks[i], frame)
    writer.close()
    rows = [cv2.resize(f, (W, H//2)) for _, (_, f) in sorted(frames.items())]
    a.sheet.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.concatenate(rows, axis=0)).save(a.sheet, optimize=True)
    print(json.dumps({'video': str(out/'rgbd_preview.mp4'), 'sheet': str(a.sheet), 'frames': {k: v[0] for k, v in sorted(frames.items())}}))


if __name__ == '__main__':
    main()
