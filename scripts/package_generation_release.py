"""Build the December 2026 qualification gallery and checksummed release archives.

This prepares local publication artifacts only. Git commits and GitHub release
publication remain explicit operations. Raw captures are never added to Git.
"""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

REPO=Path(__file__).resolve().parents[1]
TAG='data-generation-v1-20261201'
RELEASE=f'https://github.com/mjcha924/Robot-Aware-Foundation-Pose/releases/download/{TAG}'
OMY=REPO/'outputs/generation_omy_qualification_004'
FRANKA=REPO/'outputs/generation_franka_tasks_003'
EPISODES={'occlusion':'omy_box_partial_occlusion_00',
          'grasp_transport':'omy_box_grasp_transport_00',
          'release_retreat':'omy_box_release_retreat_00'}


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def write(path,value):
    Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def media(destination):
    import numpy as np
    from PIL import Image
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import imageio_ffmpeg
    destination=Path(destination);gallery=destination/'media';gallery.mkdir(parents=True,exist_ok=False)
    evidence=destination/'evidence';evidence.mkdir(exist_ok=False)
    copied=[]
    def copy(source,target):
        source=Path(source);target=Path(target);shutil.copy2(source,target)
        copied.append({'path':str(target.relative_to(destination)),
                       'source':str(source.relative_to(REPO)),'sha256':sha(target)})
    examples=REPO/'outputs/generation_lighting_examples_001'
    for name in ('lighting_comparison.png','lighting_comparison.mp4'):
        copy(examples/name,gallery/name)
    video_names=['lighting_comparison']
    for key,episode in EPISODES.items():
        root=OMY/episode
        assert json.loads((root/'status.json').read_text())['accepted'] is True
        copy(root/'sample/review.mp4',gallery/f'omy_{key}.mp4')
        copy(root/'sample/validation/geometry_overlay.mp4',gallery/f'omy_{key}_overlay.mp4')
        video_names.append('omy_'+key)
        for name in ('status.json','delivery_audit.json'):
            copy(root/name,evidence/f'{key}_{name}')
        for name in ('acceptance.json','expansion_acceptance.json','task_behavior.json','all_link_fk.json'):
            copy(root/'sample/validation'/name,evidence/f'{key}_{name}')
    copy(FRANKA/'review/pick_place.mp4',gallery/'franka_pick_place.mp4')
    copy(REPO/'outputs/generation_franka_geometry_audit_002/geometry_overlay.mp4',gallery/'franka_geometry_overlay.mp4')
    video_names.append('franka_pick_place')
    copy(FRANKA/'report.json',evidence/'franka_physical_report.json')
    copy(OMY/'summary.json',evidence/'omy_summary.json')
    copy(REPO/'outputs/generation_v1_software_checks_002/report.json',evidence/'software_checks.json')
    copy(REPO/'outputs/generation_v1_regression_002/report.json',evidence/'existing_omy_regression.json')
    # Keep full per-frame evidence in the release; compact summaries are easy to read on GitHub.
    for name,path in [('franka_geometry',REPO/'outputs/generation_franka_geometry_audit_002/report.json'),
                      ('weak_lighting',REPO/'outputs/generation_omy_lighting_001/replay_report.json'),
                      ('side_lighting',REPO/'outputs/generation_omy_lighting_004/replay_report.json')]:
        report=json.loads(path.read_text());frames=report.pop('frames')
        report['frame_count']=len(frames);report['full_report_in_release']=str(path.relative_to(REPO))
        if name=='franka_geometry':
            report['minimum_target_iou']=min(r['target_mask_iou'] for r in frames)
            report['maximum_robot_depth_p95_m']=max(r['robot_audit_depth_p95_m'] for r in frames)
        else:
            report['minimum_target_iou']=min(r['mask_iou'] for r in frames)
            report['maximum_depth_p95_m']=max(r['depth_p95_m'] for r in frames)
        write(evidence/(name+'.json'),report)
    # Small looping previews work directly in GitHub Markdown; MP4 keeps full detail and timing.
    for name in video_names:
        width=900 if name=='lighting_comparison' else 400
        filt=f'fps=4,scale={width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=5'
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',str(gallery/(name+'.mp4')),
                        '-filter_complex',filt,'-loop','0',str(gallery/(name+'.gif'))],check=True)

    def panel(name,frames,columns=4):
        rows=(len(frames)+columns-1)//columns
        fig,axes=plt.subplots(rows,columns,figsize=(columns*4,rows*3.3),squeeze=False)
        for ax,(path,label) in zip(axes.flat,frames):
            ax.imshow(np.asarray(Image.open(path)),interpolation='none');ax.set_title(label,fontsize=11);ax.axis('off')
        for ax in list(axes.flat)[len(frames):]:ax.axis('off')
        fig.tight_layout();fig.savefig(gallery/name,dpi=120);plt.close(fig)
    frames=[]
    for key,indices in [('occlusion',[0,58,120,220]),('grasp_transport',[0,190,390,700]),('release_retreat',[0,65,140,270])]:
        root=OMY/EPISODES[key]/'sample'
        rows=[json.loads(line) for line in (root/'frames.jsonl').read_text().splitlines()]
        for i in indices:frames.append((root/'rgb'/f'{i:06d}.png',f'{key.replace("_"," ")} · {rows[i]["task_phase"]}\nframe {i} / {i/30:.2f} s'))
    panel('omy_conditions_storyboard.png',frames)
    panel('franka_storyboard.png',[(FRANKA/'rgb'/f'{i:06d}.png',label+f' · source frame {i}')
                                 for i,label in [(480,'Approach'),(630,'Closure'),(840,'Transport'),(1240,'Released and clear')]])
    panel('geometry_comparison.png',[(OMY/EPISODES['grasp_transport']/'geometry/000870.png','OMY: exported robot/object contours'),
                                    (REPO/'outputs/generation_franka_geometry_audit_002/000780.png','Franka: exported robot/object contours')],columns=2)
    panel('audit_mask_correction.png',[(REPO/'outputs/generation_franka_geometry_audit_001/000420.png','Rejected audit: table enters robot mask'),
                                      (REPO/'outputs/generation_franka_geometry_audit_002/000420.png','Corrected audit: robot isolated')],columns=2)
    root=OMY/EPISODES['grasp_transport']/'sample';index=300
    fig,axes=plt.subplots(1,3,figsize=(15,4.5))
    axes[0].imshow(np.asarray(Image.open(root/'rgb'/f'{index:06d}.png')));axes[0].set_title('RGB — public observation')
    depth=np.asarray(Image.open(root/'depth'/f'{index:06d}.png')).astype(float)*.001
    im=axes[1].imshow(np.ma.masked_equal(depth,0),cmap='viridis',vmin=1,vmax=3);axes[1].set_title('Depth — display colors only')
    fig.colorbar(im,ax=axes[1],fraction=.035,label='metres')
    axes[2].imshow(np.asarray(Image.open(root/'masks'/f'{index:06d}.png')),cmap='gray',vmin=0,vmax=255)
    axes[2].set_title('Object mask — privileged label')
    for ax in axes:ax.axis('off')
    fig.tight_layout();fig.savefig(gallery/'rgb_depth_mask.png',dpi=120);plt.close(fig)
    old=REPO/'outputs/generation_omy_qualification_003/omy_box_grasp_transport_00/raw'
    new=OMY/EPISODES['grasp_transport']/'raw'
    fig,axes=plt.subplots(1,2,figsize=(12,4.8))
    for ax,root,label in zip(axes,[old,new],['Rejected capture','Synchronized capture']):
        before=np.asarray(Image.open(root/'depth/000843.png')).astype(float)
        after=np.asarray(Image.open(root/'depth/000844.png')).astype(float)
        delta=np.abs(after-before)
        im=ax.imshow(delta,cmap='magma',vmin=0,vmax=20)
        ax.set_title(f'{label}\nFrame 844 versus 843: {np.count_nonzero(delta):,} changed pixels');ax.axis('off')
    fig.colorbar(im,ax=list(axes),fraction=.025,label='Absolute depth change (mm; display capped at 20)')
    fig.suptitle('Measured joints moved in both captures; only the corrected depth frame updated')
    fig.savefig(gallery/'capture_sync_correction.png',dpi=130,bbox_inches='tight');plt.close(fig)
    write(evidence/'media_sources.json',{'copied_originals':copied,
        'derived_figures':'Storyboards use original RGB. Depth/change panels are labeled scientific visualizations; GIFs are reduced-size previews.',
        'builder':'scripts/package_generation_release.py'})
    print('Gallery prepared:',gallery,flush=True)


def evidence_paths():
    paths=[]
    for root in ['generation_omy_qualification_003','generation_franka_tasks_001','generation_franka_tasks_002',
                 'generation_franka_geometry_audit_001']:
        for p in sorted((REPO/'outputs'/root).rglob('*')):
            if p.is_file() and p.suffix in ('.json','.jsonl','.txt','.log','.py'):
                paths.append(p.relative_to(REPO))
    for frame in [843,844,863,864]:
        for folder in ['rgb','depth']:
            paths.append(Path(f'outputs/generation_omy_qualification_003/omy_box_grasp_transport_00/raw/{folder}/{frame:06d}.png'))
    for frame in [420,450,780]:paths.append(Path(f'outputs/generation_franka_geometry_audit_001/{frame:06d}.png'))
    for frame in [450,600,884,945]:paths.append(Path(f'outputs/generation_franka_tasks_002/rgb/{frame:06d}.png'))
    for root in ['generation_v1_regression_002','generation_v1_software_checks_001','generation_v1_software_checks_002',
                 'generation_shared_capture_smoke_001','generation_omy_geometry_smoke_001']:
        paths.append(Path('outputs')/root)
    return paths


def archive_one(output,name,roots):
    roots=[Path(r) for r in roots];files={}
    for root in roots:
        path=REPO/root
        for file in sorted(path.rglob('*')) if path.is_dir() else [path]:
            if file.is_symlink():raise ValueError('Unexpected symlink in release: '+str(file))
            if file.is_file():
                rel=str(file.relative_to(REPO))
                files[rel]={'bytes':file.stat().st_size,'sha256':sha(file)}
    target=output/(name+'.tar.gz')
    if target.exists():raise FileExistsError(target)
    def normalized(info):
        info.uid=info.gid=0;info.uname=info.gname='';info.mtime=0
        return info
    with tarfile.open(target,'w:gz',compresslevel=1,dereference=False) as tar:
        for rel in sorted(files):tar.add(REPO/rel,arcname=rel,recursive=False,filter=normalized)
    manifest=output/(name+'.files.json')
    write(manifest,{'archive':target.name,'files':files})
    # Verify contents by streaming the archive; hard links reuse a verified earlier member.
    seen={}
    with tarfile.open(target,'r|gz') as tar:
        for member in tar:
            if member.islnk():actual=seen[member.linkname]
            elif member.isfile():
                h=hashlib.sha256();size=0
                with tar.extractfile(member) as stream:
                    for block in iter(lambda:stream.read(1024*1024),b''):h.update(block);size+=len(block)
                actual={'bytes':size,'sha256':h.hexdigest()}
            else:raise ValueError('Unexpected archive member')
            if actual!=files[member.name]:raise ValueError('Archive content mismatch: '+member.name)
            seen[member.name]=actual
    if set(seen)!=set(files):raise ValueError('Archive member inventory mismatch')
    result={'name':target.name,'bytes':target.stat().st_size,'sha256':sha(target),'file_count':len(files),
            'expanded_file_bytes':sum(v['bytes'] for v in files.values()),'file_manifest':manifest.name,
            'url':RELEASE+'/'+target.name,'contents_verified':True}
    if result['bytes']>=2*1024**3:raise ValueError('Release asset exceeds 2 GiB')
    print(name,result['file_count'],'files',result['bytes'],'bytes; verified',flush=True)
    return result


def archives(output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    groups={
      'omy-three-conditions':[Path('outputs/generation_omy_qualification_004')],
      'lighting-replays':[Path('outputs')/name for name in ['generation_omy_qualification_002',
        'generation_omy_baseline_replay_001','generation_omy_lighting_001','generation_omy_lighting_002',
        'generation_omy_lighting_003','generation_omy_lighting_004','generation_lighting_examples_001']],
      'franka-pick-place':[Path('outputs')/name for name in ['generation_franka_tasks_003','generation_franka_geometry_001',
        'generation_franka_geometry_audit_002','generation_franka_dynamics_002','generation_v1_franka_static_001',
        'franka_usd_cache_001/asset_manifest.json']],
      'validation-evidence':evidence_paths()}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        jobs=[pool.submit(archive_one,output,name,roots) for name,roots in groups.items()]
        results=[job.result() for job in jobs]
    catalog={'release_tag':TAG,'role':'development qualification','archives':results,
             'omitted':'Original installed/downloaded simulator USD dependencies, weights, previous delivered cohorts, and full rejected RGB-D captures. Selected rejection evidence is included.',
             'extraction':'Extract all archives at the repository root; members retain outputs/... paths. See DATA.md for metadata relocation and asset dependencies.',
             'independent_sources':'Three OMY physical parent groups plus one standalone Franka trial. Earlier OMY attempts and lighting replays do not add independent parents.'}
    write(output/'release_catalog.json',catalog)
    items=sorted(p for p in output.iterdir() if p.is_file())
    (output/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in items))
    print('Release assets prepared:',output,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['media','archives']);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();(media if a.stage=='media' else archives)(a.output)
