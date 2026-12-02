"""Publishable media/evidence from a completed shared-runner Franka box run.

Creates local artifacts only. All three episodes must pass before preparation.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from package_generation_release import REPO, archive_one, sha, write

SCENARIOS = ('partial_occlusion', 'grasp_transport', 'release_retreat')


def prepare(qualification, output):
    import numpy as np
    from PIL import Image
    import imageio_ffmpeg
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    roots = {name: qualification/f'franka_panda_box_{name}_00' for name in SCENARIOS}
    for root in roots.values():
        for path, key in [('status.json', 'accepted'), ('delivery_audit.json', 'passed'),
                          ('sample/validation/acceptance.json', 'technical_pass'),
                          ('sample/validation/expansion_acceptance.json', 'passed')]:
            if json.loads((root/path).read_text()).get(key) is not True:
                raise ValueError('Unaccepted source: '+str(root/path))
    output.mkdir(parents=True, exist_ok=False)
    media=output/'media';media.mkdir()
    evidence=output/'evidence';evidence.mkdir()
    sources=[];summary={};panels=[]
    for scenario, root in roots.items():
        sample=root/'sample'
        for source, destination in [('sample/review.mp4', f'media/{scenario}.mp4'),
                ('sample/validation/geometry_overlay.mp4', f'media/{scenario}_overlay.mp4'),
                ('status.json',f'evidence/{scenario}_status.json'),
                ('delivery_audit.json',f'evidence/{scenario}_delivery.json'),
                ('sample/validation/acceptance.json',f'evidence/{scenario}_acceptance.json'),
                ('sample/validation/expansion_acceptance.json',f'evidence/{scenario}_scenario.json'),
                ('raw/report.json',f'evidence/{scenario}_physical.json')]:
            shutil.copy2(root/source,output/destination)
            sources.append(dict(source=str((root/source).relative_to(REPO)),
                                destination=destination,sha256=sha(output/destination)))
        geometry=json.loads((root/'geometry/report.json').read_text())['frames']
        rows=[json.loads(line) for line in (sample/'frames.jsonl').read_text().splitlines()]
        visibility=json.loads((sample/'validation/expansion_acceptance.json').read_text())['details']['visibility']
        summary[scenario]=dict(selected_frames=len(rows),raw_frames=json.loads((root/'raw/report.json').read_text())['frames'],
            visibility=visibility,minimum_target_mask_iou=min(r['target_mask_iou'] for r in geometry),
            maximum_robot_depth_p95_m=max(r['robot_audit_depth_p95_m'] for r in geometry))
        phases=[r['task_phase'] for r in rows]
        if scenario=='partial_occlusion':
            indices=[0,min(range(len(geometry)),key=lambda i:geometry[i]['visible_fraction']),240,len(rows)-1]
        elif scenario=='grasp_transport':
            indices=[0,phases.index('lift')+60,phases.index('carry')+90,len(rows)-1]
        else:
            indices=[0,phases.index('place'),phases.index('release')+45,len(rows)-1]
        panels.extend((sample/'rgb'/f'{i:06d}.png',f'{scenario.replace("_", " ")} · {phases[i]}\nframe {i} / {i/30:.2f} s') for i in indices)
        filt='fps=4,scale=400:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=5'
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',str(media/f'{scenario}.mp4'),
                        '-filter_complex',filt,'-loop','0',str(media/f'{scenario}.gif')],check=True)
    fig,axes=plt.subplots(3,4,figsize=(16,10))
    for ax,(path,label) in zip(axes.flat,panels):
        ax.imshow(np.asarray(Image.open(path)));ax.set_title(label,fontsize=10);ax.axis('off')
    fig.tight_layout();fig.savefig(media/'three_conditions.png',dpi=120);plt.close(fig)
    write(evidence/'summary.json',summary)
    write(evidence/'media_sources.json',dict(originals=sources,builder='scripts/package_franka_qualification.py',
        derived='Storyboards use original RGB; GIFs are reduced-size, color-quantized previews.'))
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('qualification',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--archive-output',type=Path)
    parser.add_argument('--release-tag')
    parser.add_argument('--include',type=Path,action='append',default=[],help='Additional evidence files/directories to archive')
    args=parser.parse_args()
    if args.archive_output and not args.release_tag:parser.error('Archives require --release-tag')
    summary=prepare(args.qualification.resolve(),args.output)
    if args.archive_output:
        args.archive_output.mkdir(parents=True,exist_ok=False)
        for path in [args.qualification,*args.include]:
            if not path.exists():raise FileNotFoundError(path)
        roots=[p.resolve().relative_to(REPO) for p in [args.qualification,*args.include]]
        report=archive_one(args.archive_output,'franka-three-conditions',roots)
        report['url']=f'https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/{args.release_tag}/{report["name"]}'
        write(args.archive_output/'release_catalog.json',dict(release_tag=args.release_tag,
            role='development qualification',archives=[report],summary=summary))
        files=sorted(args.archive_output.iterdir())
        (args.archive_output/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in files))
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
