"""Robot-specific capture recipes. Shared runner owns stage execution and reports.

OMY retains the physically validated controller. Franka has asset and actuation
qualification tools; task capture must not be silently routed through OMY.
"""
from pathlib import Path
from .plan import SCENARIOS


class OmyAdapter:
    def __init__(self, config):
        self.config=config

    def capture_command(self, episode, output, lighting_file):
        c=self.config; s=c['objects'][episode['object']]; repeat=episode['repeat']
        # Object-relative differences distinguish physical repeats beyond seed.
        dx=.003*repeat; dy=-.002*repeat
        x=.22+dx; y=-.16+dy
        if episode['scenario']=='grasp_transport':x+=.002;y+=.002
        if episode['scenario']=='release_retreat':x+=.003;y-=.004
        eye=c['camera']['eye']; z=s['rest_root_z_m']
        cmd=[c['python'],'scripts/render_omy_expansion.py','--scene',c['scene'],
             '--output',str(output),'--frames','540','--export-observations',
             '--upright-target','--upright-axis',s['upright_axis'],'--upright-angle',s['upright_angle_deg'],
             '--target-yaw',s['target_yaw_deg'],'--target-x',x,'--target-y',y,
             '--target-usd','https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/Props/YCB/Axis_Aligned/'+s['asset'],
             '--target-mass',s['mass_kg'],'--collision-approximation',s['collision'],
             '--seed',episode['physics_seed'],'--appearance-seed',episode['variants'][0]['appearance_seed'],
             '--lighting-config',str(lighting_file),'--camera-eye',*eye,'--camera-look',*c['camera']['look'],'--no-gif']
        cmd+=['--synchronized-capture']
        if episode['scenario']=='partial_occlusion':
            cmd+=['--occlusion-probe','--occlusion-centre-x',x+.1*(eye[0]-x),
                  '--occlusion-y',y+.1*(eye[1]-y),'--occlusion-z',z+.1*(eye[2]-z),
                  '--occlusion-amplitude',-.09-.005*repeat,'--occlusion-clearance-rise',.08+.005*repeat,
                  '--occlusion-cycle-frames',150+15*repeat]
        else:
            cmd[cmd.index('--frames')+1]='1500'
            release=episode['scenario']=='release_retreat'
            cmd+=['--grasp-probe','--carry-probe','--place-probe','--pilot-timing',
                  '--stop-after-retreat','--moving-pad-centre','--grasp-height',s['grasp_height_m'],
                  '--grasp-offset-x',s['grasp_offset_xy_m'][0],'--grasp-offset-y',s['grasp_offset_xy_m'][1],
                  '--gripper-close',s['gripper_close_rad'],'--carry-x',(.04 if release else .05)+dx,
                  '--carry-y',(-.025 if release else .025)+dy,'--carry-yaw',(-38 if release else -45)+repeat,
                  '--carry-pitch',-25,'--carry-hold-frames',120,'--place-return-pitch',
                  '--release-lift-distance',.04,'--release-lift-frames',15,'--freeze-release-tcp',
                  '--release-ramp-frames',30,'--release-open-angle',.02,
                  '--lift-distance',s['lift_distance_m'],'--approach-clearance',.08,
                  '--approach-offset-x',-.08,'--retreat-y',.12,'--retreat-tail-frames',150]
        return list(map(str,cmd))

    def select_interval(self, episode, records):
        if episode['scenario']=='partial_occlusion':
            if len(records)!=540:raise ValueError('Incomplete occlusion capture')
            return 300,540
        phases={name:[i for i,r in enumerate(records) if r['phase']==name]
                for name in ('descend','close','carry','retreat')}
        if not all(phases.values()):raise ValueError('Missing manipulation phases')
        start=max(1,phases['descend'][0]-60) if episode['scenario']=='grasp_transport' else phases['carry'][-1]-29
        if start<1:raise ValueError('Missing measured preceding state')
        return start,len(records)

    def prerequisites(self):
        c=self.config
        paths=[c['python'],c['scene'],'outputs/omy_robot_geometry_001/manifest.json',
               'outputs/omy_physics_inventory_001/physics_inventory.json']
        for s in c['objects'].values():paths.extend([s['model']+'/object.obj',s['model_audit']+'/report.json'])
        return paths


class FrankaPandaAdapter:
    """Joint contract; object interaction and capture integration remain pending."""
    arm_joints=tuple(f'panda_joint{i}' for i in range(1,8))
    finger_joints=('panda_finger_joint1','panda_finger_joint2')
    base_link='panda_link0'
    hand_link='panda_hand'
    finger_links=('panda_leftfinger','panda_rightfinger')

    def capture_command(self, *args):
        raise RuntimeError('Franka task capture is not qualified; integrate native control and pass physical contact/geometry checks first')
