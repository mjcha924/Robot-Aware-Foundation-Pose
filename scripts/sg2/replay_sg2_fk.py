"""Render the exported SG2 right arm/hand meshes from measured-joint FK in the recorded moving camera.

Adapted from scripts/audit_omy_exported_geometry.py (which assumes a fixed /World/sensor): here a replay
camera is placed at each frame's recorded T_world_camera. Physics is disabled and the simulated robot is
hidden; the exported meshes are placed by FK from robot_observations.jsonl only. Compared per frame with
the capture's segmentation of the same link set (validation/right_arm_masks) and its depth:
mask IoU, and p95 |rendered - captured| depth over the 3x3-eroded rendered-mask interior.
Also renders the box alone (robot and table hidden) for its amodal mask and visible fraction.
Limits: configs/sg2/fk_acceptance.json.
"""
import argparse
import json
from pathlib import Path
import sys
import traceback

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO/'src'), str(REPO/'scripts')]
from data_generation.capture import SYNC_APP_ARGS
from data_generation.gpu import acquire_gpu_lock


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sample', type=Path)
    p.add_argument('--raw', type=Path, required=True, help='Raw capture (capture_scene.usda)')
    p.add_argument('--every', type=int, default=1)
    p.add_argument('--limits', type=Path, default=REPO/'configs/sg2/fk_acceptance.json')
    a = p.parse_args()
    gpu_lock = acquire_gpu_lock(REPO)
    out = a.sample/'validation/fk_replay'; out.mkdir(parents=True, exist_ok=False)
    from isaacsim import SimulationApp
    app = SimulationApp({'headless': True, 'extra_args': SYNC_APP_ARGS})
    try:
        import numpy as np
        import cv2
        import imageio_ffmpeg
        from PIL import Image
        import omni.usd
        import omni.replicator.core as rep
        from pxr import UsdGeom, UsdPhysics, Gf
        from robot_kinematics import KinematicTree
        from data_generation import sg2
        rep.orchestrator.set_capture_on_play(False)
        limits = json.loads(a.limits.read_text())
        m = json.loads((a.sample/'manifest.json').read_text()); ext = m['robot_tracking']
        W, H = m['image']['width'], m['image']['height']; K = m['camera']['K']
        cam = json.loads((a.sample/'validation/camera.json').read_text())
        obs = [json.loads(x) for x in (a.sample/ext['robot_observations_file']).read_text().splitlines()][::a.every]
        labels = {l['frame_id']: l for l in map(json.loads, (a.sample/m['frames_file']).read_text().splitlines())}
        inventory = json.loads((a.sample/ext['joint_inventory']).read_text()); tree = KinematicTree(inventory, ext['joint_names'])
        omni.usd.get_context().open_stage(str((a.raw/'capture_scene.usda').resolve())); stage = omni.usd.get_context().get_stage()
        for prim in stage.Traverse():
            if prim.HasAPI(UsdPhysics.RigidBodyAPI):
                UsdPhysics.RigidBodyAPI(prim).CreateRigidBodyEnabledAttr(False)
            if prim.IsA(UsdPhysics.Joint):
                UsdPhysics.Joint(prim).CreateJointEnabledAttr(False)
        UsdGeom.Imageable(stage.GetPrimAtPath('/World/Robot')).MakeInvisible()

        def mesh_from_obj(source, path):
            vertices, faces = [], []
            for line in source.read_text().splitlines():
                parts = line.split()
                if parts and parts[0] == 'v':
                    vertices.append(tuple(map(float, parts[1:4])))
                elif parts and parts[0] == 'f':
                    faces.append([int(v.split('/')[0])-1 for v in parts[1:]])
            mesh = UsdGeom.Mesh.Define(stage, path); mesh.CreatePointsAttr(vertices)
            mesh.CreateFaceVertexCountsAttr([len(f) for f in faces]); mesh.CreateFaceVertexIndicesAttr([v for f in faces for v in f])
            mesh.CreateSubdivisionSchemeAttr('none'); return mesh
        UsdGeom.Xform.Define(stage, '/World/ExportedRobot')
        links = [l['name'] for l in m['robot_geometry']['links']]
        for l in m['robot_geometry']['links']:
            mesh_from_obj(a.sample/l['path'], '/World/ExportedRobot/'+l['name'])
        rep.modify.semantics([('class', 'robot_audit')], input_prims=['/World/ExportedRobot'], mode='replace')
        rep.modify.semantics([('class', 'target_object')], input_prims=['/World/Target'], mode='replace')
        camera = UsdGeom.Camera.Define(stage, '/World/ReplayCamera')
        camera.CreateHorizontalApertureAttr(cam['horizontal_aperture_mm']); camera.CreateVerticalApertureAttr(cam['horizontal_aperture_mm']*H/W)
        camera.CreateFocalLengthAttr(cam['focal_length_mm']); camera.CreateClippingRangeAttr(Gf.Vec2f(*cam['clipping_range_m']))
        camera_op = camera.AddTransformOp()
        product = rep.create.render_product('/World/ReplayCamera', (W, H))
        depth = rep.AnnotatorRegistry.get_annotator('distance_to_image_plane'); depth.attach(product)
        seg = rep.AnnotatorRegistry.get_annotator('semantic_segmentation', init_params={'colorize': False}); seg.attach(product)
        usd_from_optical = np.asarray(cam['T_usd_camera_optical'])

        def place(path, t):
            prim = stage.GetPrimAtPath(path); parent = np.array(UsdGeom.XformCache().GetLocalToWorldTransform(prim.GetParent())).T
            UsdGeom.Xformable(prim).MakeMatrixXform().Set(Gf.Matrix4d((np.linalg.inv(parent)@t).T.tolist()))
        writer = imageio_ffmpeg.write_frames(str(out/'fk_overlay.mp4'), (W, H), fps=30//a.every, codec='libx264', pix_fmt_in='rgb24',
                                             pix_fmt_out='yuv420p', quality=8, macro_block_size=1); writer.send(None)
        (out/'amodal_masks').mkdir(); (out/'fk_masks').mkdir()
        hide = [stage.GetPrimAtPath(x) for x in ('/World/ExportedRobot', '/World/PackingTable', '/World/Background')]
        results = []
        for o in obs:
            fid = o['frame_id']; stem = fid+'.png'
            fk = tree.evaluate(o['joint_positions'], o['T_world_robot_base'])
            for n in links:
                place('/World/ExportedRobot/'+n, fk[n])
            place('/World/Target', np.asarray(labels[fid]['T_world_object_gt']))
            camera_op.Set(Gf.Matrix4d((np.asarray(o['T_world_camera'])@usd_from_optical).T.tolist()))
            rep.orchestrator.step(delta_time=0, rt_subframes=2, pause_timeline=True, wait_for_render=True)
            data = seg.get_data(do_array_copy=True); ids = data['data'].reshape(H, W)
            mask = {c: np.isin(ids, [int(k) for k, v in data['info']['idToLabels'].items() if v.get('class') == c]) for c in ('robot_audit', 'target_object')}
            rendered = depth.get_data(do_array_copy=True).reshape(H, W)
            captured = np.asarray(Image.open(a.sample/'depth'/stem)).astype(np.float64)*.001
            reference = np.asarray(Image.open(a.sample/'validation/right_arm_masks'/stem)) > 0
            fkm = mask['robot_audit']; union = (fkm | reference).sum()
            row = {'frame_id': fid, 'reference_pixels': int(reference.sum()), 'fk_pixels': int(fkm.sum()),
                   'mask_iou': float((fkm & reference).sum()/union) if union else None}
            inside = cv2.erode(fkm.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            valid = inside & np.isfinite(rendered) & (captured > 0); err = np.abs(rendered[valid]-captured[valid])
            row['depth_p95_mm'] = float(np.percentile(err, 95)*1000) if err.size else None; row['depth_samples'] = int(valid.sum())
            Image.fromarray(fkm.astype(np.uint8)*255).save(out/'fk_masks'/stem, compress_level=1)
            image = np.array(Image.open(a.sample/'rgb'/stem))[:, :, :3].copy()
            for m_, color in [(reference, (255, 0, 255)), (fkm, (0, 255, 255))]:
                contours, _ = cv2.findContours(m_.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                cv2.drawContours(image, contours, -1, color, 1)
            for prim in hide:
                if prim:
                    UsdGeom.Imageable(prim).MakeInvisible()
            rep.orchestrator.step(delta_time=0, rt_subframes=2, pause_timeline=True, wait_for_render=True)
            iso = seg.get_data(do_array_copy=True)
            amodal = np.isin(iso['data'].reshape(H, W), [int(k) for k, v in iso['info']['idToLabels'].items() if v.get('class') == 'target_object'])
            for prim in hide:
                if prim:
                    UsdGeom.Imageable(prim).MakeVisible()
            visible = np.asarray(Image.open(a.sample/'validation/masks'/stem)) > 0
            row['amodal_pixels'] = int(amodal.sum()); row['visible_fraction'] = float(visible.sum()/amodal.sum()) if amodal.any() else None
            row['box_touches_image_boundary'] = bool(amodal[0].any() or amodal[-1].any() or amodal[:, 0].any() or amodal[:, -1].any())
            Image.fromarray(amodal.astype(np.uint8)*255).save(out/'amodal_masks'/stem, compress_level=1)
            cv2.putText(image, f"{fid} IoU {row['mask_iou'] if row['mask_iou'] is None else round(row['mask_iou'], 3)} depth p95 {row['depth_p95_mm'] if row['depth_p95_mm'] is None else round(row['depth_p95_mm'], 2)} mm",
                        (5, 15), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 0), 1)
            writer.send(np.ascontiguousarray(image))
            if int(fid) % 30 == 0:
                Image.fromarray(image).save(out/('overlay_'+stem))
            results.append(row)
        writer.close()
        I, D = limits['visible_mask_iou'], limits['depth_residual_p95']
        scored = [r for r in results if r['reference_pixels'] >= I['min_reference_pixels']]
        depth_scored = [r for r in results if r['depth_samples'] >= D['min_samples']]
        report = {'passed': bool(scored) and all(r['mask_iou'] >= I['min'] for r in scored) and bool(depth_scored)
                  and all(r['depth_p95_mm'] <= D['max_mm'] for r in depth_scored),
                  'limits': {'visible_mask_iou': I, 'depth_residual_p95': D},
                  'scored_frames': len(scored), 'depth_frames': len(depth_scored),
                  'min_mask_iou': min((r['mask_iou'] for r in scored), default=None),
                  'max_depth_p95_mm': max((r['depth_p95_mm'] for r in depth_scored), default=None),
                  'worst_iou_frame': min(scored, key=lambda r: r['mask_iou'])['frame_id'] if scored else None,
                  'worst_depth_frame': max(depth_scored, key=lambda r: r['depth_p95_mm'])['frame_id'] if depth_scored else None,
                  'frames': results}
        (out/'report.json').write_text(json.dumps(report, indent=1))
        print(json.dumps({k: v for k, v in report.items() if k != 'frames'}), flush=True)
    except Exception:
        (out/'error.txt').write_text(traceback.format_exc()); traceback.print_exc(); raise
    finally:
        app.close(exit_code=1 if sys.exc_info()[0] is not None else 0)
        gpu_lock.close()


if __name__ == '__main__':
    main()
