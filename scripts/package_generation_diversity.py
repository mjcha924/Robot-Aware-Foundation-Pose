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


def plot_visibility(accepted,destination):
    groups=[]
    for obj in ('box','cylinder'):
        for scenario in SCENARIOS:
            clips=[a for a in accepted if a['factors']['robot']=='omy' and a['factors']['object']==obj and a['factors']['scenario']==scenario]
            if not clips:continue
            keys=('full_frames','low_frames','partial_frames','clear_frames')
            mean={k:float(np.mean([a['measured']['visibility'][k]/a['measured']['selected_frames'] for a in clips])) for k in keys}
            groups.append(dict(object=obj,scenario=scenario,captures=len(clips),
                frames=sum(a['measured']['selected_frames'] for a in clips),mean_sequence_fraction=mean,
                frame_counts={k:sum(a['measured']['visibility'][k] for a in clips) for k in keys}))
    if not groups:return []
    fig,axes=plt.subplots(1,2,figsize=(12,4.8));x=np.arange(len(groups))
    labels=[g['object']+' / '+dict(zip(SCENARIOS,'ABC'))[g['scenario']] for g in groups]
    axes[0].bar(x,[g['frames'] for g in groups],color='#73a6c2');axes[0].set(ylabel='Selected frames',title='Equal capture counts do not balance frames')
    bottom=np.zeros(len(groups))
    for key,label,color in [('full_frames','Hidden: 0%','#333b48'),('low_frames','Low: >0–<30%','#bd6841'),('partial_frames','Partial: 30–<80%','#d3b35d'),('clear_frames','Clear: ≥80%','#16876d')]:
        values=np.array([g['mean_sequence_fraction'][key] for g in groups])*100
        axes[1].bar(x,values,bottom=bottom,label=label,color=color);bottom+=values
    axes[1].set(ylabel='Mean within-sequence share (%)',title='Visibility mix, equal weight per sequence',ylim=(0,100))
    axes[1].legend(fontsize=8,loc='upper center',bbox_to_anchor=(.5,-.16),ncol=2)
    for ax in axes:ax.set_xticks(x,labels,rotation=25,ha='right');ax.grid(axis='y',alpha=.15)
    fig.tight_layout();fig.savefig(destination,dpi=140);plt.close(fig)
    return groups


def plot_support(before,after,model,destination):
    vertices=np.array([[float(x) for x in line.split()[1:4]] for line in (model/'object.obj').read_text().splitlines() if line.startswith('v ')])
    fig,axes=plt.subplots(1,2,figsize=(11,4))
    for root,label,color in [(before,'Before: proximity-only controller','#bd4d3a'),(after,'After: support impulse required','#16876d')]:
        rows=read(root/'diagnostics.json')['frames'];release=next(i for i,r in enumerate(rows) if r['phase']=='release')
        selected=rows[max(0,release-45):release+31]
        times=np.array([r['physics_time_s'] for r in selected])-rows[release]['physics_time_s']
        poses=np.array([r['target_usd_world'] for r in selected])
        table_height=read(root/'task_behavior.json')['table_height_m']
        gap=np.array([(vertices@t[:3,:3].T+t[:3,3])[:,2].min() for t in poses])-table_height
        impulses=[sum(e['impulse_norm_sum_Ns'] for e in r['validation_contact_events'] if any(a.startswith('/World/PackingTable/') for a in e['actors'])) for r in selected]
        axes[0].plot(times,gap*1000,color=color,label=label);axes[1].plot(times,impulses,color=color,label=label)
    axes[0].axhline(0,color='#777',linewidth=.7);axes[0].set(ylabel='Visual object bottom minus table (mm)',title='Near the table does not prove support',ylim=(-.3,3.5))
    axes[1].set(ylabel='Summed table/target impulse per frame (N·s)',title='Require measured support before opening')
    for ax in axes:
        ax.axvline(0,color='#333',linestyle='--',linewidth=.8);ax.set(xlabel='Time relative to release phase (s)',xlim=(-.5,.5));ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.tight_layout();fig.savefig(destination,dpi=150);plt.close(fig)


def plot_workspace(before,after,destination):
    """Compare actual final renders and robot-contact evidence, without retouching."""
    fig,axes=plt.subplots(1,2,figsize=(12.8,5.6));evidence=[]
    for ax,root,label in zip(axes,(before,after),('Original workspace/controller — rejected','Corrected controller + 50 mm workspace shift')):
        rows=read(root/'raw/diagnostics.json')['frames'];last=rows[-1]['frame']
        events=[e for r in rows[-30:] for e in r['validation_contact_events']
                if e['point_count']>0 and any(a.startswith('/World/Robot/') for a in e['actors'])]
        contacts=len(events);positive=sum(e['impulse_norm_sum_Ns']>1e-8 for e in events)
        release_impulses=[e['impulse_norm_sum_Ns'] for r in rows if r['phase']=='release'
                          for e in r['validation_contact_events']
                          if any(a.startswith('/World/Robot/') and '/gripper/' not in a for a in e['actors'])]
        path=root/'raw/rgb'/f'{last:06d}.png';ax.imshow(Image.open(path));ax.axis('off')
        ax.set_title(f'{label}\nFinal 30 frames: {contacts} contact records; {positive} nonzero impulse',fontsize=10)
        evidence.append(dict(source=str(path),sha256=sha(path),final_30_frame_robot_contact_records=contacts,
            final_30_frame_positive_robot_contact_impulses=positive,
            maximum_robot_contact_impulse_Ns=max((e['impulse_norm_sum_Ns'] for e in events),default=0.),
            release_phase_non_gripper_robot_impulse_max_Ns=max(release_impulses,default=0.)))
    fig.tight_layout();fig.savefig(destination,dpi=120);plt.close(fig)
    return evidence


def plot_placement_feedback(before,after,destination):
    fig,axes=plt.subplots(1,2,figsize=(12,4.5));evidence=[]
    for root,label,color in [(before,'Previous controller','#bd4d3a'),(after,'Corrected controller','#16876d')]:
        rows=[r for r in read(root/'raw/diagnostics.json')['frames'] if r.get('controller_diagnostic',{}).get('phase_before_step')=='place']
        d=[r['controller_diagnostic'] for r in rows];times=np.array([r['physics_time_s'] for r in rows]);times-=times[0]
        desired=np.array([r['target_world_m'] for r in d]);actual=np.array([r['measured_control_point_before_step_m'] for r in d])
        table=read(root/'raw/task_behavior.json')['table_height_m'];gap=np.array([r['object_bottom_before_step_m'] for r in d])-table
        axes[0].plot(times,(desired[:,2]-actual[:,2])*1000,label=label,color=color)
        axes[1].plot(times,gap*1000,label=label,color=color)
        evidence.append(dict(source=str(root),placement_frames=len(rows),minimum_command_minus_measured_z_m=float((desired[:,2]-actual[:,2]).min()),
            maximum_horizontal_tracking_error_m=float(np.linalg.norm(desired[:,:2]-actual[:,:2],axis=1).max()),minimum_visual_clearance_m=float(gap.min())))
    axes[0].axhline(-10,color='#555',linestyle='--',linewidth=.8,label='10 mm descent lead bound')
    axes[0].set(ylabel='Command height minus measured tool height (mm)',title='Prevent descent-command accumulation')
    axes[1].axhline(0,color='#555',linewidth=.8);axes[1].set(ylabel='Visual object bottom above table (mm)',title='Measured approach to support')
    for ax in axes:ax.set_xlabel('Time in placement phase (s)');ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.tight_layout();fig.savefig(destination,dpi=140);plt.close(fig)
    return evidence


def plot_jacobian(before,after,destination):
    """Independent numerical probes, not a physical task-success comparison."""
    original=read(before);corrected=read(after)
    old=float(original['max_absolute_difference'])
    new=max(r['linear_max_absolute_error'] for r in corrected['frames'])
    fig,ax=plt.subplots(figsize=(8,4.5))
    ax.bar(['Original reference point','COM-aware point conversion'],[old,new],color=['#bd4d3a','#16876d'])
    ax.set_yscale('log');ax.axhline(corrected['tolerance'],color='#555',linestyle='--',label='Numerical acceptance tolerance')
    for i,value in enumerate([old,new]):ax.text(i,value*1.3,f'{value:.2e}',ha='center')
    ax.set(ylabel='Maximum linear Jacobian entry error (m/rad)',title='Controller Jacobian versus finite-difference FK',ylim=(1e-7,1))
    ax.legend();ax.grid(axis='y',alpha=.2);fig.tight_layout();fig.savefig(destination,dpi=140);plt.close(fig)
    return dict(before=str(before),after=str(after),original_maximum_error=old,corrected_maximum_error=new,
                scope='Separate short diagnostic probes; different states. Physical capture acceptance is assessed independently.')


def plot_drive_tracking(before,after,destination):
    fig,axes=plt.subplots(1,2,figsize=(12,4.5));evidence=[]
    for root,label,color in [(before,'Previous drive/IK settings','#bd4d3a'),(after,'Retuned drive/IK settings','#16876d')]:
        rows=[r for r in read(root/'raw/diagnostics.json')['frames'] if r.get('controller_diagnostic',{}).get('phase_before_step') in ('carry','place')]
        times=np.array([r['physics_time_s'] for r in rows]);times-=times[0]
        errors=np.array([np.linalg.norm(np.asarray(r['controller_diagnostic']['target_world_m'])-r['controller_diagnostic']['measured_control_point_before_step_m']) for r in rows])
        actual=np.array([r['controller_diagnostic']['joint_positions_before_step'][4] for r in rows])
        targets=np.radians([r['command_degrees'][4] for r in rows])
        axes[0].plot(times,errors*1000,color=color,label=label)
        axes[1].plot(times,np.degrees(actual),color=color,label=label+' measured')
        axes[1].plot(times,np.degrees(targets),color=color,linestyle='--',linewidth=.8,label=label+' target')
        evidence.append(dict(source=str(root),frames=len(rows),median_position_error_m=float(np.median(errors)),p95_position_error_m=float(np.percentile(errors,95)),maximum_position_error_m=float(errors.max())))
    axes[0].set(ylabel='Control-point position error (mm)',title='Measured transport and placement tracking')
    axes[1].set(ylabel='Joint 5 angle (degrees)',title='Wrist target versus measured joint state')
    for ax in axes:ax.set_xlabel('Time from carry start (s)');ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.tight_layout();fig.savefig(destination,dpi=140);plt.close(fig)
    return dict(captures=evidence,scope='Same recipe, seed posture, and workspace; combined stiffness, damping, and outer-loop gain change. Durations differ because placement completes only in the qualified retry.')


def plot_gripper_closure(before,after,destination):
    fig,axes=plt.subplots(1,2,figsize=(12,4.5));evidence=[]
    for root,label,color in [(before,'30 Nm gripper limit','#bd4d3a'),(after,'1 Nm gripper limit','#16876d')]:
        rows=[r for r in read(root/'raw/diagnostics.json')['frames'] if r['phase']=='close']
        times=np.array([r['physics_time_s'] for r in rows]);times-=times[0]
        xy=np.array([r['target_usd_world'] for r in rows])[:,:2,3]
        distance=np.linalg.norm(xy-xy[0],axis=1)
        impulses=np.array([sum(e['impulse_norm_sum_Ns'] for e in r['validation_contact_events'] if any('/gripper/' in a for a in e['actors'])) for r in rows])
        axes[0].plot(times,distance*1000,label=label,color=color)
        axes[1].plot(times,impulses,label=label,color=color)
        evidence.append(dict(source=str(root),closing_frames=len(rows),maximum_horizontal_displacement_m=float(distance.max()),maximum_frame_finger_contact_impulse_Ns=float(impulses.max())))
    axes[0].set(ylabel='Object XY displacement from closure start (mm)',title='Reject ejection before the carry begins')
    axes[1].set(ylabel='Summed finger/target impulse per frame (N·s)',title='Measured contact during closure')
    for ax in axes:ax.set_xlabel('Time in closure phase (s)');ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.tight_layout();fig.savefig(destination,dpi=140);plt.close(fig)
    return dict(captures=evidence,scope='Same cylinder recipe, seed, grasp geometry, arm settings and friction; only the configured gripper torque limit changes. Complete physical acceptance is checked separately.')


def prepare(runs,output,baseline=None):
    report=audit(runs)
    output.mkdir(parents=True,exist_ok=False);media=output/'media';media.mkdir();evidence=output/'evidence';evidence.mkdir()
    (evidence/'coverage.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    accepted=list({(a['parent_group_id'],a['episode_id']):a for a in report['attempt_details'] if a['accepted']}.values())
    visibility=plot_visibility(accepted,media/'visibility_balance.png')
    (evidence/'visibility_balance.json').write_text(json.dumps(dict(groups=visibility,
        definition='Visible object pixels divided by the amodal reference area; mean fractions weight each selected sequence equally.'),indent=2)+'\n')
    sources=[];objects={'box':{},'cylinder':{}};video_links=[]
    for a in accepted:
        root=Path(a['source']);identifier=a['episode_id'];f=a['factors']
        for src,dest in [('sample/review.mp4',media/(identifier+'.mp4')),
                         ('sample/validation/geometry_overlay.mp4',media/(identifier+'_overlay.mp4')),
                         ('status.json',evidence/(identifier+'_status.json')),
                         ('sample/validation/expansion_acceptance.json',evidence/(identifier+'_acceptance.json')),
                         ('raw/task_behavior.json',evidence/(identifier+'_behavior.json'))]:
            shutil.copy2(root/src,dest);sources.append(dict(source=str(root/src),destination=str(dest.relative_to(output)),sha256=sha(dest)))
        video_links.append(f"| {f['robot']} | {f['object']} | {f['context']} | {f['scenario']} | {f['motion']} | [RGB](media/{identifier}.mp4) / [overlay](media/{identifier}_overlay.mp4) |")
        if f['robot']=='omy' and f['object'] in objects:objects[f['object']][(f['context'],f['scenario'])]=a

    for obj,cells in objects.items():
        if not cells:continue
        fig,axes=plt.subplots(3,3,figsize=(15,11))
        for i,context in enumerate(CONTEXTS):
            for j,scenario in enumerate(SCENARIOS):
                ax=axes[i,j];a=cells.get((context,scenario));ax.axis('off')
                if a:
                    root=Path(a['source']);rows=[json.loads(s) for s in (root/'sample/frames.jsonl').read_text().splitlines()]
                    carry=[k for k,r in enumerate(rows) if r['task_phase']=='carry']
                    index=carry[len(carry)//2] if carry else len(rows)//3
                    ax.imshow(Image.open(root/'sample/rgb'/f'{index:06d}.png'))
                    ax.set_title(f'{context} | {scenario}\n{a["factors"]["motion"]}',fontsize=10)
                else:ax.text(.5,.5,f'{context}\n{scenario}\nNo accepted sample',ha='center')
        prefix='' if obj=='box' else obj+'_'
        fig.tight_layout();fig.savefig(media/(prefix+'contexts_conditions.png'),dpi=120);plt.close(fig)

    fig,axes=plt.subplots(1,3,figsize=(14,4))
    for ax,factor in zip(axes,('context','motion','scenario')):
        values=report['coverage'][factor];x=np.arange(len(values))
        for offset,key,color in [(-.24,'planned','#d4d7de'),(0,'attempted','#73a6c2'),(.24,'accepted','#16876d')]:
            ax.bar(x+offset,[r[key] for r in values],width=.24,label=key,color=color)
        ax.set_xticks(x,[r['values'][factor].replace('_','\n') for r in values],fontsize=9);ax.set_ylabel('Captures');ax.legend(fontsize=8)
    fig.suptitle('Plan coverage versus observed acceptance (development captures)');fig.tight_layout();fig.savefig(media/'coverage.png',dpi=140);plt.close(fig)

    baseline_rows=audit([baseline])['attempt_details'] if baseline else []
    for obj in objects:
        curves=[a for a in accepted+baseline_rows if a['accepted'] and a['factors']['robot']=='omy' and a['factors']['object']==obj and a['factors']['scenario']=='grasp_transport']
        if not curves:continue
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
        axes[1].set(xlabel='Carry time (s)',ylabel='Accumulated 3D path (mm)',title='Path length versus time')
        axes[2].set(xlabel='Carry time (s)',ylabel='Sampled speed (mm/s)',title='Measured object speed')
        for ax in axes:ax.legend(fontsize=8);ax.grid(alpha=.2)
        prefix='' if obj=='box' else obj+'_'
        fig.tight_layout();fig.savefig(media/(prefix+'measured_motion.png'),dpi=140);plt.close(fig)

    for obj,scenario in ((obj,s) for obj in objects for s in SCENARIOS):
        cells=objects[obj];clips=[cells[(c,scenario)] for c in CONTEXTS if (c,scenario) in cells]
        if not clips:continue
        cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-v','error']
        for a in clips:cmd+=['-i',str(media/(a['episode_id']+'.mp4'))]
        duration=max(a['measured']['duration_s'] for a in clips)
        graph=[]
        for i,a in enumerate(clips):
            graph.append(f'[{i}:v]fps=4,scale=320:240,tpad=stop_mode=clone:stop_duration={duration}[v{i}]')
        stack=f'hstack=inputs={len(clips)},' if len(clips)>1 else ''
        graph.append(''.join(f'[v{i}]' for i in range(len(clips)))+stack+f'trim=duration={duration},split[a][b]')
        graph.append('[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=5[out]')
        prefix='' if obj=='box' else obj+'_'
        subprocess.run(cmd+['-filter_complex',';'.join(graph),'-map','[out]','-loop','0',str(media/(prefix+scenario+'.gif'))],check=True)
    (evidence/'media_sources.json').write_text(json.dumps(dict(files=sources,
        note='Original RGB videos and validation overlays copied byte-for-byte. Static panels use original RGB. GIFs are 4 fps previews, ordered workbench/desk/shelf where accepted; shorter clips freeze at their final frame.'),indent=2)+'\n')
    (output/'MEDIA.md').write_text('# Accepted sample media\n\nMachine-readable factors accompany each sample. This index supplies media links; the scenario rationale is explained at pipeline level in [DIVERSITY.md](../DIVERSITY.md).\n\n| Robot | Object | Context | Condition | Motion | Video |\n| --- | --- | --- | --- | --- | --- |\n'+'\n'.join(video_links)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('runs',type=Path,nargs='+');p.add_argument('--output',type=Path,required=True);p.add_argument('--baseline',type=Path)
    a=p.parse_args();r=prepare(a.runs,a.output,a.baseline)
    print(json.dumps({k:r[k] for k in ('attempts','accepted_unique_captures','accepted_physical_recipe_groups','selected_frames')},indent=2))
