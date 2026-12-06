import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(ROOT/'scripts'))
from data_generation.collision import audit_self_contacts
from data_generation.adapters import placement_offset,bounded_interval,OmyAdapter,FrankaPandaAdapter
from data_generation.plan import build_plan
from data_generation.evaluation import reserve_families
from queue_generation_completion import verify_selection,verify_pending_revision
import tempfile
from data_generation.control import staged_grasp_target
import numpy as np


class CollisionTests(unittest.TestCase):
    def source(self):
        return {'physics_metadata':{'self_collision_contract':{'requested':True,'articulations':[{'enabled':True}],
            'shapes':[{'enabled':True}],'explicit_filtered_pairs':[]}},'frames':[{'validation_self_contact_events':[]}]}
    def event(self,sep=0,impulse=0):
        return dict(actors=['/World/Robot/a','/World/Robot/b'],point_count=1,minimum_separation_m=sep,impulse_norm_sum_Ns=impulse)
    def test_absence_of_events_requires_enabled_coverage(self):
        data=self.source();self.assertTrue(audit_self_contacts(data)['passed'])
        data['physics_metadata']['self_collision_contract']['articulations'][0]['enabled']=False
        self.assertFalse(audit_self_contacts(data)['passed'])
        self.assertFalse(audit_self_contacts({'frames':[]})['passed'])
    def test_missing_frame_observation_rejected(self):
        data=self.source();data['frames'].append({});self.assertFalse(audit_self_contacts(data)['passed'])
    def test_impulse_and_penetration_are_independent_failure_modes(self):
        for event in (self.event(-.002,0),self.event(0,.001)):
            data=self.source();data['frames'][0]['validation_self_contact_events']=[event]
            self.assertFalse(audit_self_contacts(data)['passed'])
    def test_speculative_zero_impulse_contact_is_not_force_bearing(self):
        data=self.source();data['frames'][0]['validation_self_contact_events']=[self.event(.0005,0)]
        self.assertTrue(audit_self_contacts(data)['passed'])
    def test_invalid_contact_records_and_unreviewed_filtering_fail(self):
        for event in (self.event(float('nan'),0),self.event(0,-1),dict(self.event(),actors=['/World/Target','/World/Robot/a'])):
            data=self.source();data['frames'][0]['validation_self_contact_events']=[event]
            self.assertFalse(audit_self_contacts(data)['passed'])
        data=self.source();data['physics_metadata']['self_collision_contract']['explicit_filtered_pairs']=[{}]
        self.assertFalse(audit_self_contacts(data)['passed'])


class CompletionPlanningTests(unittest.TestCase):
    def test_pending_retry_cannot_rewrite_accepted_recipe_or_protocol(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);protocol=root/'protocol.json';cfg=root/'config.json';cfg.write_text('{"setting":1}')
            retry=root/'retry.json';retry.write_text('{"setting":2}')
            jobs=[dict(episode=str(i),plan='plan.json',capture_config=str(cfg)) for i in range(2)]
            run=root/'case_01_attempt_01';run.mkdir();(run/'summary.json').write_text('{"accepted":1}');(run/'capture_config.json').write_text(cfg.read_text())
            inputs={str(protocol):'fixed',str(ROOT/'plan.json'):'fixed'}
            revised=copy.deepcopy(jobs);revised[1]['capture_config']=str(retry)
            verify_pending_revision(root,jobs,revised,inputs,inputs,protocol)
            revised[0]['capture_config']=str(retry)
            with self.assertRaisesRegex(ValueError,'already accepted'):verify_pending_revision(root,jobs,revised,inputs,inputs,protocol)
            with self.assertRaisesRegex(ValueError,'frozen protocol'):verify_pending_revision(root,jobs,jobs,inputs,{**inputs,str(protocol):'changed'},protocol)
    def test_staged_approach_aligns_before_lowering(self):
        grasp=np.array([.243,-.179,1.075]);offset=[-.08,0];clearance=.08
        for t in np.linspace(0,1,101):
            target=staged_grasp_target(grasp,offset,clearance,t)
            if t<=.5:self.assertAlmostEqual(target[2],grasp[2]+clearance)
            if t>=.5:np.testing.assert_allclose(target[:2],grasp[:2])
            self.assertGreaterEqual(target[2],grasp[2])
        np.testing.assert_allclose(staged_grasp_target(grasp,offset,clearance,1),grasp)
        for value in (0,-.1,float('nan')):
            with self.assertRaises(ValueError):staged_grasp_target(grasp,offset,value,.3)
    def test_occlusion_gripper_target_has_explicit_native_bounds(self):
        cfg=json.loads((ROOT/'configs/generation/franka_capture.json').read_text())
        episode=build_plan(json.loads((ROOT/'configs/generation/franka_growth_20261204.json').read_text()))['episodes'][0]
        for value in (0,-.001,.041,float('nan'),True):
            with self.assertRaises(ValueError):FrankaPandaAdapter(dict(cfg,occlusion_finger_opening_m=value)).validate_episode(episode)
        command=FrankaPandaAdapter(cfg).capture_command(episode,Path('/tmp/capture'),Path('/tmp/lights.json'))
        self.assertEqual(float(command[command.index('--occlusion-finger-opening')+1]),.005)
        self.assertEqual(int(command[command.index('--retreat-tail-frames')+1]),90)
        for tail in (59,60.5,True):
            with self.assertRaises(ValueError):FrankaPandaAdapter(dict(cfg,retreat_tail_frames=tail)).validate_episode(episode)
        command=FrankaPandaAdapter(dict(cfg,retreat_tail_frames=60)).capture_command(episode,Path('/tmp/capture'),Path('/tmp/lights.json'))
        self.assertEqual(int(command[command.index('--retreat-tail-frames')+1]),60)
    def test_capture_queue_rejects_protocol_drift_before_gpu_work(self):
        jobs=json.loads((ROOT/'configs/generation/completion_jobs_20261205.json').read_text())
        protocol=json.loads((ROOT/'configs/generation/completion_protocol_20261205.json').read_text())
        verify_selection(jobs,protocol)
        with self.assertRaisesRegex(ValueError,'Selection differs'):verify_selection(jobs[:-1],protocol)
        changed=copy.deepcopy(protocol);changed['episodes'][0]['split']='validation'
        with self.assertRaisesRegex(ValueError,'Selection differs'):verify_selection(jobs,changed)
        changed=copy.deepcopy(protocol);changed['historical_index_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'Historical allocation'):verify_selection(jobs,changed)
    def test_reserved_families_cannot_overlap_train_or_variant_splits(self):
        cfg=json.loads((ROOT/'configs/generation/franka_growth_20261204.json').read_text())
        cfg.update(role='evaluation',split='validation',motions=['pause_reverse'])
        episode=build_plan(cfg)['episodes'][0]
        history={'samples':[{'split':'train','factors':{'robot':'franka_panda','object':'box','motion':'compact'}}]}
        self.assertTrue(reserve_families(history,[episode])['passed'])
        history['samples'][0]['factors']['motion']='pause_reverse'
        with self.assertRaises(ValueError):reserve_families(history,[episode])
        history['samples']=[];bad=copy.deepcopy(episode);bad['variants'][1]['split']='train'
        with self.assertRaises(ValueError):reserve_families(history,[bad])
    def test_existing_reservation_cannot_be_used_by_later_training(self):
        cfg=json.loads((ROOT/'configs/generation/franka_growth_20261204.json').read_text())
        episode=build_plan(cfg)['episodes'][0]
        for split in ('validation','test'):
            history={'samples':[{'split':split,'factors':{'robot':episode['robot'],'object':episode['object'],'motion':episode['design']['motion']}}]}
            with self.assertRaisesRegex(ValueError,'historical reserved'):reserve_families(history,[episode])
    def test_reserved_role_is_explicit_and_derivatives_inherit_it(self):
        cfg=json.loads((ROOT/'configs/generation/franka_growth_20261204.json').read_text())
        cfg.update(role='evaluation',split='validation');plan=build_plan(cfg)
        self.assertTrue(all(e['role']=='evaluation' and e['split']=='validation' and all(v['split']=='validation' for v in e['variants']) for e in plan['episodes']))
        for role,split in [('development','validation'),('evaluation','train'),('evaluation','test')]:
            with self.assertRaises(ValueError):build_plan(dict(cfg,role=role,split=split))
    def test_physical_offsets_are_explicit_and_finite(self):
        self.assertEqual(placement_offset({},2),(.006,-.004))
        cfg={'repeat_target_offsets_m':[[0,0],[.02,-.015]]};self.assertEqual(placement_offset(cfg,1),(.02,-.015))
        for invalid in ([],[[0,float('nan')]],[[0,True]],[[0]],'bad'):
            with self.assertRaises(ValueError):placement_offset({'repeat_target_offsets_m':invalid},0)
        with self.assertRaises(ValueError):placement_offset(cfg,2)
    def test_duration_policy_preserves_task_and_recovery(self):
        rows=[{'phase':'approach'} for _ in range(60)]+[{'phase':'descend'} for _ in range(90)]+[{'phase':'carry'} for _ in range(630)]+[{'phase':'retreat'} for _ in range(150)]
        self.assertEqual(bounded_interval({'maximum_clip_frames':900},0,930,rows,'grasp_transport'),(30,930))
        self.assertEqual(bounded_interval({},0,930,rows,'grasp_transport'),(0,930))
        for limit in (899,800):
            with self.assertRaises(ValueError):bounded_interval({'maximum_clip_frames':limit},0,930,rows,'grasp_transport')
        with self.assertRaises(ValueError):bounded_interval({'maximum_clip_frames':900},0,930,rows,'release_retreat')
    def test_both_adapters_pass_collision_request_and_offsets(self):
        for robot,cls,filename in [('omy',OmyAdapter,'omy_diversity_capture.json'),('franka_panda',FrankaPandaAdapter,'franka_capture.json')]:
            cfg=json.loads((ROOT/'configs/generation'/filename).read_text());cfg.update(enable_self_collisions=True,repeat_target_offsets_m=[[0,0],[.02,-.015]])
            episode={'robot':robot,'object':'box','repeat':1,'scenario':'grasp_transport','physics_seed':123,'variants':[{'appearance_seed':456}]}
            command=cls(cfg).capture_command(episode,Path('/tmp/capture'),Path('/tmp/lights.json'))
            self.assertIn('--enable-self-collisions',command)
            key='--target-x' if robot=='omy' else '--target-xy'
            self.assertAlmostEqual(float(command[command.index(key)+1]),.242 if robot=='omy' else .47)


if __name__=='__main__':unittest.main()
