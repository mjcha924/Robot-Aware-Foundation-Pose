import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from data_generation.cameras import VIEWPOINTS,camera_world_matrix,resolve_camera,view_spec,validate_camera
from data_generation.plan import build_plan
from data_generation.adapters import get_adapter


class CameraTests(unittest.TestCase):
    def test_unused_camera_recipe_does_not_change_existing_plan_identity(self):
        config=json.loads((ROOT/'configs/generation/omy_viewpoints.json').read_text())
        before=build_plan(config)
        with patch.dict(VIEWPOINTS,{'future_candidate':{'azimuth_offset_deg':10.,'elevation_deg':55.}}):
            self.assertEqual(build_plan(config),before)

    def test_mesh_frustum_screen_detects_clipping_and_points_behind_camera(self):
        from screen_generation_camera_frusta import framing
        vertices=np.array([[-.1,-.1,0],[.1,-.1,0],[0,.1,0]])
        poses=np.repeat(np.eye(4)[None],3,axis=0);poses[:,2,3]=2
        K=[[100,0,50],[0,100,50],[0,0,1]]
        self.assertTrue(framing(vertices,poses,K,np.eye(4),100,100)['all_target_vertices_inside'])
        poses[1,0,3]=2;poses[2,2,3]=-2
        self.assertEqual(framing(vertices,poses,K,np.eye(4),100,100)['outside_frame_indices'],[1,2])
        vertices[0,0]=np.nan
        with self.assertRaises(ValueError):framing(vertices,poses,K,np.eye(4),100,100)

    def test_requested_camera_must_match_every_recorded_optical_pose(self):
        from data_generation.cameras import audit_camera_recording
        camera={'eye':[.6,-.6,2.5],'look':[.1,-.08,1.2]}
        t=camera_world_matrix(camera['eye'],camera['look'])
        rows=[{'T_world_camera':t.tolist()} for _ in range(3)]
        self.assertTrue(audit_camera_recording(camera,rows)['passed'])
        rows[1]['T_world_camera'][0][3]+=.01
        self.assertFalse(audit_camera_recording(camera,rows)['passed'])
        rows=[{'T_world_camera':(t@np.diag([1,-1,-1,1])).tolist()}]
        self.assertFalse(audit_camera_recording(camera,rows)['passed'])
        with self.assertRaises(ValueError):audit_camera_recording(camera,[])

    def test_optical_basis_projects_look_to_positive_z_and_keeps_orbit_range(self):
        base={'eye':[.6,-.6,2.5],'look':[.1,-.08,1.2]}
        radius=np.linalg.norm(np.subtract(base['eye'],base['look']))
        for name in VIEWPOINTS:
            c=resolve_camera(base,view_spec(name));t=camera_world_matrix(c['eye'],c['look'])
            np.testing.assert_allclose(t[:3,:3].T@t[:3,:3],np.eye(3),atol=1e-12)
            self.assertAlmostEqual(np.linalg.det(t[:3,:3]),1)
            np.testing.assert_allclose((np.linalg.inv(t)@[*c['look'],1])[:3],[0,0,radius],atol=1e-12)
        self.assertEqual(resolve_camera(base,view_spec('baseline')),base)
        for eye,look in [([0,0,0],[0,0,0]),([0,0,1],[0,0,0]),([float('nan'),1,2],[0,0,0])]:
            with self.assertRaises(ValueError):validate_camera(eye,look)
        bad=view_spec('overhead');bad['elevation_deg']=90
        with self.assertRaises(ValueError):resolve_camera(base,bad)

    def test_viewpoint_siblings_keep_seeds_and_split_groups_without_identity_collisions(self):
        v2=json.loads((ROOT/'configs/generation/omy_diversity.json').read_text())
        old=build_plan(v2);v3=dict(v2,version=3,viewpoints=['baseline','overhead','oblique_left','oblique_right'])
        new=build_plan(v3)
        self.assertEqual(new['planned_capture_count'],216)
        self.assertEqual(new['independent_episode_count'],old['independent_episode_count'])
        self.assertEqual(len({e['episode_id'] for e in new['episodes']}),216)
        for e in old['episodes']:
            siblings=[s for s in new['episodes'] if s['episode_id'].startswith(e['episode_id']+'_view_')]
            self.assertEqual(len(siblings),4)
            for s in siblings:
                for key in ('physics_seed','parent_group_id','split','design'):
                    self.assertEqual(s[key],e[key])
                self.assertEqual(s['variants'][0]['appearance_seed'],e['variants'][0]['appearance_seed'])
        reversed_config=copy.deepcopy(v3);reversed_config['viewpoints'].reverse()
        by_id=lambda p:{e['episode_id']:e for e in p['episodes']}
        self.assertEqual(by_id(new),by_id(build_plan(reversed_config)))
        for values in ([],['unknown'],['baseline','baseline']):
            with self.assertRaises(ValueError):build_plan(dict(v3,viewpoints=values))

    def test_both_native_adapters_use_resolved_camera_and_occlusion_ray(self):
        for robot,name,config_file in [('omy','omy','omy_diversity_capture'),('franka_panda','franka','franka_capture')]:
            cfg=json.loads((ROOT/f'configs/generation/{config_file}.json').read_text())
            plan=build_plan(json.loads((ROOT/f'configs/generation/{name}_viewpoints.json').read_text()))
            e=next(e for e in plan['episodes'] if e['camera_view']['name']=='oblique_left')
            adapter=get_adapter(robot,cfg);adapter.validate_episode(e)
            camera=adapter.camera_parameters(e)
            command=adapter.capture_command(e,Path('/tmp/episode/raw'),Path('/tmp/light.json'))
            index=command.index('--camera-eye')
            np.testing.assert_allclose(list(map(float,command[index+1:index+4])),camera['eye'])
            if robot=='omy':
                centre=float(command[command.index('--occlusion-centre-x')+1])
                x=float(command[command.index('--target-x')+1])
                self.assertAlmostEqual(centre,x+.1*(camera['eye'][0]-x))

    def test_usd_look_at_matches_optical_matrix(self):
        try:from pxr import Gf
        except ImportError:self.skipTest('USD Python not installed')
        for name in VIEWPOINTS:
            c=resolve_camera({'eye':[.6,-.6,2.5],'look':[.1,-.08,1.2]},view_spec(name))
            usd=np.asarray(Gf.Matrix4d().SetLookAt(Gf.Vec3d(*c['eye']),Gf.Vec3d(*c['look']),Gf.Vec3d(0,0,1)).GetInverse()).T
            np.testing.assert_allclose(usd@np.diag([1,-1,-1,1]),camera_world_matrix(c['eye'],c['look']),atol=1e-12)


if __name__=='__main__':unittest.main()
