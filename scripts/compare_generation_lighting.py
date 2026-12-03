"""Create an unaltered, frame-aligned lighting comparison figure and review video."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--parent',type=Path,required=True)
    p.add_argument('--replay',type=Path,action='append',required=True)
    p.add_argument('--frame',type=int,default=120)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    import numpy as np
    from PIL import Image
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import imageio_ffmpeg
    episode=json.loads((a.parent/'episode.json').read_text())
    status=json.loads((a.parent/'status.json').read_text())
    if status.get('accepted') is not True:raise ValueError('Parent has not passed')
    source_hash=hashlib.sha256((a.parent/'raw/diagnostics.json').read_bytes()).hexdigest()
    paths=[a.parent/'sample/rgb'];labels=['Baseline'];reports=[]
    expected=sorted(f.name for f in paths[0].glob('*.png'))
    if not expected or not 0<=a.frame<len(expected):raise ValueError('Invalid selected frame')
    for root in a.replay:
        report=json.loads((root/'replay_report.json').read_text())
        if (report['parent_group_id']!=episode['parent_group_id'] or report['source_diagnostics_sha256']!=source_hash
                or not report['geometry_consistency_passed']):raise ValueError('Unmatched or failed replay')
        if sorted(f.name for f in (root/'rgb').glob('*.png'))!=expected:raise ValueError('Replay frame inventory differs')
        paths.append(root/'rgb');labels.append(report['variant']['lighting']['name'].replace('_',' ').title());reports.append(report)
    a.output.mkdir(parents=True,exist_ok=False)
    fig,axes=plt.subplots(1,len(paths),figsize=(6.4*len(paths),5.2),squeeze=False)
    sources=[]
    for ax,root,label in zip(axes[0],paths,labels):
        path=root/expected[a.frame]
        ax.imshow(np.asarray(Image.open(path)),interpolation='none');ax.set_title(label,fontsize=17);ax.axis('off')
        sources.append({'label':label,'path':str(path.resolve()),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    fig.suptitle(f'Same recorded state — frame {a.frame} — original rendered colors',fontsize=17)
    fig.tight_layout(rect=(0,0,1,.88));fig.savefig(a.output/'lighting_comparison.png',dpi=100);plt.close(fig)
    size=Image.open(paths[0]/expected[0]).size
    writer=imageio_ffmpeg.write_frames(str(a.output/'lighting_comparison.mp4'),(size[0]*len(paths),size[1]),
        fps=30,codec='libx264',pix_fmt_in='rgb24',pix_fmt_out='yuv420p',quality=8,macro_block_size=1)
    writer.send(None)
    try:
        for name in expected:
            frame=np.concatenate([np.asarray(Image.open(root/name))[:,:,:3] for root in paths],axis=1)
            writer.send(np.ascontiguousarray(frame))
    finally:writer.close()
    (a.output/'comparison.json').write_text(json.dumps({'parent_group_id':episode['parent_group_id'],'frame_count':len(expected),
        'column_order':labels,'selected_frame':a.frame,'sources':sources,'brightness_or_color_adjustment':False,
        'note':'Figure and video compare existing simulator renders; no new physics episodes or appearance acceptance'},indent=2)+'\n')


if __name__=='__main__':main()
