"""CPU delivery audit monitor; only completed production samples are eligible."""
import argparse,json,time
from pathlib import Path
from audit_omy_expansion_delivery import audit
from audit_omy_expansion_cohort import audit as inventory_audit

p=argparse.ArgumentParser(description=__doc__);p.add_argument('--once',action='store_true');a=p.parse_args()
config=json.loads(Path('configs/omy_tracking/expansion_90_20261129.json').read_text());root=Path(config['output_root']);out=root/'delivery_audits';out.mkdir(exist_ok=True)
while True:
    inventory=inventory_audit(config,root)
    for sid,entry in inventory['accepted'].items():
        report_path=out/(sid+'.json')
        if report_path.exists():continue
        sample=Path(entry['path'])
        # The acceptance report precedes video generation. Only a terminal success
        # in the producing batch status proves media writers have finished.
        status_path=sample.parent/'status.json'
        if not status_path.exists():continue
        try:status=json.loads(status_path.read_text())
        except json.JSONDecodeError:continue
        if not any(r.get('sample')==str(sample) and r.get('status')=='technical_checks_completed' for r in status):continue
        try:report=audit(sample)
        except Exception as error:report={'passed':False,'error':str(error)}
        report.update(sample=str(sample),manifest_sha256=entry['manifest_sha256'])
        with report_path.open('x') as f:json.dump(report,f,indent=2)
        print(json.dumps({'sample':sid,'delivery_audit_passed':report['passed']}),flush=True)
    reports=[json.loads(p.read_text()) for p in out.glob('*.json')]
    progress={k:v for k,v in inventory.items() if k not in ['accepted','missing_slots']}
    progress.update(delivery_audits_passed=sum(r['passed'] for r in reports),delivery_audits_failed=sum(not r['passed'] for r in reports),updated_unix=time.time())
    temp=root/'progress.tmp';temp.write_text(json.dumps(progress,indent=2));temp.replace(root/'progress.json')
    if a.once or inventory['complete']:break
    time.sleep(15)
