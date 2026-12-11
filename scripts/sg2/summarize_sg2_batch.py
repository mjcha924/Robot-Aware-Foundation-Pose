"""Summarize an SG2 batch (run_sg2_batch.py output): a markdown results table and an overview sheet.

The sheet shows, per clip, one RGB frame from the clip's most telling segment, the ideal depth and the ZED-model
depth of the same frame.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

SHOW = {'pass': ('arm_only', .5), 'grasp': ('transport', .5), 'grasp_head': ('transport', .5)}


def fmt(v, n=2):
    return '—' if v is None else f'{v:.{n}f}'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('batch', type=Path, help='run_sg2_batch.py output directory (batch_report.json)')
    p.add_argument('--sheet', type=Path, required=True)
    p.add_argument('--table', type=Path, required=True)
    a = p.parse_args()
    rep = json.loads((a.batch/'batch_report.json').read_text())
    rows = []
    head = ('| clip | pose (x, y, yaw) | result | box in hand (mm, °) | lift (mm) | place (mm, °) | head turn (°) | '
            'clip IoU min | FK replay IoU min | ZED σ ratio | box valid (ZED) |\n|---|---|---|---|---|---|---|---|---|---|---|')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    clips = sorted(rep['results'])
    fig, axes = plt.subplots(len(clips), 3, figsize=(10.5, 2.05*len(clips)))
    for k, cid in enumerate(clips):
        r = rep['results'][cid]; d = a.batch/cid; smp = d/'sample'; var = d/'sample_zeddepth'
        det = r.get('details', {}); g = det.get('grasp', {}); z = det.get('zed_depth', {})
        clip = json.loads((smp/'validation/clip_check.json').read_text()) if (smp/'validation/clip_check.json').exists() else {}
        rp = json.loads((smp/'validation/fk_replay/report.json').read_text()) if (smp/'validation/fk_replay/report.json').exists() else {}
        failed = [n for n, ok in r.get('checks', {}).items() if not ok] or ([r['failed_step']] if r.get('failed_step') else [])
        pose = r['pose']
        rows.append(f"| {cid} | {pose['box_xy'][0]:.2f}, {pose['box_xy'][1]:.2f}, {pose['box_yaw_deg']:.0f}° | "
                    f"{'pass' if r.get('passed') else 'FAIL: '+', '.join(failed)} | "
                    f"{fmt(g.get('slip_mm'))}, {fmt(g.get('slip_deg'))} | {fmt(g.get('lift_m') and g['lift_m']*1000, 1)} | "
                    f"{fmt(g.get('place_error_mm'))}, {fmt(g.get('tilt_deg'))} | {fmt(det.get('camera_rotation_during_carry_deg'), 1)} | "
                    f"{fmt(clip.get('details', {}).get('reprojection', {}).get('min_iou'), 3)} | {fmt(rp.get('min_mask_iou'), 4)} | "
                    f"{fmt(z.get('ratio'))} | {fmt(z.get('mean_box_valid_fraction'), 3)} |")
        ax = axes[k]
        if not (smp/'manifest.json').exists():
            for x in ax:
                x.axis('off')
            ax[0].set_title(f'{cid}: no sample', fontsize=8); continue
        seg = json.loads((smp/'validation/segments.json').read_text())
        phase, u = SHOW[r['scenario']]
        s = next(x for x in seg if x['phase'] == phase)
        i = int(int(s['start_frame_id'])+u*(int(s['stop_frame_id_exclusive'])-int(s['start_frame_id'])-1)); fid = f'{i:06d}'
        ax[0].imshow(Image.open(smp/'rgb'/(fid+'.png'))); ax[0].set_title(f'{cid}  {fid} {phase}', fontsize=8, loc='left')
        for j, (src, name) in enumerate([(smp/'depth', 'ideal depth'), (var/'depth', 'ZED model depth')], 1):
            if (src/(fid+'.png')).exists():
                zz = np.asarray(Image.open(src/(fid+'.png')), dtype=float)/1000
                ax[j].imshow(np.where(zz > 0, zz, np.nan), cmap='turbo', vmin=.3, vmax=1.3); ax[j].set_facecolor('black')
            ax[j].set_title(name, fontsize=8, loc='left')
        for x in ax:
            x.set_xticks([]); x.set_yticks([])
    fig.tight_layout(); a.sheet.parent.mkdir(parents=True, exist_ok=True); fig.savefig(a.sheet, dpi=70); plt.close(fig)
    a.table.write_text(head+'\n'+'\n'.join(rows)+'\n')
    print(head); print('\n'.join(rows))


if __name__ == '__main__':
    main()
