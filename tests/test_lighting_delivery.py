import copy,hashlib,json,sys,tempfile,unittest
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from data_generation.lighting_delivery import photometry,temporal_checks,qualify,sha
POLICY=ROOT/'configs/generation/lighting_acceptance.json'

class LightingQualityTests(unittest.TestCase):
    def setUp(self):self.policy=json.loads(POLICY.read_text());self.base=np.full((8,8,3),100,dtype=np.uint8);self.mask=np.ones((8,8),bool)
    def test_valid_change_and_unchanged_images_are_distinguished(self):
        m=photometry(self.base//2,self.base,self.mask,self.policy);self.assertTrue(m['passed']);self.assertTrue(temporal_checks([m,m],self.policy)['passed'])
        identical=photometry(self.base,self.base,self.mask,self.policy);self.assertFalse(temporal_checks([identical],self.policy)['passed'])
    def test_black_and_white_frames_rejected(self):
        for value in (0,255):self.assertFalse(photometry(np.full_like(self.base,value),self.base,self.mask,self.policy)['passed'])
    def test_visible_dark_target_rejected_but_occluded_target_not_invented(self):
        rgb=self.base.copy();rgb[:4]=0;mask=np.zeros((8,8),bool);mask[:4]=True
        self.assertFalse(photometry(rgb,self.base,mask,self.policy)['passed'])
        self.assertTrue(photometry(rgb,self.base,np.zeros_like(mask),self.policy)['passed'])
    def test_temporal_flicker_rejected_relative_to_parent(self):
        frames=[photometry(np.full_like(self.base,v),self.base,self.mask,self.policy) for v in (60,170,60)]
        self.assertFalse(temporal_checks(frames,self.policy)['passed'])
    def test_malformed_image_and_empty_episode_rejected(self):
        with self.assertRaises(ValueError):photometry(self.base.astype(float),self.base,self.mask,self.policy)
        self.assertFalse(temporal_checks([],self.policy)['passed'])

class ReplayIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.parent=self.root/'parent';self.replay=self.root/'replay';self.sample=self.parent/'sample'
        for root in (self.sample,self.replay):
            for folder in ('rgb','depth','masks'):(root/folder).mkdir(parents=True)
        (self.parent/'raw').mkdir();(self.sample/'validation').mkdir()
        self.write(self.parent/'status.json',{'accepted':True,'episode_id':'e'})
        self.variant=dict(kind='state_replay',parent_group_id='g',split='train',lighting={'name':'weak_diffuse','lights':[]},variant_id='e_01')
        self.episode=dict(episode_id='e',parent_group_id='g',split='train',role='development',variants=[{},self.variant])
        self.write(self.parent/'episode.json',self.episode);self.write(self.sample/'manifest.json',{'frame_count':2,'image':{'height':8,'width':8}});self.write(self.parent/'raw/diagnostics.json',{})
        for p,key in [('delivery_audit.json','passed'),('sample/validation/acceptance.json','technical_pass'),('sample/validation/expansion_acceptance.json','passed')]:self.write(self.parent/p,{key:True})
        rows=[];records=[]
        for i in range(2):
            stem=f'{i:06d}.png';rows.append(dict(frame_id=f'{i:06d}',parent_frame_id=i+3,timestamp_s=(i+3)/30))
            records.append(dict(frame_id=f'{i:06d}',source_frame=i+3,timestamp_s=(i+3)/30,pose_max_abs_error=0,geometry_passed=True))
            for root,value in ((self.sample,100),(self.replay,60)):
                Image.fromarray(np.full((8,8,3),value,dtype=np.uint8)).save(root/'rgb'/stem)
                Image.fromarray(np.full((8,8),1000,dtype=np.uint16)).save(root/'depth'/stem)
                Image.fromarray(np.full((8,8),255,dtype=np.uint8)).save(root/'masks'/stem)
        (self.sample/'frames.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows));self.write(self.replay/'lighting_config.json',self.variant['lighting']);(self.replay/'replay_snapshot.py').write_text('# renderer snapshot')
        self.report=dict(schema_version=2,geometry_consistency_passed=True,physics_resimulated=False,parent_manifest_sha256=sha(self.sample/'manifest.json'),parent_episode_sha256=sha(self.parent/'episode.json'),source_diagnostics_sha256=sha(self.parent/'raw/diagnostics.json'),replay_script_sha256=sha(self.replay/'replay_snapshot.py'),variant=self.variant,episode_id='e',parent_group_id='g',split='train',frames=records)
        (self.parent/'raw/capture_scene.usda').write_text('scene');(self.sample/'validation/capture_scene.usda').write_text('scene')
        self.report['parent_scene_sha256']=sha(self.parent/'raw/capture_scene.usda')
        self.report['lighting']={'name':'weak_diffuse','config_sha256':hashlib.sha256(json.dumps(self.variant['lighting'],sort_keys=True).encode()).hexdigest(),'constant_within_episode':True}
        self.write(self.replay/'replay_report.json',self.report)
    def write(self,p,d):p.write_text(json.dumps(d))
    def test_complete_replay_qualifies_and_records_payload(self):
        r=qualify(self.parent,self.replay,POLICY);self.assertTrue(r['passed']);self.assertEqual(r['independent_episode_increment'],0);self.assertEqual(len(r['replay_payload_sha256']),6)
    def test_missing_extra_and_changed_mask_rejected(self):
        Image.fromarray(np.zeros((8,8),dtype=np.uint8)).save(self.replay/'masks/000000.png')
        with self.assertRaisesRegex(ValueError,'geometry masks'):qualify(self.parent,self.replay,POLICY)
    def test_changed_depth_rejected(self):
        Image.fromarray(np.full((8,8),1020,dtype=np.uint16)).save(self.replay/'depth/000000.png')
        with self.assertRaisesRegex(ValueError,'depth geometry'):qualify(self.parent,self.replay,POLICY)
    def test_changed_parent_rejected(self):
        self.write(self.parent/'episode.json',{**self.episode,'split':'test'})
        with self.assertRaisesRegex(ValueError,'lineage'):qualify(self.parent,self.replay,POLICY)
    def test_wrong_frame_identity_rejected(self):
        self.report['frames'][0]['source_frame']=999;self.write(self.replay/'replay_report.json',self.report)
        with self.assertRaisesRegex(ValueError,'state/frame'):qualify(self.parent,self.replay,POLICY)
    def test_unaccepted_parent_rejected(self):
        self.write(self.parent/'status.json',{'accepted':False,'episode_id':'e'})
        with self.assertRaisesRegex(ValueError,'not accepted'):qualify(self.parent,self.replay,POLICY)
    def test_unplanned_variant_rejected(self):
        self.report['variant']=copy.deepcopy(self.variant);self.report['variant']['lighting']['name']='unplanned';self.write(self.replay/'replay_report.json',self.report)
        with self.assertRaisesRegex(ValueError,'identity'):qualify(self.parent,self.replay,POLICY)
    def test_scene_tampering_rejected(self):
        (self.parent/'raw/capture_scene.usda').write_text('changed')
        with self.assertRaisesRegex(ValueError,'scene changed'):qualify(self.parent,self.replay,POLICY)
    def test_applied_light_mismatch_rejected(self):
        self.report['lighting']['constant_within_episode']=False;self.write(self.replay/'replay_report.json',self.report)
        with self.assertRaisesRegex(ValueError,'lighting evidence'):qualify(self.parent,self.replay,POLICY)
    def test_generator_tampering_rejected(self):
        (self.replay/'replay_snapshot.py').write_text('changed')
        with self.assertRaisesRegex(ValueError,'snapshot'):qualify(self.parent,self.replay,POLICY)

if __name__=='__main__':unittest.main()
