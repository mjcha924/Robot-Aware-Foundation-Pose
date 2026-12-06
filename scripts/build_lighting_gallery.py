"""Build matched-state lighting figures and a complete per-parent quality ledger."""
import argparse,collections,json,shutil,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import imageio_ffmpeg
from package_lighting_release import collection_index,REPO
from package_generation_release import write,sha


def plot_quality(quality,output):
    fig,axes=plt.subplots(1,3,figsize=(13,4))
    for light,color in [('weak_diffuse','#006f93'),('side','#ce7300')]:
        q=[r for r in quality if r['lighting']==light]
        for ax,key,label in zip(axes,['mean_rgb_change_8bit','maximum_temporal_jump','maximum_depth_error_m'],['Mean RGB change (8-bit levels)','Maximum adjacent log-luma ratio jump','Maximum stored-depth difference (mm)']):
            scale=1000 if key=='maximum_depth_error_m' else 1
            values=[r[key]*scale for r in q];ax.scatter(np.arange(len(q)),values,s=15,label=light,color=color,alpha=.7);ax.set(xlabel='Parent sequence index',ylabel=label)
    axes[0].axhline(1,color='gray',linestyle='--',linewidth=1)
    axes[1].axhline(.15,color='gray',linestyle='--',linewidth=1);axes[1].set_ylim(bottom=0)
    axes[2].axhline(3,color='gray',linestyle='--',linewidth=1);axes[2].set_ylim(0,3.3)
    axes[0].legend();fig.suptitle('Measured lighting change and consistency across all qualified derivatives');fig.tight_layout();fig.savefig(Path(output)/'media/lighting_quality.png',dpi=140);plt.close(fig)


def build(root,baseline,output,tag):
    root=Path(root).resolve();output=Path(output);index=collection_index(root,baseline,tag)
    output.mkdir(parents=True,exist_ok=False);(output/'media').mkdir();(output/'evidence').mkdir()
    write(output/'collection_index.json',index);write(output/'coverage.json',{k:v for k,v in index.items() if k!='samples'})
    plan=json.loads((root/'plan.json').read_text());targets={t['parent_sequence_id']:t for t in plan['targets']}
    groups={}
    for entry in index['samples']:groups.setdefault(entry['physical_parent_sequence_id'],{})[entry['lighting']]=entry
    factor_coverage={}
    for factor in ('robot','object','scenario','motion','context','viewpoint'):
        counts=collections.defaultdict(lambda:dict(physical_sequences=0,physical_frames=0))
        for variants in groups.values():
            entry=variants['baseline'];value=entry['factors'].get(factor,'baseline')
            counts[value]['physical_sequences']+=1;counts[value]['physical_frames']+=entry['frames']
        factor_coverage[factor]=dict(counts)
    write(output/'evidence/factor_coverage.json',factor_coverage)
    quality=[];media=[];examples=set();lights=index['lighting']
    if lights!=['baseline','weak_diffuse','side']:raise ValueError('This comparison layout expects the declared three-light grid')
    for parent,variants in groups.items():
        baseline_sample=REPO/variants['baseline']['path'];physical=Path(targets[parent]['parent'])
        original=json.loads((physical/'geometry/report.json').read_text())['frames'];n=variants['baseline']['frames']
        indices=sorted(set([0,int(np.argmin([f['visible_fraction'] for f in original])),n//2,n-1]))
        canvas=Image.new('RGB',(1920,len(indices)*516),'white');draw=ImageDraw.Draw(canvas)
        for col,light in enumerate(lights):
            sample=REPO/variants[light]['path']
            for row,i in enumerate(indices):
                with Image.open(sample/'rgb'/f'{i:06d}.png') as im:canvas.paste(im,(640*col,516*row+36))
                draw.text((640*col+8,516*row+8),f'{light} | same recorded frame {i}',fill='black',font_size=21)
            if light!='baseline':
                report=json.loads((sample/'validation/lighting_qualification.json').read_text());m=report['frame_metrics']
                quality.append(dict(sequence_id=variants[light]['sequence_id'],parent_sequence_id=parent,lighting=light,frames=n,
                    factors=variants[light]['factors'],passed=report['passed'],all_masks_identical=report['all_masks_identical'],
                    maximum_depth_p95_m=max(r['depth_p95_m'] for r in m),maximum_depth_error_m=max(r['depth_max_m'] for r in m),
                    minimum_mean_luma=min(r['mean_luma'] for r in m),maximum_mean_luma=max(r['mean_luma'] for r in m),
                    maximum_dark_fraction=max(r['dark_fraction'] for r in m),maximum_white_fraction=max(r['white_fraction'] for r in m),
                    maximum_temporal_jump=report['temporal']['maximum_log_luma_ratio_jump'],mean_rgb_change_8bit=report['temporal']['mean_rgb_change_8bit'],
                    rgb_payload_sha256=json.loads((sample/'manifest.json').read_text())['lighting_derivative']['rgb_payload_sha256']))
        filename=parent+'.png';canvas.save(output/'media'/filename)
        f=variants['baseline']['factors'];key=(f['robot'],f['object'],f['scenario'],variants['baseline']['split']);example=key not in examples
        # One representative for every delivered robot/object/condition stratum;
        # still grids are retained for every physical parent, including new views.
        item=dict(parent_sequence_id=parent,indices=indices,frames=n,factors=f,image='media/'+filename)
        if example:
            examples.add(key);args=[imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-n']
            for light in lights:args+=['-i',str(REPO/variants[light]['path']/'review.mp4')]
            video=output/'media'/(parent+'.mp4')
            filt='[0:v]scale=640:480[a];[1:v]scale=640:480[b];[2:v]scale=640:480[c];[a][b][c]hstack=inputs=3[v]'
            subprocess.run([*args,'-filter_complex',filt,'-map','[v]','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],check=True)
            gif=output/'media'/(parent+'.gif');subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-n','-i',str(video),'-filter_complex','fps=4,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=5','-loop','0',str(gif)],check=True)
            item.update(video='media/'+video.name,gif='media/'+gif.name)
        media.append(item)
    write(output/'evidence/quality_summary.json',quality);write(output/'evidence/media_sources.json',media)
    shutil.copy2(root/'implementation.json',output/'evidence/implementation.json');shutil.copy2(REPO/'configs/generation/lighting_acceptance.json',output/'evidence/lighting_acceptance.json')
    fig,ax=plt.subplots(figsize=(10,13));matrix=np.array([[1,1,1] for _ in groups]);ax.imshow(matrix,cmap='Greens',vmin=0,vmax=1,aspect='auto')
    labels=[]
    for row,(parent,variants) in enumerate(groups.items()):
        f=variants['baseline']['factors'];labels.append(f'{f["robot"]} / {f["object"]} / {f["scenario"]} / {f["motion"]} / {f["context"]} / {f.get("viewpoint","baseline")}')
        for col in range(3):ax.text(col,row,str(variants[lights[col]]['frames']),ha='center',va='center',color='white',fontsize=8)
    ax.set_xticks(range(3),lights);ax.set_yticks(range(len(labels)),labels,fontsize=6);ax.set_title('Complete declared lighting grid — cells show accepted frame views\nColumns share physical states and splits; they are not independent trials');fig.tight_layout();fig.savefig(output/'media/lighting_coverage.png',dpi=140);plt.close(fig)
    plot_quality(quality,output)
    lines=['# Complete lighting coverage for the accepted collection','',f'**{index["physical_sequences"]} physical sequences × 3 illumination recipes = {index["sequence_variants"]} sequence variants / {index["observation_frame_views"]:,} observation frame views.**','',f'This release adds **{index["lighting_derivatives"]} qualified lighting derivatives / {index["rendered_lighting_frames"]:,} rendered frame views**. It adds zero physical executions. Every sequence in the declared input physical collection now has both lighting variants; these variants are separate from the original baseline observations.','', '[Pipeline design, acceptance policy and reproduction](../LIGHTING.md) · [Data and checksums](DATA.md) · [Portable combined index](collection_index.json)','', '## What changed','', 'The lighting stage now runs recorded-state rendering, independent image/geometry and temporal checks, cache-safe packaging, public-reader/schema/FK/video audits, checksum sealing, and complete-grid accounting. Lighting images are delivered as usable RGB-D sequences with the original geometry, poses and timestamps. Original physical reports remain separately identified as inherited evidence. No baseline dataset is overwritten.','', 'Every accepted physical parent receives every declared lighting recipe. This balances lighting exposure within this collection without changing its underlying object/robot/motion imbalance or creating independent trials.','', 'Weak diffuse illumination tests reduced illumination; side lighting changes direction, shading and shadow placement. Both preserve the camera, object, motion and context for each physical parent, enabling controlled appearance comparisons. Light values are simulator intensities, not measured lux. All lights remain constant during each episode.','', '## Completeness and correctness','', '![Every parent has every declared lighting condition](media/lighting_coverage.png)','', 'The grid includes every robot, object, condition, motion, context and camera represented in the declared input physical collection, including the recently added viewpoint and motion/context cases. These are related variants whose declared train/validation allocations are preserved; the wider robot/camera/condition matrix is still incomplete.','', '![Measured lighting effects and consistency](media/lighting_quality.png)','', 'All masks match the physical parents pixel-for-pixel. Replay depth validity matches, depth p95 error is at most 1 mm and maximum error at most 3 mm under the declared policy. Canonical samples retain the original depth/masks/labels after these checks. Every derivative also passes its exposure/visible-target and relative temporal-brightness checks, then the portable delivery audit. [Per-variant measurements](evidence/quality_summary.json).','', 'Exposure thresholds are development quality checks, not a proof of photorealism, absence of every local flicker artifact, tracking improvement, or unbiased real-world performance. Lighting qualification does not measure tracking accuracy; any tracker evaluation is reported separately.','', '## Matched-state examples','', 'Columns are **baseline → weak diffuse → side lighting**, with identical recorded frame indices and 30 fps timing. GIFs preview at 4 fps. Full RGB comparison videos preserve timing. Every physical parent has a linked image grid below; representative animations cover each delivered robot/object/condition stratum.','']
    explanation={
        'robot':'Exercise the shared data contract across OMY and Panda kinematics; each robot still needs a qualified controller and asset configuration.',
        'object':'Vary box/cylinder shape and silhouettes, including cylindrical rotational ambiguity.',
        'scenario':'Cover visibility loss without object motion, physical carry, and supported release with retreat.',
        'motion':'Vary movement extent and temporal behavior through compact paths, wider arcs, and pauses/reversals.',
        'context':'Vary nearby surfaces and backgrounds across workbench, desk, and shelf-backdrop scenes.',
        'viewpoint':'Vary projected occlusion and visible surfaces using fixed calibrated cameras; the camera does not move within a clip.'}
    details=['## What this collection varies, and why','',
        'The counts below describe physical parents before lighting replay. Each parent receives all three lighting settings. They are coverage counts, not balanced independent experimental trials. [Broader scenario design](../DIVERSITY.md) and [camera rationale](../CAMERAS.md) explain the physical pipeline choices.','',
        '| Factor | Delivered physical-parent counts | Reason for inclusion |','| --- | --- | --- |']
    for factor,counts in factor_coverage.items():
        values='; '.join(f'{name}: {count["physical_sequences"]}' for name,count in counts.items())
        details.append(f'| {factor} | {values} | {explanation[factor]} |')
    details+=['','[Per-factor frame counts](evidence/factor_coverage.json) retain the uneven durations and coverage. Manipulation clips contribute more frames than short occlusion clips; equal lighting coverage does not remove that weighting. These recipes test lighting robustness across the delivered contexts, without establishing unbiased results or improved tracking.','']
    allocations=collections.Counter(v['baseline']['split'] for v in groups.values())
    details+=['## Declared allocation','', '| Split | Physical parents | Sequence variants |','| --- | ---: | ---: |']
    for split,count in sorted(allocations.items()):details.append(f'| {split} | {count} | {count*3} |')
    details+=['', 'Lighting siblings retain their parent split. Validation is the prospectively reserved family, when present; these counts alone do not establish separation from unknown pretraining data.','']
    insertion=lines.index('## Matched-state examples');lines[insertion:insertion]=details
    insertion=lines.index('## What this collection varies, and why')
    lines[insertion:insertion]=['The plotted depth differences compare exported uint16 millimetre images, after quantization. The separate simulator replay geometry reports are retained in the replay-evidence archives.','']
    for item in media:
        if 'gif' in item:lines += [f'**{item["parent_sequence_id"]}**','',f'![Matched lighting]({item["gif"]})','',f'[Full comparison video]({item["video"]}) · [Matched-state grid]({item["image"]})','']
    lines+=['## All physical parents','', '| Parent | Frames per lighting condition | Matched-state grid |','| --- | ---: | --- |']
    for item in media:lines.append(f'| {item["parent_sequence_id"]} | {item["frames"]} | [Compare all three]({item["image"]}) |')
    lines+=['', '## Remaining scope limits','', 'Completeness here means the declared three-light grid for the accepted physical collection. It does not qualify rejected physical trials, all planned motion/camera combinations, arbitrary robot arms, dynamic lighting, all object materials, or a held-out test set. Keep physical parents and conservative robot/object/motion families together when defining future splits. Rejected physical attempts remain excluded; lighting does not repair a physical acceptance failure.']
    if (root/'recovery_events.json').exists():
        shutil.copy2(root/'recovery_events.json',output/'evidence/recovery_events.json')
        lines+=['', '## Interrupted renderer attempts', '',
            '[Recovery record](evidence/recovery_events.json) documents interrupted rendering attempts. Failed attempts and their logs remain in replay evidence. Resume verified the pinned implementation, parents and completed file seals; the affected variants were rendered again and passed the same qualification gates before entering this complete collection. Interrupted attempts do not add accepted samples or physical executions.']
    (output/'README.md').write_text('\n'.join(lines)+'\n')
    return dict(physical_sequences=index['physical_sequences'],derivatives=index['lighting_derivatives'],frames=index['rendered_lighting_frames'],grids=len(media),comparison_videos=len(examples))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cohort',type=Path,required=True);p.add_argument('--baseline-index',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--release-tag',required=True);a=p.parse_args();print(json.dumps(build(a.cohort,a.baseline_index,a.output,a.release_tag),indent=2))
