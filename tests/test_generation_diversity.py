import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from data_generation.diversity import MOTIONS,CONTEXTS,design_spec,validate_design,displacement,sweep_coverage,apply_context
from data_generation.plan import build_plan
from data_generation.adapters import get_adapter


class DiversityTests(unittest.TestCase):
    def test_manipulation_selection_excludes_preposition_warmup(self):
        from data_generation.adapters import OmyAdapter
        rows=[{'phase':phase} for phase,count in [('preposition',120),('approach',15),('descend',60),('close',75),('lift',75),('carry',210),('place',93),('release',45),('retreat',151)] for _ in range(count)]
        adapter=OmyAdapter({})
        self.assertEqual(adapter.select_interval({'scenario':'grasp_transport','design':{}},rows),(120,len(rows)))
        self.assertEqual(adapter.select_interval({'scenario':'grasp_transport'},rows),(75,len(rows)))

    def test_preposition_bounds_and_invalid_goal(self):
        from data_generation.control import preposition_target
        start=np.zeros(6);goal=np.array([-.84,.13,1.95,-.5,1.57,-.73])
        limits=np.tile([-3.,3.],(6,1))
        points=np.array([preposition_target(start,goal,limits,i,120) for i in range(121)])
        np.testing.assert_allclose(points[0],start);np.testing.assert_allclose(points[-1],goal)
        self.assertLess(np.abs(np.diff(points,axis=0)).max(),.025)
        with self.assertRaises(ValueError):preposition_target(start,goal,limits,1,20)
        with self.assertRaises(ValueError):preposition_target(start,goal,np.tile([-.1,.1],(6,1)),1,120)
        with self.assertRaises(ValueError):preposition_target(start,[float('nan')]*6,limits,1,120)

    def test_saved_cohort_balances_pairs_within_each_object(self):
        from collections import Counter
        plan=build_plan(json.loads((ROOT/'configs/generation/omy_diversity.json').read_text()))
        ids=json.loads((ROOT/'configs/generation/omy_diversity_selection.json').read_text())
        chosen=[e for e in plan['episodes'] if e['episode_id'] in ids]
        self.assertEqual(len(set(ids)),18);self.assertEqual(len(chosen),18)
        for obj in ('box','cylinder'):
            rows=[dict(scenario=e['scenario'],**{k:e['design'][k] for k in ('context','motion')}) for e in chosen if e['object']==obj]
            for left,right in [('context','scenario'),('context','motion'),('scenario','motion')]:
                pairs=Counter((r[left],r[right]) for r in rows)
                self.assertEqual(len(pairs),9);self.assertEqual(set(pairs.values()),{1})

    def test_contexts_share_recipe_groups_but_motions_do_not(self):
        config=json.loads((ROOT/'configs/generation/omy_diversity.json').read_text())
        plan=build_plan(config)
        self.assertEqual(plan['planned_capture_count'],54)
        self.assertEqual(plan['independent_episode_count'],18)
        self.assertEqual(plan,build_plan(config))
        for obj in config['objects']:
            for scenario in config['scenarios']:
                parents=[]
                for motion in MOTIONS:
                    episodes=[e for e in plan['episodes'] if e['object']==obj and e['scenario']==scenario and e['design']['motion']==motion]
                    self.assertEqual(len({e['physics_seed'] for e in episodes}),1)
                    self.assertEqual(len({e['parent_group_id'] for e in episodes}),1)
                    self.assertEqual(len({e['variants'][0]['appearance_seed'] for e in episodes}),3)
                    parents.append(episodes[0]['parent_group_id'])
                self.assertEqual(len(set(parents)),3)
        for key,value in [('contexts',[]),('motions',['unknown']),('version',3),('split','test')]:
            bad=copy.deepcopy(config);bad[key]=value
            with self.assertRaises(ValueError):build_plan(bad)

    def test_paths_have_distinct_range_arc_and_actual_reversal(self):
        paths={}
        for motion in MOTIONS:
            spec=design_spec('workbench',motion)
            path=np.array([displacement(t,spec)[0] for t in np.linspace(0,1,401)])
            np.testing.assert_allclose(path[0],[0,0],atol=1e-12)
            np.testing.assert_allclose(path[-1],spec['parameters']['carry_xy_m'],atol=1e-12)
            paths[motion]=path
        length=lambda path:np.linalg.norm(np.diff(path,axis=0),axis=1).sum()
        self.assertGreater(length(paths['wide_arc']),2*length(paths['compact']))
        self.assertGreater(length(paths['pause_reverse']),1.5*np.linalg.norm(paths['pause_reverse'][-1]))
        spec=design_spec('desk','pause_reverse')
        self.assertEqual(displacement(.36,spec),displacement(.49,spec))
        self.assertLess(displacement(.65,spec)[1],displacement(.5,spec)[1])
        spec['parameters']['lift_m']=10
        with self.assertRaises(ValueError):validate_design(spec)

    def test_occlusion_profiles_end_clear_and_include_recovery(self):
        for motion in MOTIONS:
            spec=design_spec('workbench',motion);cycle=spec['parameters']['occlusion_cycle_frames']
            weights=np.array([sweep_coverage(i/cycle,spec) for i in range(240)])
            self.assertEqual(weights[0],0)
            self.assertEqual(weights.max(),1)
            self.assertTrue(np.all(weights[-60:]==0))
            self.assertTrue(np.all((weights>=0)&(weights<=1)))

    def test_both_adapters_pass_design_and_keep_legacy_opt_in(self):
        for robot,config_path in [('omy','configs/omy_tracking/pilot_capture.json'),('franka_panda','configs/generation/franka_capture.json')]:
            config=json.loads((ROOT/config_path).read_text())
            plan=build_plan(json.loads((ROOT/f'configs/generation/{"omy" if robot=="omy" else "franka"}_diversity.json').read_text()))
            adapter=get_adapter(robot,config);episode=plan['episodes'][0]
            adapter.validate_episode(episode)
            command=adapter.capture_command(episode,Path('/tmp/episode/raw'),Path('/tmp/episode/light.json'))
            self.assertEqual(command[command.index('--design-config')+1],'/tmp/episode/design.json')
            del episode['design']
            self.assertNotIn('--design-config',adapter.capture_command(episode,Path('/tmp/raw'),Path('/tmp/light.json')))

    def test_contexts_preserve_support_geometry_and_use_background_namespace(self):
        try:from pxr import Usd,UsdGeom,Gf,UsdPhysics
        except ImportError:self.skipTest('USD Python not installed')
        for context in CONTEXTS:
            stage=Usd.Stage.CreateInMemory()
            table=UsdGeom.Cube.Define(stage,'/World/PackingTable')
            table.CreateSizeAttr(1.);table.AddTranslateOp().Set(Gf.Vec3d(0,0,.5))
            before=np.array(UsdGeom.XformCache().GetLocalToWorldTransform(table.GetPrim()))
            result=apply_context(stage,design_spec(context,'compact'))
            np.testing.assert_array_equal(before,np.array(UsdGeom.XformCache().GetLocalToWorldTransform(table.GetPrim())))
            self.assertEqual(table.GetSizeAttr().Get(),1.)
            self.assertFalse(result['support_geometry_changed'])
            self.assertEqual(len(result['added_props']),{'workbench':0,'desk':4,'shelf_backdrop':23}[context])
            for prop in result['added_props']:
                self.assertTrue(prop['path'].startswith('/World/Background/'))
                self.assertTrue(stage.GetPrimAtPath(prop['path']).HasAPI(UsdPhysics.CollisionAPI))
            if context!='workbench':
                # Regression for initially placing almost all props outside the
                # fixed OMY camera. Projection is necessary, not proof of visibility.
                eye=np.array([.6,-.6,2.5]);forward=np.array([.1,-.08,1.2])-eye
                forward/=np.linalg.norm(forward);right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right)
                down=np.cross(forward,right);rotation=np.stack([right,down,forward])
                points=np.array([p['position_m'] for p in result['added_props']]);camera=(points-eye)@rotation.T
                uv=733*camera[:,:2]/camera[:,2:]+[320,240]
                visible=(camera[:,2]>0)&(uv[:,0]>=0)&(uv[:,0]<640)&(uv[:,1]>=0)&(uv[:,1]<480)
                self.assertGreaterEqual(int(visible.sum()),int(np.ceil(2*len(points)/3)))


class CoverageTests(unittest.TestCase):
    def test_reordering_a_plan_does_not_create_new_capture_coverage(self):
        from audit_generation_diversity import audit
        config=json.loads((ROOT/'configs/generation/omy_diversity.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            roots=[];hashes=[]
            for i in range(2):
                config['contexts'].reverse();plan=build_plan(config);hashes.append(plan['plan_sha256'])
                root=Path(tmp)/str(i);root.mkdir();roots.append(root)
                (root/'plan.json').write_text(json.dumps(plan))
                episode=next(e for e in plan['episodes'] if e['episode_id']=='omy_box_partial_occlusion_00_compact_workbench')
                path=root/episode['episode_id'];path.mkdir();(path/'episode.json').write_text(json.dumps(episode))
                (path/'status.json').write_text('{"accepted": false}')
            self.assertNotEqual(*hashes)
            result=audit(roots);self.assertEqual(result['planned_captures'],54);self.assertEqual(result['attempts'],2)
            self.assertEqual(sum(r['attempted'] for r in result['coverage']['context']),1)

    def test_reversal_is_distinct_from_endpoint_and_bad_clock_rejected(self):
        from audit_generation_diversity import motion_metrics
        poses=np.repeat(np.eye(4)[None],4,axis=0);poses[:,0,3]=[0,.1,.05,.15]
        result=motion_metrics(poses,[0,1,2,3])
        self.assertAlmostEqual(result['path_m'],.25)
        self.assertAlmostEqual(result['net_m'],.15)
        self.assertAlmostEqual(result['max_backward_excursion_along_net_axis_m'],.05)
        self.assertAlmostEqual(result['max_speed_m_s'],.1)
        self.assertIsNone(motion_metrics([],[]))
        with self.assertRaises(ValueError):motion_metrics(poses,[0,1,1,3])

    def test_failed_and_unattempted_cells_are_not_counted_as_accepted(self):
        from audit_generation_diversity import audit
        plan=build_plan(json.loads((ROOT/'configs/generation/omy_diversity.json').read_text()))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'plan.json').write_text(json.dumps(plan))
            episode=plan['episodes'][0];path=root/episode['episode_id'];path.mkdir()
            (path/'episode.json').write_text(json.dumps(episode))
            (path/'status.json').write_text(json.dumps({'accepted':False,'error':'bad physics'}))
            report=audit([root]);self.assertEqual(report['planned_captures'],54)
            self.assertEqual(report['attempts'],1);self.assertEqual(report['accepted_unique_captures'],0)
            self.assertEqual(sum(r['attempted'] for r in report['coverage']['context']),1)
            (path/'status.json').write_text(json.dumps({'accepted':True}))
            with self.assertRaises(FileNotFoundError):audit([root])


class PlacementTests(unittest.TestCase):
    def test_controller_audit_rejects_a_wrong_reference_point(self):
        from audit_control_jacobian import audit
        inventory={'base_link':'/base','joints':[{'path':'/joint','type':'revolute',
            'relationships':{'physics:body0':['/base'],'physics:body1':['/link']},
            'attributes':{'physics:axis':'Z','physics:localPos0':[0,0,0],'physics:localPos1':[0,0,0],
                          'physics:localRot0':[1,0,0,0],'physics:localRot1':[1,0,0,0]}}]}
        rows=[]
        for i,q in enumerate((0.,.6)):
            rows.append({'frame':i,'T_world_robot_base':np.eye(4).tolist(),'controller_diagnostic':{
                'joint_positions_before_step':[q],'controlled_link_path':'/link','control_offset_local':[.2,0,0],
                'active_joint_names':['joint'],'measured_control_point_before_step_m':[.2*np.cos(q),.2*np.sin(q),0],
                'jacobian_world':[[-.2*np.sin(q)],[.2*np.cos(q)],[0],[0],[0],[1]]}})
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'inventory.json').write_text(json.dumps(inventory))
            data={'joint_names':['joint'],'frames':rows};(root/'diagnostics.json').write_text(json.dumps(data))
            self.assertTrue(audit(root,root/'inventory.json')['passed'])
            rows[0]['controller_diagnostic']['jacobian_world'][0][0]+=.1
            (root/'diagnostics.json').write_text(json.dumps(data))
            self.assertFalse(audit(root,root/'inventory.json')['passed'])

    def test_com_jacobian_shift_uses_point_difference(self):
        from data_generation.control import point_jacobian
        j=np.array([[0],[.1],[0],[0],[0],[1.]])
        result=point_jacobian(j,np.eye(3),[.1,0,0],[.2,0,0])
        np.testing.assert_allclose(result[:,0],[0,.2,0,0,0,1])
        # A prismatic column is unchanged by changing the control point.
        j=np.c_[j,[1.,0,0,0,0,0]]
        np.testing.assert_allclose(point_jacobian(j,np.eye(3),[.1,0,0],[.2,0,0])[:,1],j[:,1])
        with self.assertRaises(ValueError):point_jacobian(j,np.eye(3)*2,[0,0,0],[0,0,0])

    def test_measured_feedback_bounds_accumulated_descent_error(self):
        from data_generation.placement_feedback import feedback_placement_target
        target,supported=feedback_placement_target(1.001,1.,.61,1.04,[],.002)
        self.assertAlmostEqual(target,1.039425);self.assertFalse(supported)
        target,_=feedback_placement_target(.999,1.,.61,1.04,[],.002)
        self.assertGreater(target,1.04)
        with self.assertRaises(ValueError):feedback_placement_target(1.,1.,1.,float('nan'),[],.002)

    def test_lagged_descent_converges_without_command_windup(self):
        from data_generation.placement_feedback import feedback_placement_target
        measured=command=1.2;bottoms=[]
        for _ in range(500):
            bottom=measured-.024;bottoms.append(bottom)
            command,_=feedback_placement_target(bottom,1.,command,measured,[],.002)
            self.assertGreaterEqual(command,measured-.01-1e-12)
            measured+=.1*(command-measured)
        self.assertGreater(min(bottoms),.9998)
        self.assertLess(bottoms[-1],1.00001)

    def test_object_workspace_override_is_opt_in_and_finite(self):
        from data_generation.adapters import OmyAdapter
        config=json.loads((ROOT/'configs/generation/omy_diversity_capture.json').read_text())
        plan=build_plan(json.loads((ROOT/'configs/generation/omy_diversity.json').read_text()))
        e=next(e for e in plan['episodes'] if e['object']=='cylinder' and e['scenario']=='grasp_transport')
        adapter=OmyAdapter(config);cmd=adapter.capture_command(e,Path('out/raw'),Path('light.json'))
        self.assertAlmostEqual(float(cmd[cmd.index('--target-y')+1]),-.208)
        self.assertEqual(float(cmd[cmd.index('--ik-gain')+1]),1.)
        self.assertEqual(float(cmd[cmd.index('--arm-damping')+1]),1.)
        self.assertEqual(float(cmd[cmd.index('--gripper-max-torque')+1]),1.)
        legacy={k:v for k,v in e.items() if k!='design'}
        legacy_command=adapter.capture_command(legacy,Path('out/raw'),Path('light.json'))
        self.assertAlmostEqual(float(legacy_command[legacy_command.index('--target-y')+1]),-.158)
        self.assertNotIn('--ik-gain',legacy_command)
        self.assertNotIn('--start-joints-rad',legacy_command)
        self.assertNotIn('--arm-damping',legacy_command)
        self.assertNotIn('--gripper-max-torque',legacy_command)
        self.assertEqual(cmd[cmd.index('--preposition-frames')+1],'120')
        config['objects']['cylinder']['diversity_target_xy_m']=[.22,float('nan')]
        with self.assertRaises(ValueError):adapter.capture_command(e,Path('out/raw'),Path('light.json'))

    def test_speculative_contact_does_not_trigger_release(self):
        from data_generation.placement import placement_target,has_table_support
        event=dict(point_count=3,impulse_norm_sum_Ns=0.,actors=['/World/Target/mesh','/World/PackingTable/top'])
        target,supported=placement_target(1.000324,1.,1.075,[event],.002)
        self.assertFalse(supported);self.assertLess(target,1.075)
        self.assertFalse(has_table_support([event]))
        event['impulse_norm_sum_Ns']=.0003
        target,supported=placement_target(.99985,1.,1.075,[event],.002)
        self.assertTrue(supported);self.assertAlmostEqual(target,1.075)
        event['actors'][0]='/World/Robot/finger'
        self.assertFalse(has_table_support([event]))

    def test_preload_is_bounded_and_deep_penetration_fails(self):
        from data_generation.placement import placement_target
        z,supported=placement_target(1.1,1.,1.2,[],.002)
        self.assertAlmostEqual(z,1.198);self.assertFalse(supported)
        for bottom in (.996,float('nan')):
            with self.assertRaises(ValueError):placement_target(bottom,1.,1.2,[],.002)

    def test_grasp_clip_cannot_accept_an_unsupported_release(self):
        from data_generation.runner import run_episode
        plan=build_plan(json.loads((ROOT/'configs/generation/omy_diversity.json').read_text()))
        episode=next(e for e in plan['episodes'] if e['scenario']=='grasp_transport')
        config=json.loads((ROOT/'configs/omy_tracking/pilot_capture.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'attempt'
            def fake_run(command,**kwargs):
                from types import SimpleNamespace
                if command[1]=='scripts/render_omy_expansion.py':
                    raw=output/'raw';raw.mkdir();(raw/'diagnostics.json').write_text('{"frames": []}')
                elif command[1]=='scripts/check_omy_task_behavior.py':
                    (output/'raw/task_behavior.json').write_text(json.dumps({'B':{'behavior_pass':True},'C':{'behavior_pass':False},'no_deep_table_penetration':True}))
                else:self.fail('Unsupported release reached later validation')
                return SimpleNamespace(returncode=0)
            with patch('data_generation.runner.subprocess.run',side_effect=fake_run):
                result=run_episode(ROOT,output,episode,config,plan['plan_sha256'])
            self.assertFalse(result['accepted']);self.assertIn('supported release',result['error'])


class CohortDeliveryTests(unittest.TestCase):
    def test_release_partition_keeps_every_file_once_within_budget(self):
        from package_diversity_release import partition_roots
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'data').mkdir()
            for i in range(5):(root/'data'/str(i)).write_bytes(b'x'*1000)
            with patch('package_diversity_release.REPO',root):
                parts=partition_roots([Path('data'),Path('data/0')],limit=6500)
                self.assertEqual([len(p) for p in parts],[2,2,1])
                self.assertEqual(len({p for part in parts for p in part}),5)
                with self.assertRaises(ValueError):partition_roots([Path('data')],limit=3000)

    def test_accepted_sample_cannot_claim_another_capture_configuration(self):
        from audit_generation_diversity import audit
        plan=build_plan(json.loads((ROOT/'configs/generation/omy_diversity.json').read_text()))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'plan.json').write_text(json.dumps(plan))
            (root/'capture_config.json').write_text('{"workspace": [0.22, -0.21]}')
            e=plan['episodes'][0];attempt=root/e['episode_id'];(attempt/'sample').mkdir(parents=True)
            (attempt/'episode.json').write_text(json.dumps(e));(attempt/'status.json').write_text('{"accepted": true}')
            (attempt/'sample/generation.json').write_text('{"capture_config_sha256": "different configuration"}')
            with self.assertRaisesRegex(ValueError,'configuration does not match'):audit([root])

    def test_identity_change_cannot_modify_source_manifest_or_reports(self):
        from deliver_generation_cohort import copy_sample
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'source';source.mkdir();(source/'rgb').mkdir();(source/'validation').mkdir()
            manifest={'sequence_id':'sample','frame_count':1,'camera':{'K':[[1,0,0],[0,1,0],[0,0,1]]}}
            (source/'manifest.json').write_text(json.dumps(manifest))
            (source/'rgb/000000.png').write_bytes(b'original pixel payload')
            (source/'validation/acceptance.json').write_text('{"technical_pass": true}')
            original=(source/'manifest.json').read_bytes()
            target=Path(tmp)/'unique_episode';proof=copy_sample(source,target,'unique_episode')
            self.assertEqual((source/'manifest.json').read_bytes(),original)
            self.assertEqual(json.loads((target/'manifest.json').read_text()),dict(manifest,sequence_id='unique_episode'))
            self.assertEqual((target/'rgb/000000.png').read_bytes(),(source/'rgb/000000.png').read_bytes())
            self.assertNotEqual((target/'manifest.json').stat().st_ino,(source/'manifest.json').stat().st_ino)
            (target/'validation/acceptance.json').write_text('changed copy')
            self.assertEqual((source/'validation/acceptance.json').read_text(),'{"technical_pass": true}')
            self.assertEqual(proof['manifest_changed_fields'],['sequence_id'])

    def test_identity_path_traversal_rejected_before_creation(self):
        from deliver_generation_cohort import copy_sample
        with tempfile.TemporaryDirectory() as tmp:
            for identifier in ('../escape','.',''):
                with self.assertRaises(ValueError):copy_sample(Path(tmp),Path(tmp)/'output',identifier)
            self.assertFalse((Path(tmp)/'output').exists())


if __name__=='__main__':unittest.main()
