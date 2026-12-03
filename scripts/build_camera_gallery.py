"""Build a measured camera gallery from sparse screens and completed pilot runs."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'scripts'))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--preview',type=Path,required=True)
    p.add_argument('--run',type=Path,action='append',default=[])
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    preview=json.loads((a.preview/'report.json').read_text())
    if not preview['baseline_reproduction_passed']:raise ValueError('Baseline reproduction must pass')
    a.output.mkdir(parents=True,exist_ok=False)
    shutil.copytree(a.preview,a.output/'preview')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    from PIL import Image,ImageDraw
    parents=preview['parents'];columns=len(parents[0]['views'])
    canvas=Image.new('RGB',(640*columns,528*len(parents)),'white');draw=ImageDraw.Draw(canvas)
    selected=[]
    for row,parent in enumerate(parents):
        baseline=next(v for v in parent['views'] if v['name']=='baseline')
        state=min(baseline['frames'],key=lambda f:f['visible_fraction'])['source_frame']
        for col,view in enumerate(parent['views']):
            frame=next(f for f in view['frames'] if f['source_frame']==state)
            file=a.preview/parent['episode_id']/frame['image']
            with Image.open(file) as im:canvas.paste(im,(640*col,528*row+48))
            robot='Franka' if parent['episode_id'].startswith('franka') else 'OMY'
            label=f'{robot} | {view["name"]} | {frame["phase"]} | visible {frame["visible_fraction"]:.2f}'
            draw.text((640*col+8,528*row+14),label,fill='black',font_size=20)
            selected.append({'episode_id':parent['episode_id'],'view':view['name'],'source_frame':state,
                             'visible_fraction':frame['visible_fraction'],'image':str(file)})
    canvas.save(a.output/'matched_states.png')
    colors=dict(zip([v['name'] for v in parents[0]['views']],['#444444','#268bd2','#d95f02','#009e73']))
    fig,axes=plt.subplots(1,2,figsize=(12,5.8))
    by_robot={('franka_panda' if e['episode_id'].startswith('franka') else 'omy'):e for e in parents}
    for ax,(robot,parent) in zip(axes,by_robot.items()):
        for view in parent['views']:
            eye=np.array(view['eye']);look=np.array(view['look'])
            ax.plot([look[0],eye[0]],[look[1],eye[1]],color=colors[view['name']],alpha=.5)
            ax.scatter(*eye[:2],color=colors[view['name']],s=60,label=f'{view["name"]} (z={eye[2]:.2f} m)')
        ax.scatter(*look[:2],marker='x',color='black',s=60,label='fixed look point')
        ax.set(title=robot+' camera positions (top view)',xlabel='world X (m)',ylabel='world Y (m)')
        ax.set_aspect('equal',adjustable='datalim');ax.grid(alpha=.2);ax.legend(fontsize=9,loc='lower right')
    fig.suptitle('Fixed external views: unchanged look point, range and intrinsics',fontsize=13)
    fig.tight_layout(rect=(0,0,1,.94));fig.savefig(a.output/'camera_positions.png',dpi=150);plt.close(fig)
    result={'preview_rendered_frames':sum(len(v['frames']) for e in parents for v in e['views']),
            'baseline_reproduction_passed':True,'matched_state_selection':selected}
    if a.run:
        from audit_generation_diversity import audit
        for run in a.run:
            if not (run/'summary.json').exists():raise ValueError('Pilot run is not complete: '+str(run))
        coverage=audit(a.run);result['coverage']=coverage
        (a.output/'videos').mkdir();(a.output/'evidence').mkdir()
        for attempt in coverage['attempt_details']:
            source=Path(attempt['source']);name=source.name
            target=a.output/'evidence'/(source.parent.name+'__'+name);target.mkdir()
            for filename in ('status.json','episode.json','camera_view.json','raw/camera_view_audit.json','raw/task_behavior.json',
                             'sample/validation/acceptance.json','sample/validation/expansion_acceptance.json','delivery_audit.json'):
                src=source/filename
                if src.exists():shutil.copy2(src,target/filename.replace('/','_'))
            if attempt['selected_for_coverage']:
                shutil.copy2(source/'sample/review.mp4',a.output/'videos'/(name+'.mp4'))
    (a.output/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    hashes={str(p.relative_to(a.output)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(a.output.rglob('*')) if p.is_file()}
    (a.output/'SHA256SUMS').write_text(''.join(f'{h}  {name}\n' for name,h in hashes.items()))
    print(json.dumps({'files':len(hashes),'preview_rendered_frames':result['preview_rendered_frames'],
                      'accepted_captures':result.get('coverage',{}).get('accepted_unique_captures',0)},indent=2))


if __name__=='__main__':main()
