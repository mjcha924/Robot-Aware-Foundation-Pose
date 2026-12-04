import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from package_lighting_release import collection_index
from package_generation_release import sha

class LightingGridTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'outputs');self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.baseline=self.root/'baseline.json';self.parent=dict(sequence_id='p',path='outputs/parent',frames=2,factors={'robot':'omy','object':'box','scenario':'partial_occlusion'},parent_group_id='g',conservative_motion_family='omy/box/compact',split='train',role='development')
        self.write(self.baseline,{'samples':[self.parent]});targets=[];self.samples=[]
        for light in ['weak_diffuse','side']:
            name='p__lighting_'+light;targets.append(dict(sequence_id=name,parent_sequence_id='p',lighting=light));sample=self.root/'dataset'/name;(sample/'validation').mkdir(parents=True)
            self.write(sample/'manifest.json',dict(sequence_id=name,omy_tracking={'accepted':True}));self.write(sample/'validation/lighting_delivery.json',{'passed':True})
            self.write(sample/'delivery_checksums.json',{str(p.relative_to(sample)):sha(p) for p in sample.rglob('*') if p.is_file()})
            self.samples.append(dict(sequence_id=name,passed=True,frames=2,parent_sequence_id='p',parent_group_id='g',split='train',role='development',lighting=light))
        self.write(self.root/'plan.json',dict(collection_sha256=sha(self.baseline),parent_sequences=1,lighting=['weak_diffuse','side'],targets=targets))
        self.write(self.root/'dataset/cohort.json',{'passed':True,'samples':self.samples})
    def write(self,p,d):p.write_text(json.dumps(d))
    def test_complete_grid_counts_views_without_adding_physics(self):
        r=collection_index(self.root,self.baseline,'test');self.assertTrue(r['complete']);self.assertEqual(r['sequence_variants'],3);self.assertEqual(r['physical_sequences'],1);self.assertEqual(r['observation_frame_views'],6);self.assertEqual(r['independent_physical_increment'],0)
    def test_missing_derivative_is_not_complete(self):
        self.write(self.root/'dataset/cohort.json',{'passed':True,'samples':self.samples[:1]})
        with self.assertRaisesRegex(ValueError,'incomplete'):collection_index(self.root,self.baseline,'test')
    def test_split_change_is_rejected(self):
        self.samples[0]['split']='test';self.write(self.root/'dataset/cohort.json',{'passed':True,'samples':self.samples})
        with self.assertRaisesRegex(ValueError,'lineage'):collection_index(self.root,self.baseline,'test')
    def test_sealed_file_change_is_rejected(self):
        self.write(self.root/'dataset/p__lighting_side/manifest.json',{'tampered':True})
        with self.assertRaisesRegex(ValueError,'hash mismatch'):collection_index(self.root,self.baseline,'test')
    def test_extra_payload_cannot_hide_outside_seal(self):
        (self.root/'dataset/p__lighting_side/extra.bin').write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError,'inventory'):collection_index(self.root,self.baseline,'test')
    def test_nested_checksum_file_cannot_hide_outside_seal(self):
        self.write(self.root/'dataset/p__lighting_side/validation/delivery_checksums.json',{})
        with self.assertRaisesRegex(ValueError,'inventory'):collection_index(self.root,self.baseline,'test')
    def test_parent_or_role_change_is_rejected(self):
        for key,value in [('parent_sequence_id','other-parent'),('role','evaluation')]:
            with self.subTest(key=key):
                original=self.samples[0][key];self.samples[0][key]=value
                self.write(self.root/'dataset/cohort.json',{'passed':True,'samples':self.samples})
                with self.assertRaisesRegex(ValueError,'lineage'):collection_index(self.root,self.baseline,'test')
                self.samples[0][key]=original
    def test_baseline_index_change_rejected(self):
        self.write(self.baseline,{'samples':[]})
        with self.assertRaisesRegex(ValueError,'mismatched'):collection_index(self.root,self.baseline,'test')

if __name__=='__main__':unittest.main()
