"""Retry unaccepted full-occlusion slots using measured temporal visibility.

Every attempt uses a fresh directory. Timing proposals never imply acceptance.
"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import time

from audit_omy_expansion_cohort import audit
from audit_omy_recovery_window import summarize

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--attempts',type=int,default=3)
args=p.parse_args()
config=json.loads(Path('configs/omy_tracking/expansion_90_20261129.json').read_text())
root=Path(config['output_root']);args.output.mkdir(exist_ok=False)
results=[]
for slot in config['runs']:
    if slot['scenario']!='full_occlusion':continue
    sid=slot['run_id']
    for attempt in range(args.attempts):
        if sid in audit(config,root)['accepted']:break
        candidates=[]
        for path in root.rglob('manifest.json'):
            if path.parent.name!=sid:continue
            geometry=path.parent/'validation/geometry_replay.json'
            if geometry.exists():candidates.append((path.stat().st_mtime,path,geometry))
        if not candidates:
            results.append({'run_id':sid,'status':'no_measured_capture_requires_scene_qualification'})
            break
        _,manifest_path,geometry_path=max(candidates)
        manifest=json.loads(manifest_path.read_text())
        visibility=summarize(json.loads(geometry_path.read_text())['frames'])
        old_cycle=manifest['omy_tracking']['generation_arguments']['occlusion_cycle_frames']
        old_amplitude=manifest['omy_tracking']['generation_arguments']['occlusion_amplitude']
        measured=visibility['longest_full_occlusion_s']
        low,high=slot['occlusion_duration_stratum_s'];target=(low+high)/2
        factor=min(1.75,max(.6,math.sqrt(target/measured))) if measured else 1.5
        cycle=old_cycle if low<=measured<=high else min(600,max(40,round(old_cycle*factor)))
        amplitude=old_amplitude
        if visibility['final_clear_duration_s']<2:
            amplitude=math.copysign(min(.24,max(.12,abs(old_amplitude)*1.35)),old_amplitude)
        needs_preroll=manifest['omy_tracking']['parent_interval'][0]>=300
        if cycle==old_cycle and amplitude==old_amplitude and not needs_preroll:
            results.append({'run_id':sid,'status':'timing_already_in_range_or_at_limit_requires_other_fix','cycle_frames':cycle,'measured_duration_s':measured})
            break
        destination=args.output/(sid+f'_attempt_{attempt:02d}')
        row={'run_id':sid,'attempt':attempt,'previous_sample':str(manifest_path.parent),
             'previous_cycle_frames':old_cycle,'measured_duration_s':measured,
             'target_duration_s':target,'proposed_cycle_frames':cycle,
             'previous_amplitude_m':old_amplitude,'proposed_amplitude_m':amplitude,
             'previous_final_clear_s':visibility['final_clear_duration_s'],'status':'running'}
        results.append(row)
        (args.output/'retry_progress.json').write_text(json.dumps(results,indent=2))
        command=['python3','scripts/run_omy_expansion_full_batch.py','--output',str(destination),
                 '--run-id',sid,'--cycle-frames',str(cycle),'--sweep-amplitude',str(amplitude)]
        started=time.monotonic()
        with (args.output/(sid+f'_attempt_{attempt:02d}.log')).open('x') as log:
            result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,timeout=1800)
        row.update(exit_code=result.returncode,wall_seconds=time.monotonic()-started,
                   status='accepted' if sid in audit(config,root)['accepted'] else 'rejected')
        (args.output/'retry_progress.json').write_text(json.dumps(results,indent=2))
        print(json.dumps(row),flush=True)
(args.output/'retry_progress.json').write_text(json.dumps(results,indent=2))
