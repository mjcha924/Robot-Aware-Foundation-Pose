import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'src')]
from robot_kinematics import KinematicTree
from data_generation.plan import build_plan
from data_generation.runner import require_report, run_episode
from data_generation.lighting import apply_lighting
from data_generation.adapters import FrankaPandaAdapter, OmyAdapter


def joint(name,parent,child,kind='revolute',axis='Z',position=None):
    return {'path':'/joints/'+name,'type':kind,
            'relationships':{'physics:body0':['/'+parent],'physics:body1':['/'+child]},
            'attributes':{'physics:axis':axis,'physics:localPos0':position or [0,0,0],
                          'physics:localPos1':[0,0,0],'physics:localRot0':[1,0,0,0],
                          'physics:localRot1':[1,0,0,0]}}


class KinematicsTests(unittest.TestCase):
    def test_mixed_chain_and_nonidentity_base(self):
        slide=joint('slide','arm','finger','prismatic','X')
        slide['axis_vector']=[0,-1,0]
        inventory={'base_link':'/base','joints':[
            joint('tip','finger','tip','fixed',position=[0,0,.1]),slide,
            joint('arm','base','arm',position=[1,0,0])]}
        tree=KinematicTree(inventory,['slide','arm'])
        base=np.eye(4);base[:3,3]=[2,3,4]
        result=tree.evaluate([.04,np.pi/2],base)
        np.testing.assert_allclose(result['tip'][:3,3],[3.04,3,4.1],atol=1e-12)
        np.testing.assert_allclose(result['tip'][:3,0],[0,1,0],atol=1e-12)

    def test_rejects_missing_passive_state_and_bad_graph(self):
        inv={'base_link':'/base','joints':[joint('arm','base','arm')]}
        with self.assertRaises(ValueError):KinematicTree(inv,[])
        inv['joints'].append(joint('duplicate','arm','base'))
        with self.assertRaises(ValueError):KinematicTree(inv,['arm','duplicate'])

    def test_rejects_nonrigid_base_and_nonfinite_position(self):
        tree=KinematicTree({'base_link':'/base','joints':[joint('a','base','a')]},['a'])
        with self.assertRaises(ValueError):tree.evaluate([float('nan')],np.eye(4))
        bad=np.eye(4);bad[0,0]=2
        with self.assertRaises(ValueError):tree.evaluate([0],bad)

    def test_ambiguous_link_names_are_not_silently_overwritten(self):
        inv={'base_link':'/base','joints':[joint('a','base','a/tip'),joint('b','base','b/tip')]}
        tree=KinematicTree(inv,['a','b'])
        with self.assertRaises(ValueError):tree.evaluate([0,0],np.eye(4))
        self.assertEqual(len(tree.evaluate([0,0],np.eye(4),full_paths=True)),3)


class GpuSerializationTests(unittest.TestCase):
    def test_replay_and_capture_cannot_take_same_lock(self):
        from data_generation.gpu import acquire_gpu_lock
        with tempfile.TemporaryDirectory() as directory:
            repo=Path(directory)
            with acquire_gpu_lock(repo):
                with self.assertRaises(BlockingIOError):acquire_gpu_lock(repo)
            with acquire_gpu_lock(repo):pass

    def test_child_inherits_runner_lock_without_releasing_parent(self):
        import os, subprocess
        from data_generation.gpu import acquire_gpu_lock
        with tempfile.TemporaryDirectory() as directory:
            repo=Path(directory)
            with acquire_gpu_lock(repo) as lock:
                environment=os.environ.copy()
                environment['ROBOT_GENERATION_GPU_LOCK_FD']=str(lock.fileno())
                code="""import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from data_generation.gpu import acquire_gpu_lock
with acquire_gpu_lock(Path(sys.argv[2])):pass
"""
                subprocess.run([sys.executable,'-c',code,str(ROOT/'src'),str(repo)],
                    env=environment,pass_fds=(lock.fileno(),),check=True)
                with self.assertRaises(BlockingIOError):acquire_gpu_lock(repo)
            with acquire_gpu_lock(repo):pass


class MixedJointLimitTests(unittest.TestCase):
    def test_metres_are_not_converted_to_radians(self):
        from check_omy_joint_limits import evaluate
        arm=joint('arm','base','arm');arm.update(authored_limits={'lowerLimit':-90,'upperLimit':90},authored_limit_units='degrees')
        finger=joint('finger','arm','finger','prismatic');finger.update(authored_limits={'lowerLimit':0,'upperLimit':.04},authored_limit_units='meters')
        inventory={'base_link':'/base','joints':[arm,finger]}
        row={'timestamp_s':0.,'joint_positions':[1.,.0399],'joint_velocities':[0.,0.]}
        report=evaluate(['arm','finger'],[row],inventory)
        self.assertTrue(report['passed'])
        self.assertEqual(report['per_joint']['finger']['upper_limit'],.04)
        self.assertAlmostEqual(report['per_joint']['arm']['upper_limit'],np.pi/2)
        row['joint_positions'][1]=.0402
        self.assertFalse(evaluate(['arm','finger'],[row],inventory)['passed'])
        row['joint_positions'][1]=float('nan')
        self.assertFalse(evaluate(['arm','finger'],[row],inventory)['passed'])
        finger['authored_limit_units']='degrees'
        with self.assertRaises(ValueError):evaluate(['arm','finger'],[row],inventory)

    def test_legacy_fk_entrypoint_preserves_prismatic_displacement(self):
        from omy_kinematics import forward_kinematics
        inventory={'base_link':'/base','joints':[joint('finger','base','finger','prismatic','Y')]}
        pose=forward_kinematics(inventory,['finger'],[.035],np.eye(4))['finger']
        np.testing.assert_allclose(pose[:3,3],[0,.035,0])


class CaptureClockTests(unittest.TestCase):
    def test_physics_image_pair_and_cadence(self):
        from data_generation.capture import check_capture_times
        check_capture_times(1.0,1.0,1.0-1/30)
        # Timeline time is deliberately absent: it is not the sensor clock.
        for sensor,physics,previous in [(1.0-1/30,1.0,1.0-1/30),
                (1.0,1.0,1.0-2/30),(float('nan'),1.0,None),
                (1.0,float('inf'),None),(1.0,1.0,float('nan'))]:
            with self.subTest(sensor=sensor,physics=physics,previous=previous), self.assertRaises(ValueError):
                check_capture_times(sensor,physics,previous)


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.config=json.loads((ROOT/'configs/generation/omy_qualification.json').read_text())

    def test_derivatives_share_split_and_parent(self):
        plan=build_plan(self.config)
        self.assertEqual(plan['independent_episode_count'],18)
        self.assertEqual(plan['video_target_count'],54)
        self.assertEqual(len({e['physics_seed'] for e in plan['episodes']}),18)
        for e in plan['episodes']:
            self.assertTrue(all(v['parent_group_id']==e['parent_group_id'] and v['split']==e['split'] for v in e['variants']))
        self.assertEqual(plan,build_plan(copy.deepcopy(self.config)))
        relit=copy.deepcopy(self.config);relit['lighting'][1]['lights'][0]['intensity']=400
        changed=build_plan(relit)
        self.assertEqual([e['parent_group_id'] for e in plan['episodes']], [e['parent_group_id'] for e in changed['episodes']])

    def test_unknown_fields_and_test_split_rejected(self):
        for key,value in [('split','test'),('repetitions',True),('typo',1)]:
            config=copy.deepcopy(self.config);config[key]=value
            with self.assertRaises(ValueError):build_plan(config)

    def test_franka_never_falls_back_to_omy(self):
        from data_generation.adapters import get_adapter
        config=json.loads((ROOT/'configs/generation/franka_capture.json').read_text())
        plan=build_plan(json.loads((ROOT/'configs/generation/franka_panda_qualification.json').read_text()))
        adapter=get_adapter('franka_panda',config)
        episode=plan['episodes'][0]
        command=adapter.capture_command(episode,Path('/tmp/raw'),Path('/tmp/light.json'))
        self.assertIn('scripts/qualify_franka_tasks.py',command)
        self.assertNotIn('scripts/render_omy_expansion.py',command)
        with self.assertRaises(ValueError):get_adapter('franka_panda',{'objects':{}})
        bad=copy.deepcopy(episode);bad['object']='cylinder'
        with self.assertRaises(ValueError):adapter.capture_command(bad,Path('/tmp/raw'),Path('/tmp/light.json'))

    def test_franka_selection_requires_complete_sweep_and_measured_preroll(self):
        adapter=FrankaPandaAdapter({})
        episode={'scenario':'partial_occlusion'}
        rows=[{'phase':'approach'}]*30+[{'phase':'noncontact_sweep'}]*360
        self.assertEqual(adapter.select_interval(episode,rows),(30,390))
        for bad in (rows[:-1],rows[30:]):
            with self.assertRaises(ValueError):adapter.select_interval(episode,bad)
        manipulation=[{'phase':phase} for phase,count in [('lift',30),('carry',150),('place',120),('release',60),('retreat',180)] for _ in range(count)]
        self.assertEqual(adapter.select_interval({'scenario':'release_retreat'},manipulation),(30,540))

    def test_controller_preserves_release_safeguards(self):
        config=json.loads((ROOT/'configs/omy_tracking/pilot_capture.json').read_text())
        episode=next(e for e in build_plan(self.config)['episodes'] if e['scenario']=='release_retreat')
        command=OmyAdapter(config).capture_command(episode,Path('/tmp/raw'),Path('/tmp/light.json'))
        self.assertIn('--freeze-release-tcp',command)
        self.assertEqual(command[command.index('--release-ramp-frames')+1],'30')
        self.assertEqual(command[command.index('--retreat-tail-frames')+1],'150')

    def test_stage_exit_zero_without_artifacts_cannot_accept(self):
        config=json.loads((ROOT/'configs/omy_tracking/pilot_capture.json').read_text())
        episode=build_plan(self.config)['episodes'][0]
        with tempfile.TemporaryDirectory() as directory, patch('data_generation.runner.subprocess.run') as run:
            run.return_value.returncode=0
            output=Path(directory)/'attempt'
            status=run_episode(ROOT,output,episode,config,'test')
            self.assertFalse(status['accepted'])
            self.assertTrue((output/'status.json').exists())
            self.assertTrue((output/'logs/capture.command.json').exists())

    def test_report_missing_or_false_checks_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'report.json'
            for report in ({},{'passed':True,'checks':{}},{'passed':True,'checks':{'fk':False}},{'passed':1}):
                path.write_text(json.dumps(report))
                with self.assertRaises(ValueError):require_report(path,'passed')


class UsdInventoryTests(unittest.TestCase):
    def test_exported_nested_link_meshes_are_body_local_without_duplicates(self):
        try:from pxr import Usd,UsdGeom,Gf
        except ImportError:self.skipTest('USD Python not installed')
        from export_robot_geometry import export
        stage=Usd.Stage.CreateInMemory()
        UsdGeom.Xform.Define(stage,'/Robot')
        UsdGeom.Xform.Define(stage,'/Robot/base').AddTranslateOp().Set(Gf.Vec3d(10,0,0))
        UsdGeom.Xform.Define(stage,'/Robot/base/finger').AddTranslateOp().Set(Gf.Vec3d(0,2,0))
        for path in ('/Robot/base/visual','/Robot/base/finger/visual'):
            mesh=UsdGeom.Mesh.Define(stage,path);mesh.CreatePointsAttr([(0,0,0),(1,0,0),(0,1,0)])
            mesh.CreateFaceVertexCountsAttr([3]);mesh.CreateFaceVertexIndicesAttr([0,1,2])
        inventory={'base_link':'/Robot/base','joints':[joint('fixed','Robot/base','Robot/base/finger','fixed',position=[0,2,0])]}
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'meshes';report=export(stage,inventory,output)
            self.assertEqual([link['vertices'] for link in report['links']],[3,3])
            for name in ('base','finger'):
                vertices=[list(map(float,line.split()[1:])) for line in (output/(name+'.obj')).read_text().splitlines() if line.startswith('v ')]
                np.testing.assert_allclose(vertices,[(0,0,0),(1,0,0),(0,1,0)])

    def test_prismatic_limits_keep_meters_and_root_attachment_is_excluded(self):
        try:from pxr import Usd,UsdGeom,UsdPhysics
        except ImportError:self.skipTest('USD Python not installed')
        from robot_usd_inventory import inventory_from_stage
        stage=Usd.Stage.CreateInMemory()
        for path in ('/Robot','/Robot/base','/Robot/finger'):UsdGeom.Xform.Define(stage,path)
        root=UsdPhysics.FixedJoint.Define(stage,'/Robot/root');root.CreateBody1Rel().SetTargets(['/Robot/base'])
        slide=UsdPhysics.PrismaticJoint.Define(stage,'/Robot/slide')
        slide.CreateBody0Rel().SetTargets(['/Robot/base']);slide.CreateBody1Rel().SetTargets(['/Robot/finger'])
        slide.CreateAxisAttr('Y');slide.CreateLowerLimitAttr(0);slide.CreateUpperLimitAttr(.04)
        inventory=inventory_from_stage(stage,'/Robot','/Robot/base')
        self.assertEqual(len(inventory['joints']),1)
        self.assertEqual(inventory['joints'][0]['authored_limit_units'],'meters')
        self.assertAlmostEqual(inventory['joints'][0]['authored_limits']['upperLimit'],.04)
        pose=KinematicTree(inventory,['slide']).evaluate([.02],np.eye(4))['finger']
        np.testing.assert_allclose(pose[:3,3],[0,.02,0])


class ReplayTests(unittest.TestCase):
    def test_nested_world_poses_preserve_parent_child_geometry(self):
        try:from pxr import Usd,UsdGeom,Gf
        except ImportError:self.skipTest('USD Python not installed')
        from data_generation.replay import place_recorded_world_poses
        stage=Usd.Stage.CreateInMemory()
        UsdGeom.Xform.Define(stage,'/Robot').AddTranslateOp().Set(Gf.Vec3d(10,0,0))
        UsdGeom.Xform.Define(stage,'/Robot/Arm')
        UsdGeom.Xform.Define(stage,'/Robot/Arm/Finger')
        arm=np.eye(4);arm[:3,3]=[1,2,3]
        finger=np.eye(4);finger[:3,3]=[1,2.04,3]
        # Deliberately pass the child first.
        error=place_recorded_world_poses(stage,{'/Robot/Arm/Finger':finger,'/Robot/Arm':arm})
        self.assertLess(error,1e-10)
        actual=np.asarray(UsdGeom.XformCache().GetLocalToWorldTransform(stage.GetPrimAtPath('/Robot/Arm/Finger'))).T
        np.testing.assert_allclose(actual,finger)

    def test_bad_pose_rejected_before_mutation(self):
        try:from pxr import Usd,UsdGeom
        except ImportError:self.skipTest('USD Python not installed')
        from data_generation.replay import place_recorded_world_poses
        stage=Usd.Stage.CreateInMemory();UsdGeom.Xform.Define(stage,'/Robot')
        before=stage.GetRootLayer().ExportToString()
        with self.assertRaises(ValueError):place_recorded_world_poses(stage,{'/Robot':np.full((4,4),np.nan)})
        self.assertEqual(before,stage.GetRootLayer().ExportToString())


class ReaderTests(unittest.TestCase):
    def test_generic_metadata_timing_and_previous_base_without_truth(self):
        from PIL import Image
        from read_tracking_sample import read_tracking_input
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for folder in ('rgb','depth'): (root/folder).mkdir()
            Image.fromarray(np.zeros((2,3,3),dtype=np.uint8)).save(root/'rgb/000000.png')
            Image.fromarray(np.full((2,3),500,dtype=np.uint16)).save(root/'depth/000000.png')
            manifest={'robot_tracking':{'capture_hz':10,'joint_names':['finger'],
                'robot_observations_file':'robot_observations.jsonl','previous_robot_state_file':'previous_robot_state.json',
                'joint_inventory':'robot/joint_inventory.json'},'camera':{'K':np.eye(3).tolist()},
                'robot_geometry':{'links':[]},'mesh':{'path':'mesh/object.obj'}}
            (root/'manifest.json').write_text(json.dumps(manifest))
            row={'frame_id':'000000','timestamp_s':.1,'joint_positions':[.02],'joint_velocities':[0],
                 'T_world_camera':np.eye(4).tolist(),'T_world_robot_base':np.eye(4).tolist()}
            (root/'robot_observations.jsonl').write_text(json.dumps(row)+'\n')
            previous=copy.deepcopy(row);previous['timestamp_s']=0;previous['T_world_robot_base'][0][3]=.1
            (root/'previous_robot_state.json').write_text(json.dumps(previous))
            sample=read_tracking_input(root,0,np.eye(4))
            np.testing.assert_allclose(sample['depth_m'],.5)
            self.assertEqual(sample['previous_T_world_robot_base'][0,3],.1)
            manifest['robot_tracking']['render_settings']={'synchronized_capture':True}
            (root/'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):read_tracking_input(root,0,np.eye(4))
            previous['sensor_timestamp_s']=0
            (root/'previous_robot_state.json').write_text(json.dumps(previous))
            for sensor_time in (0.,float('nan'),float('inf')):
                row['sensor_timestamp_s']=sensor_time
                (root/'robot_observations.jsonl').write_text(json.dumps(row)+'\n')
                with self.subTest(sensor_time=sensor_time), self.assertRaises(ValueError):
                    read_tracking_input(root,0,np.eye(4))
            row['sensor_timestamp_s']=.1
            (root/'robot_observations.jsonl').write_text(json.dumps(row)+'\n')
            read_tracking_input(root,0,np.eye(4))
            previous['sensor_timestamp_s']=.1
            (root/'previous_robot_state.json').write_text(json.dumps(previous))
            with self.assertRaises(ValueError):read_tracking_input(root,0,np.eye(4))
            manifest['robot_tracking']['robot_observations_file']='frames.jsonl'
            (root/'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):read_tracking_input(root,0,np.eye(4))

    def test_surface_motion_uses_previous_base_pose(self):
        from robot_surface import robot_surface_pair
        with tempfile.TemporaryDirectory() as directory:
            inventory=Path(directory)/'inventory.json'
            inventory.write_text(json.dumps({'base_link':'/base','joints':[]}))
            previous=np.eye(4);previous[0,3]=-.2
            sample={'robot_joint_inventory':inventory,'joint_names':[], 'joint_positions':[],
                    'previous_joint_positions':[],'T_world_robot_base':np.eye(4),
                    'previous_T_world_robot_base':previous,'T_world_camera':np.eye(4)}
            canonical={'base':{'points_link_m':np.array([[0.,0.,0.]]),'normals_link':np.array([[0.,0.,1.]])}}
            result=robot_surface_pair(sample,canonical)
            np.testing.assert_allclose(result['motion_camera_m'],[[.2,0,0]])


class LightingTests(unittest.TestCase):
    def test_usd_light_overrides_leave_geometry_untouched(self):
        try:from pxr import Usd,UsdGeom,UsdLux
        except ImportError:self.skipTest('USD Python not installed')
        stage=Usd.Stage.CreateInMemory()
        cube=UsdGeom.Cube.Define(stage,'/World/Target');cube.CreateSizeAttr(0.05)
        for name in ('Fill','Key'):UsdLux.RectLight.Define(stage,'/World/'+name).CreateIntensityAttr(1000)
        config=json.loads((ROOT/'configs/generation/lighting.json').read_text())['side']
        apply_lighting(stage,config);apply_lighting(stage,config)
        self.assertEqual(cube.GetSizeAttr().Get(),.05)
        self.assertEqual(UsdLux.LightAPI(stage.GetPrimAtPath('/World/Key')).GetIntensityAttr().Get(),1500)
        ops=UsdGeom.Xformable(stage.GetPrimAtPath('/World/Key')).GetOrderedXformOps()
        self.assertEqual(len(ops),1)
        normal=np.asarray(UsdGeom.XformCache().GetLocalToWorldTransform(stage.GetPrimAtPath('/World/Key'))).T[:3,:3]@np.array([0,0,-1])
        self.assertGreater(abs(normal[0]),.1)

    def test_missing_light_fails_before_edit(self):
        try:from pxr import Usd,UsdLux
        except ImportError:self.skipTest('USD Python not installed')
        stage=Usd.Stage.CreateInMemory()
        light=UsdLux.RectLight.Define(stage,'/World/Fill');light.CreateIntensityAttr(1000)
        config={'name':'bad','lights':[{'path':'/World/Fill','intensity':1},{'path':'/missing','intensity':1}]}
        with self.assertRaises(ValueError):apply_lighting(stage,config)
        self.assertEqual(light.GetIntensityAttr().Get(),1000)


if __name__=='__main__':unittest.main()
