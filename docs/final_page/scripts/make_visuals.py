"""Extra presentation visuals from recorded outputs (nothing is re-tracked).

  pipeline  <clip> <policy_run>   2x2 video: RGB+GT | depth | robot FK points + object model points | occlusion check,
                                  with a strip of hidden fraction and P(held) from the filter log.
  still     <clip> <frame>        same 4 panels as one PNG (for slides).
  compare   <name> <clip> <label=run> ...   N-panel side-by-side (zoomed), any runs.
  montage                          grid of frames across robots, scenes, cameras, lighting.
Outputs go to final_page/media (compressed) via ffmpeg.
"""
import json, sys, subprocess
from pathlib import Path
import numpy as np, cv2, imageio_ffmpeg

sys.path.insert(0, '/home/a09/mj-projects/rafp-frame-gate/src')
HERE = Path(__file__).resolve().parent
OUT = HERE/'final_page/media'; OUT.mkdir(parents=True, exist_ok=True)
RAW = HERE/'final_page/raw'; RAW.mkdir(parents=True, exist_ok=True)
DS = Path('/home/a09/mj-projects/omy-tracking-dataset/outputs')
DATA = DS/'request_20261208_delivery_test2'
EVAL = Path('/home/a09/mj-projects/rafp-frame-gate/outputs/omy_final_001/eval/test2/oracle')
FF = imageio_ffmpeg.get_ffmpeg_exe()
WHITE, BLUE, GREEN, RED, ORANGE = (255, 255, 255), (224, 125, 37), (148, 184, 0), (60, 60, 220), (0, 150, 255)


def load_obj(path):
    v, f = [], []
    for line in path.read_text().splitlines():
        p = line.split()
        if p and p[0] == 'v': v.append([float(x) for x in p[1:4]])
        elif p and p[0] == 'f': f.append([int(x.split('/')[0])-1 for x in p[1:4]])
    return np.array(v), np.array(f)


def silhouette(T, V, F, K, W, H):
    P = V@T[:3, :3].T+T[:3, 3]
    m = np.zeros((H, W), np.uint8)
    if (P[:, 2] <= .01).any(): return m
    uv = (P@K.T)[:, :2]/P[:, 2:3]
    cv2.fillPoly(m, np.round(uv[F]*8).astype(np.int32), 1, shift=3)
    return m


def project(P, K):
    z = P[:, 2]; ok = z > .01
    uv = np.zeros((len(P), 2)); uv[ok] = (P[ok]@K.T)[:, :2]/z[ok, None]
    return uv, ok


def header(canvas, x, text, color=None):
    if color is not None: cv2.rectangle(canvas, (x+8, 9), (x+22, 23), color, -1)
    cv2.putText(canvas, text, (x+(30 if color is not None else 10), 22), cv2.FONT_HERSHEY_SIMPLEX, .52, (25, 25, 25), 1, cv2.LINE_AA)


def encode(raw, name, width=1280):
    subprocess.run([FF, '-y', '-loglevel', 'error', '-i', str(raw), '-vf', f"scale='min({width},iw)':-2", '-c:v', 'libx264', '-crf', '28',
                    '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', str(OUT/f'{name}.mp4')], check=True)


def poster(name, t):
    subprocess.run([FF, '-y', '-loglevel', 'error', '-ss', str(t), '-i', str(OUT/f'{name}.mp4'), '-frames:v', '1', '-q:v', '3', str(OUT/f'{name}.jpg')], check=True)


def writer(path, W, H):
    w = imageio_ffmpeg.write_frames(str(path), (W, H), fps=30, codec='libx264', pix_fmt_in='rgb24', pix_fmt_out='yuv420p', quality=8, macro_block_size=1)
    w.send(None); return w


def poses(run, clip):
    return {r['frame_id']: np.asarray(r['T_camera_mesh']) for r in map(json.loads, (EVAL/run/clip/'poses.jsonl').read_text().splitlines())}


def errors(run, clip):
    return {r['frame_id']: r['symmetry_surface_error_m']*1000 for r in map(json.loads, (EVAL/run/clip/'frame_metrics.jsonl').read_text().splitlines())}


def depth_vis(d, lo=None, hi=None):
    v = d[d > 0]; lo = lo or np.percentile(v, 2); hi = hi or np.percentile(v, 98)
    x = np.clip((d-lo)/(hi-lo+1e-9), 0, 1)
    c = cv2.applyColorMap((255*(1-x)).astype(np.uint8), cv2.COLORMAP_TURBO); c[d <= 0] = 0
    return c


class Clip:
    def __init__(self, clip, data=DATA):
        from robot_conditioned_pose.omy_sequence import OmySequence
        self.root = data/clip; self.seq = OmySequence(self.root)
        m = self.seq.manifest; self.W, self.H = m['image']['width'], m['image']['height']
        self.K = np.loadtxt(self.root/'cam_K.txt')
        self.V, self.F = load_obj(self.root/m['mesh']['path'])
        self.T_om = np.asarray(m['mesh'].get('T_object_mesh', np.eye(4)))
        self.labels = [json.loads(l) for l in (self.root/m['frames_file']).read_text().splitlines()]
        self.cad = np.asarray(self.seq.cad, dtype=np.float64); self.cadn = np.asarray(self.seq.cad_normals, dtype=np.float64)
        self.diam = float(np.linalg.norm(self.V.max(0)-self.V.min(0)))

    def gt(self, i):
        l = self.labels[i]
        return np.linalg.inv(np.asarray(l['T_world_camera']))@np.asarray(l['T_world_object_gt'])@self.T_om

    def rgb(self, i): return cv2.imread(str(self.root/'rgb'/(self.labels[i]['frame_id']+'.png')))

    def depth(self, i):
        return cv2.imread(str(self.root/'depth'/(self.labels[i]['frame_id']+'.png')), cv2.IMREAD_UNCHANGED).astype(np.float32)*.001

    def robot_points(self, i):
        pos, nrm, _, _ = self.seq._surface_pair(i)
        return np.asarray(pos, dtype=np.float64)


def four_panels(c, i, T_pred, pol=None, crop=None):
    """RGB+GT | depth | robot+object points | occlusion check. crop=(x0,y0,cw,ch) zoom window."""
    W, H, K = c.W, c.H, c.K
    rgb, d = c.rgb(i), c.depth(i)
    T_gt = c.gt(i)
    # 1 RGB + gt outline
    p1 = rgb.copy(); g = silhouette(T_gt, c.V, c.F, K, W, H)
    cs, _ = cv2.findContours(g, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(p1, cs, -1, WHITE, 2, cv2.LINE_AA)
    # 2 depth
    p2 = depth_vis(d)
    # 3 robot FK points (orange) + object model points at current estimate (green)
    p3 = (rgb*.35).astype(np.uint8)
    R = c.robot_points(i); uv, ok = project(R, K)
    for (u, v) in uv[ok].astype(int): cv2.circle(p3, (u, v), 2, ORANGE, -1, cv2.LINE_AA)
    O = c.cad@T_pred[:3, :3].T+T_pred[:3, 3]; uv, ok = project(O, K)
    for (u, v) in uv[ok].astype(int): cv2.circle(p3, (u, v), 2, GREEN, -1, cv2.LINE_AA)
    # 4 occlusion check: camera-facing model points, red where the depth image shows something in front
    p4 = (rgb*.5).astype(np.uint8)
    n = c.cadn@T_pred[:3, :3].T; facing = (n*O).sum(1) < 0
    uv, ok = project(O, K); sel = ok & facing & (uv[:, 0] >= 0) & (uv[:, 0] < W) & (uv[:, 1] >= 0) & (uv[:, 1] < H)
    hidden = 0
    for (u, v), z in zip(uv[sel].astype(int), O[sel, 2]):
        dz = d[v, u]; h = dz > 0 and dz < z-.01
        hidden += h; cv2.circle(p4, (u, v), 3, RED if h else GREEN, -1, cv2.LINE_AA)
    frac = hidden/max(1, sel.sum())
    panels = [p1, p2, p3, p4]
    if crop is not None:
        x0, y0, cw, ch = crop
        panels = [cv2.resize(p[y0:y0+ch, x0:x0+cw], (W, H), interpolation=cv2.INTER_CUBIC) for p in panels]
    return panels, frac


def smooth_centers(c, zoom):
    cen = []
    for i in range(len(c.labels)):
        T = c.gt(i); p = c.K@T[:3, 3]; cen.append(p[:2]/p[2])
    cen = np.array(cen); pad = np.pad(cen, ((15, 15), (0, 0)), mode='edge'); k = np.ones(31)/31
    cen = np.stack([np.convolve(pad[:, j], k, 'valid') for j in range(2)], 1)
    cw, ch = int(c.W/zoom), int(c.H/zoom)
    return [(int(np.clip(x-cw/2, 0, c.W-cw)), int(np.clip(y-ch/2, 0, c.H-ch)), cw, ch) for x, y in cen]


TITLES = ['Camera image (white = true object outline)', 'Depth image (near = red, far = blue)',
          'Inputs: robot surface points from joint angles (orange), object model points (green)',
          'Occlusion check: model points hidden behind something in depth (red)']
SHORT = ['Camera (white = truth)', 'Depth (near red, far blue)', 'Robot points (orange) + object (green)', 'Occlusion check (red = hidden)']


def pipeline(clip, run, name, zoom=1.6, t_poster=None):
    c = Clip(clip); P = poses(run, clip)
    pol = [json.loads(l) for l in (EVAL/run/clip/'policy.jsonl').read_text().splitlines()]
    hf = {r['frame_index']: r['hidden_fraction'] for r in pol}; mh = {r['frame_index']: r['mu_held'] for r in pol}
    hd = {r['frame_index']: r['hidden'] for r in pol}
    crops = smooth_centers(c, zoom) if zoom > 1 else [None]*len(c.labels)
    pw, ph = c.W//2*2//2, c.H//2*2//2  # half-size panels in a 2x2 grid of full width
    pw, ph = c.W//2, c.H//2
    SW, SH = 2*pw+6, 2*ph+6+2*28+90
    raw = RAW/f'{name}.mp4'; w = writer(raw, SW, SH)
    n = len(c.labels); hist_h, hist_m = [], []
    for i in range(n):
        fid = c.labels[i]['frame_id']
        if fid not in P: continue
        panels, _ = four_panels(c, i, P[fid], crop=crops[i])
        canvas = np.full((SH, SW, 3), 255, np.uint8)
        for k, p in enumerate(panels):
            x = (k % 2)*(pw+6); y = (k//2)*(ph+28+6)
            canvas[y+28:y+28+ph, x:x+pw] = cv2.resize(p, (pw, ph), interpolation=cv2.INTER_AREA)
            header(canvas[y:y+28], x, SHORT[k])
        # strip: hidden fraction (red) and P(held) (green) over time
        y0 = SH-90; hist_h.append(hf.get(i, 0)); hist_m.append(mh.get(i, 0))
        cv2.putText(canvas, 'filter log', (10, y0+16), cv2.FONT_HERSHEY_SIMPLEX, .45, (90, 90, 90), 1, cv2.LINE_AA)
        x0, x1 = 120, SW-260; yb, yt = SH-12, y0+8
        cv2.rectangle(canvas, (x0, yt), (x1, yb), (225, 225, 225), 1)
        for j in range(len(c.labels)):
            if hd.get(j) and j <= i:
                xx = int(x0+(x1-x0)*j/(n-1)); cv2.line(canvas, (xx, yt), (xx, yb), (215, 215, 240), 1)
        for arr, col in ((hist_h, RED), (hist_m, GREEN)):
            pts = np.array([[x0+(x1-x0)*j/(n-1), yb-(yb-yt)*v] for j, v in enumerate(arr)], np.int32)
            if len(pts) > 1: cv2.polylines(canvas, [pts], False, col, 2, cv2.LINE_AA)
        cv2.putText(canvas, f'hidden fraction {hf.get(i, 0):.2f}', (x1+12, yt+20), cv2.FONT_HERSHEY_SIMPLEX, .5, RED, 1, cv2.LINE_AA)
        cv2.putText(canvas, f'P(held by hand) {mh.get(i, 0):.2f}', (x1+12, yt+44), cv2.FONT_HERSHEY_SIMPLEX, .5, GREEN, 1, cv2.LINE_AA)
        cv2.putText(canvas, 'shaded = treated as hidden', (x1+12, yt+68), cv2.FONT_HERSHEY_SIMPLEX, .42, (120, 120, 160), 1, cv2.LINE_AA)
        w.send(np.ascontiguousarray(canvas[:, :, ::-1]))
    w.close(); encode(raw, name); poster(name, t_poster if t_poster is not None else n/60)
    print(name, 'ok')


def still(clip, frame, run, name, zoom=1.6):
    c = Clip(clip); P = poses(run, clip); fid = c.labels[frame]['frame_id']
    crop = smooth_centers(c, zoom)[frame] if zoom > 1 else None
    panels, frac = four_panels(c, frame, P[fid], crop=crop)
    pw, ph = c.W, c.H
    canvas = np.full((2*(ph+32)+8, 2*pw+8, 3), 255, np.uint8)
    for k, p in enumerate(panels):
        x = (k % 2)*(pw+8); y = (k//2)*(ph+32+8)
        canvas[y+32:y+32+ph, x:x+pw] = p; header(canvas[y:y+32], x, SHORT[k])
    cv2.imwrite(str(OUT/f'{name}.jpg'), canvas, [cv2.IMWRITE_JPEG_QUALITY, 88]); print(name, 'hidden', round(frac, 2))


def compare(name, clip, panels, zoom=2, t_poster=None, data=DATA):
    """panels: list of (label, run, color)."""
    c = Clip(clip, data); preds = [poses(r, clip) for _, r, _ in panels]; errs = [errors(r, clip) for _, r, _ in panels]
    crops = smooth_centers(c, zoom); N = len(panels)
    pw = c.W if N <= 2 else int(c.W*2/N)//2*2; ph = int(c.H*pw/c.W)//2*2
    SW, SH = N*pw+(N-1)*6, ph+30
    raw = RAW/f'{name}.mp4'; w = writer(raw, SW, SH)
    for i, l in enumerate(c.labels):
        fid = l['frame_id']
        if any(fid not in p for p in preds): continue
        rgb = c.rgb(i); g = silhouette(c.gt(i), c.V, c.F, c.K, c.W, c.H)
        gc, _ = cv2.findContours(g, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        canvas = np.full((SH, SW, 3), 255, np.uint8)
        for k, ((lab, _, col), P, E) in enumerate(zip(panels, preds, errs)):
            m = silhouette(P[fid], c.V, c.F, c.K, c.W, c.H).astype(bool); p = rgb.copy()
            p[m] = (.45*p[m]+.55*np.array(col)).astype(np.uint8)
            pc, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(p, pc, -1, col, 2, cv2.LINE_AA); cv2.drawContours(p, gc, -1, WHITE, 1, cv2.LINE_AA)
            x0, y0, cw, ch = crops[i]; p = cv2.resize(p[y0:y0+ch, x0:x0+cw], (pw, ph), interpolation=cv2.INTER_CUBIC)
            x = k*(pw+6); canvas[30:, x:x+pw] = p
            e = E.get(fid, float('nan')); header(canvas, x, f'{lab}   {e:5.1f} mm', col)
        cv2.putText(canvas, f't={i/30:4.1f}s  white = truth', (SW-200, SH-10), cv2.FONT_HERSHEY_SIMPLEX, .42, WHITE, 1, cv2.LINE_AA)
        w.send(np.ascontiguousarray(canvas[:, :, ::-1]))
    w.close(); encode(raw, name, width=1600)
    if t_poster is None:
        ids = [l['frame_id'] for l in c.labels]
        gap = [max(E.get(f, 0) for E in errs)-min(E.get(f, 0) for E in errs) for f in ids]
        t_poster = int(np.argmax(gap))/30
    poster(name, t_poster)
    print(name, 'ok')


def montage(entries, name, cols=4, tw=400):
    """entries: list of (dataset_dir, clip, frame_fraction, caption)."""
    tiles = []
    for data, clip, f, cap in entries:
        root = data/clip; frames = sorted((root/'rgb').iterdir()); img = cv2.imread(str(frames[int(f*(len(frames)-1))]))
        th = int(img.shape[0]*tw/img.shape[1]); t = cv2.resize(img, (tw, th), interpolation=cv2.INTER_AREA)
        t = cv2.copyMakeBorder(t, 0, 26, 0, 0, cv2.BORDER_CONSTANT, value=WHITE)
        cv2.putText(t, cap, (6, th+18), cv2.FONT_HERSHEY_SIMPLEX, .45, (30, 30, 30), 1, cv2.LINE_AA)
        tiles.append(t)
    h = max(t.shape[0] for t in tiles); tiles = [cv2.copyMakeBorder(t, 0, h-t.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=WHITE) for t in tiles]
    while len(tiles) % cols: tiles.append(np.full_like(tiles[0], 255))
    rows = [np.hstack(sum([[t, np.full((h, 6, 3), 255, np.uint8)] for t in tiles[r:r+cols]], [])[:-1]) for r in range(0, len(tiles), cols)]
    grid = np.vstack(sum([[r, np.full((6, rows[0].shape[1], 3), 255, np.uint8)] for r in rows], [])[:-1])
    cv2.imwrite(str(OUT/f'{name}.jpg'), grid, [cv2.IMWRITE_JPEG_QUALITY, 85]); print(name, grid.shape)
