"""Build aggregate coverage figures and a context/condition media gallery."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import numpy as np
from PIL import Image
import imageio_ffmpeg
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from audit_generation_diversity import audit,read
from package_generation_release import sha

CONTEXTS=['workbench','desk','shelf_backdrop']
SCENARIOS=['partial_occlusion','grasp_transport','release_retreat']
COLORS={'compact':'#16876d','wide_arc':'#c87512','pause_reverse':'#7354a5','legacy':'#555555'}


def prepare(runs,output,baseline=None):
    report=audit(runs)
    output.mkdir(parents=True,exist_ok=False);media=output/'media';media.mkdir();evidence=output/'evidence';evidence.mkdir()
    (evidence/'coverage.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    accepted=list({(a['plan_sha256'],a['episode_id']):a for a in report['attempt_details'] if a['accepted']}.values())
    sources=[];boxes={};video_links=[]
    for a in accepted:
        root=Path(a['source']);identifier=a['episode_id'];f=a['factors']
        for src,dest in [('sample/review.mp4',media/(identifier+'.mp4')),
                         ('sample/validation/geometry_overlay.mp4',media/(identifier+'_overlay.mp4')),
                         ('status.json',evidence/(identifier+'_status.json')),
                         ('sample/validation/expansion_acceptance.json',evidence/(identifier+'_acceptance.json')),
                         ('raw/task_behavior.json',evidence/(identifier+'_behavior.json'))]:
            shutil.copy2(root/src,dest);sources.append(dict(source=str(root/src),destination=str(dest.relative_to(output)),sha256=sha(dest)))
        video_links.append(f"| {f['robot']} | {f['object']} | {f['context']} | {f['scenario']} | {f['motion']} | [RGB](media/{identifier}.mp4) / [overlay](media/{identifier}_overlay.mp4) |")
        if f['robot']=='omy' and f['object']=='box':boxes[(f['context'],f['scenario'])]=a

    fig,axes=plt.subplots(3,3,figsize=(15,11))
    for i,context in enumerate(CONTEXTS):
        for j,scenario in enumerate(SCENARIOS):
            ax=axes[i,j];a=boxes.get((context,scenario));ax.axis('off')
            if a:
                root=Path(a['source']);rows=[json.loads(s) for s in (root/'sample/frames.jsonl').read_text().splitlines()]
                carry=[k for k,r in enumerate(rows) if r['task_phase']=='carry']
                index=carry[len(carry)//2] if carry else len(rows)//3
                ax.imshow(Image.open(root/'sample/rgb'/f'{index:06d}.png'))
                ax.set_title(f'{context} | {scenario}\n{a["factors"]["motion"]}',fontsize=10)
            else:ax.text(.5,.5,f'{context}\n{scenario}\nNo accepted sample',ha='center')
    fig.tight_layout();fig.savefig(media/'contexts_conditions.png',dpi=120);plt.close(fig)

    fig,axes=plt.subplots(1,3,figsize=(14,4))
    for ax,factor in zip(axes,('context','motion','scenario')):
        values=report['coverage'][factor];x=np.arange(len(values))
        for offset,key,color in [(-.24,'planned','#d4d7de'),(0,'attempted','#73a6c2'),(.24,'accepted','#16876d')]:
            ax.bar(x+offset,[r[key] for r in values],width=.24,label=key,color=color)
        ax.set_xticks(x,[r['values'][factor].replace('_','\n') for r in values],fontsize=9);ax.set_ylabel('Captures');ax.legend(fontsize=8)
    fig.suptitle('Plan coverage versus observed acceptance (OMY development captures)');fig.tight_layout();fig.savefig(media/'coverage.png',dpi=140);plt.close(fig)

    curves=[a for a in accepted if a['factors']['robot']=='omy' and a['factors']['object']=='box' and a['factors']['scenario']=='grasp_transport']
    if baseline:
        curves += [a for a in audit([baseline])['attempt_details'] if a['accepted'] and a['factors']['scenario']=='grasp_transport']
    fig,axes=plt.subplots(1,3,figsize=(15,4.5))
    for a in curves:
        rows=[json.loads(s) for s in (Path(a['source'])/'sample/frames.jsonl').read_text().splitlines()]
        rows=[r for r in rows if r['task_phase']=='carry'];poses=np.array([r['T_world_object_gt'] for r in rows]);times=np.array([r['timestamp_s'] for r in rows]);times-=times[0]
        xy=(poses[:,:2,3]-poses[0,:2,3])*1000;label=a['factors']['motion'];color=COLORS[label]
        axes[0].plot(xy[:,0],xy[:,1],label=label,color=color);axes[0].scatter(*xy[-1],color=color,s=20)
        distance=np.linalg.norm(np.diff(poses[:,:3,3],axis=0),axis=1)*1000
        axes[1].plot(times,np.r_[0,np.cumsum(distance)],label=label,color=color)
        axes[2].plot(times[1:],distance/np.diff(times),label=label,color=color)
    axes[0].set(xlabel='Object ΔX (mm)',ylabel='Object ΔY (mm)',title='Measured carry paths');axes[0].axis('equal')
    axes[1].set(xlabel='Carry time (s)',ylabel='Accumulated 3D path (mm)',title='Pause / reverse adds path, not just displacement')
    axes[2].set(xlabel='Carry time (s)',ylabel='Sampled speed (mm/s)',title='Measured object speed')
    for ax in axes:ax.legend(fontsize=8);ax.grid(alpha=.2)
    fig.tight_layout();fig.savefig(media/'measured_motion.png',dpi=140);plt.close(fig)

    for scenario in SCENARIOS:
        clips=[boxes[(c,scenario)] for c in CONTEXTS if (c,scenario) in boxes]
        if not clips:continue
        cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-v','error']
        for a in clips:cmd+=['-i',str(media/(a['episode_id']+'.mp4'))]
        duration=max(a['measured']['duration_s'] for a in clips)
        graph=[]
        for i,a in enumerate(clips):
            graph.append(f'[{i}:v]fps=4,scale=320:240,tpad=stop_mode=clone:stop_duration={duration}[v{i}]')
        graph.append(''.join(f'[v{i}]' for i in range(len(clips)))+f'hstack=inputs={len(clips)},trim=duration={duration},split[a][b]')
        graph.append('[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=5[out]')
        subprocess.run(cmd+['-filter_complex',';'.join(graph),'-map','[out]','-loop','0',str(media/(scenario+'.gif'))],check=True)
    (evidence/'media_sources.json').write_text(json.dumps(dict(files=sources,
        note='Original RGB videos and validation overlays copied byte-for-byte. Static panels use original RGB. GIFs are 4 fps previews, ordered workbench/desk/shelf where accepted; shorter clips freeze at their final frame.'),indent=2)+'\n')
    (output/'MEDIA.md').write_text('# Accepted sample media\n\nMachine-readable factors accompany each sample. This index supplies media links; the scenario rationale is explained at pipeline level in [DIVERSITY.md](../DIVERSITY.md).\n\n| Robot | Object | Context | Condition | Motion | Video |\n| --- | --- | --- | --- | --- | --- |\n'+'\n'.join(video_links)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('runs',type=Path,nargs='+');p.add_argument('--output',type=Path,required=True);p.add_argument('--baseline',type=Path)
    a=p.parse_args();r=prepare(a.runs,a.output,a.baseline)
    print(json.dumps({k:r[k] for k in ('attempts','accepted_unique_captures','accepted_physical_recipe_groups','selected_frames')},indent=2))
