"""Reject missing collision coverage or force-bearing robot self-contact."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from data_generation.collision import audit_self_contacts

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);a=p.parse_args()
    report=audit_self_contacts(json.loads((a.raw/'diagnostics.json').read_text()))
    (a.raw/'self_collision_audit.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('contract','failures')},indent=2))
    raise SystemExit(0 if report['passed'] else 1)
