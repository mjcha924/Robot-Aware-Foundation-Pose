"""Robot-specific capture recipes. Shared runner owns stage execution and reports.

OMY retains the physically validated controller. Franka has asset and actuation
qualification tools; task capture must not be silently routed through OMY.
"""
from pathlib import Path
import math
from .plan import DELIVERED, MECHANISM, SCENARIOS

# Free-object push (relative_motion_push): legacy expansion recipe, indexed by repeat. Force is per kg of object.
# Full occlusion (2026-12-08 request): the Nov 29 noncontact occluder sweep. Hidden frames per sweep were
# measured as slope*cycle - offset per object (scripts/continue_omy_expansion_20261129.py FULL_MODEL); the
# validator, not this model, decides acceptance against FULL_OCCLUSION_BOUNDS_S.
# Overhead view, refit 2026-12-08 from batches 8/10 (box: 48->18, 58->23, 267->105 frames; marker: 79->32, 242->98).
# The banana cannot be fully hidden by the gripper from overhead (>= 12% visible), so it has no entry.
FULL_OCCLUSION_MODEL = {'box': (.40, 1.), 'cylinder': (.405, 0.)}
FULL_OCCLUSION_TARGET_S = {'short': [.45, .6, .75, .5, .65, .8], 'long': [3.6, 4.0, 4.4, 3.8, 4.2, 4.6]}
FULL_OCCLUSION_BOUNDS_S = {'short': (.1, 1.), 'long': (3., 8.)}
FULL_OCCLUSION_AMPLITUDE = [-.09, -.07, -.11, -.08, -.10, -.12]
FULL_OCCLUSION_RISE = [.08, .10, .07, .09, .06, .11]
OCCLUSION_PREROLL = 300
# Occluder on the camera-object ray at this fraction toward the camera. At 0.16 (push, Nov 29) the gripper
# left 10-20% of the object visible; closer to the camera it covers more of the image.
FULL_OCCLUSION_CAMERA_FRACTION = .16  # reachable; 0.22 left the effector 76 mm off the ray and 0.35 (z 1.55 m) out of reach
FULL_OCCLUSION_NEAR_FULL_MAX_VISIBLE = .05  # user decision 2026-11-29: hidden = visible/amodal <= 0.05


def full_occlusion_cycle(obj, kind, repeat, model=None):
    slope, offset = (model or FULL_OCCLUSION_MODEL)[obj]
    target = FULL_OCCLUSION_TARGET_S[kind][repeat % 6]*30
    return max(40, round((target+offset)/slope))


OCCLUSION_LEAD = 30  # clear frames at clip start before the sweep (task A: first 15 frames >= 0.8 visible)


def occlusion_frames(cycle):
    # sweep ends clear at 7/8 of the cycle; keep >= 3 s after it (two-second reappearance plus margin)
    return OCCLUSION_PREROLL+OCCLUSION_LEAD+max(240, round(cycle*.875)+90)


PUSH = dict(force_per_kg=[[10, 0], [8, 3], [-10, 0], [9, -3], [-8, 2], [11, -2]], frames=[6, 8, 6, 7, 8, 5],
            start_frame=350, camera_fraction=.16)


# Grip limit per robot: OMY limits gripper drive torque, the Panda limits each finger drive's force.
GRIP_LIMIT = {'omy': dict(weak='torque_Nm', first='first_torque_Nm', weak_option='--held-weak-torque', first_option='--regrasp-first-torque'),
              'franka_panda': dict(weak='finger_force_N', first='first_finger_force_N', weak_option='--held-weak-force', first_option='--regrasp-first-force')}


def failed_grasp_arguments(recipe, mechanism, repeat, robot='omy'):
    """Capture options for one failed-grasp variant from the object's capture-config recipe.

    Recipes hold lists indexed by repeat (cycled) so each repetition differs physically, not only by seed.
    """
    g = GRIP_LIMIT[robot]
    if mechanism not in ('slip', 'twist', 'regrasp'):
        raise ValueError('Unknown failed-grasp mechanism')
    if not isinstance(recipe, dict) or mechanism not in recipe:
        raise ValueError(f'Capture configuration has no {mechanism} recipe for this object')
    spec = recipe[mechanism]
    pick = lambda key: spec[key][repeat % len(spec[key])]
    if mechanism == 'slip':
        args = ['--held-weak-start', pick('start_carry_frame'), '--held-weak-frames', pick('frames'),
                g['weak_option'], pick(g['weak'])]
        if 'force_world_N' in spec:  # optional load jerk through the object origin during the weak window (no lever arm)
            args += ['--held-force-world-n', *pick('force_world_N'), '--held-force-offset-m', 0, 0, 0,
                     '--held-force-start', pick('start_carry_frame'), '--held-force-frames', pick('force_frames')]
        return args
    if mechanism == 'twist':
        args = ['--held-force-world-n', *pick('force_world_N'), '--held-force-offset-m', *pick('offset_world_m'),
                '--held-force-start', pick('start_carry_frame'), '--held-force-frames', pick('frames')]
        if g['weak'] in spec:
            args += ['--held-weak-start', pick('start_carry_frame'), '--held-weak-frames', pick('weak_frames'),
                     g['weak_option'], pick(g['weak'])]
        return args
    return [g['first_option'], pick(g['first']), '--regrasp-lift-check-m', spec.get('lift_check_m', .02)]


def placement_offset(config, repeat):
    offsets=config.get('repeat_target_offsets_m')
    if offsets is None:return .003*repeat,-.002*repeat
    if (not isinstance(offsets,list) or not offsets or repeat>=len(offsets) or
        any(not isinstance(v,list) or len(v)!=2 or any(type(x) not in (int,float) or not math.isfinite(x) for x in v) for v in offsets)):
        raise ValueError('Require a finite XY placement offset for every selected repetition')
    return tuple(offsets[repeat])


RETREAT_KEPT_FRAMES=90  # >= the 60-frame final-rest window checked after release


def bounded_interval(config, start, stop, records, scenario, trim_retreat=False):
    limit=config.get('maximum_clip_frames')
    if limit is None:return start,stop
    if type(limit) is not int or limit<=0:raise ValueError('Invalid clip duration bound')
    if stop-start<=limit:return start,stop
    if trim_retreat:
        # Two grasp attempts (regrasp) lengthen the task itself; drop only the tail of the final retreat.
        retreat=[i for i in range(start,stop) if records[i]['phase']=='retreat']
        if retreat and retreat[-1]==stop-1 and start+limit>=retreat[0]+RETREAT_KEPT_FRAMES:
            return start,start+limit
        raise ValueError('Duration bound would remove task evidence or the final retreat')
    proposed=stop-limit
    descents=[i for i,r in enumerate(records) if r['phase']=='descend']
    if scenario!='grasp_transport' or not descents or proposed>descents[0]-30 or any(r['phase']!='approach' for r in records[start:proposed]):
        raise ValueError('Duration bound would remove task evidence or required approach')
    return proposed,stop


class OmyAdapter:
    def __init__(self, config):
        self.config=config

    def camera_parameters(self, episode):
        from .cameras import resolve_camera
        return resolve_camera(self.config['camera'],episode.get('camera_view'))

    def capture_command(self, episode, output, lighting_file):
        c=self.config; s=c['objects'][episode['object']]; repeat=episode['repeat']
        # Object-relative differences distinguish physical repeats beyond seed.
        dx,dy=placement_offset(c,repeat)
        origin=s.get('diversity_target_xy_m',[.22,-.16]) if 'design' in episode else [.22,-.16]
        if not isinstance(origin,list) or len(origin)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in origin):
            raise ValueError('Expected finite diversity_target_xy_m coordinates')
        x,y=origin[0]+dx,origin[1]+dy
        if episode['scenario']=='grasp_transport':x+=.002;y+=.002
        if episode['scenario']=='release_retreat':x+=.003;y-=.004
        camera=self.camera_parameters(episode)
        eye=camera['eye']; z=s['rest_root_z_m']
        cmd=[c['python'],'scripts/render_omy_expansion.py','--scene',c['scene'],
             '--output',str(output),'--frames','540','--export-observations',
             '--upright-target','--upright-axis',s['upright_axis'],'--upright-angle',s['upright_angle_deg'],
             '--target-yaw',s['target_yaw_deg'],'--target-x',x,'--target-y',y,
             '--target-usd','https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/Props/YCB/Axis_Aligned/'+s['asset'],
             '--target-mass',s['mass_kg'],'--collision-approximation',s['collision'],
             '--seed',episode['physics_seed'],'--appearance-seed',episode['variants'][0]['appearance_seed'],
             '--lighting-config',str(lighting_file),'--camera-eye',*eye,'--camera-look',*camera['look'],'--no-gif']
        cmd+=['--synchronized-capture']
        if c.get('enable_self_collisions'):cmd+=['--enable-self-collisions']
        if episode['scenario']=='relative_motion_push':
            k=repeat%len(PUSH['frames']);f=PUSH['camera_fraction'];mass=s['mass_kg']*s.get('push_force_scale',1.)
            cmd+=['--occlusion-probe','--occlusion-centre-x',x+f*(eye[0]-x),
                  '--occlusion-y',y+f*(eye[1]-y),'--occlusion-z',z+f*(eye[2]-z),
                  '--occlusion-amplitude',-.09-.005*repeat,'--occlusion-clearance-rise',.08+.005*repeat,
                  '--occlusion-cycle-frames',150+15*repeat,
                  '--disturbance-force-world-n',mass*PUSH['force_per_kg'][k][0],mass*PUSH['force_per_kg'][k][1],0,
                  '--disturbance-start-frame',PUSH['start_frame'],'--disturbance-frames',PUSH['frames'][k]]
        elif episode['scenario'] in ('full_occlusion_short','full_occlusion_long'):
            kind=episode['scenario'].rsplit('_',1)[1];cycle=full_occlusion_cycle(episode['object'],kind,repeat)
            amp=FULL_OCCLUSION_AMPLITUDE[repeat%6];rise=FULL_OCCLUSION_RISE[repeat%6]
            if episode['object']=='cylinder':amp=-max(abs(amp),.10)  # Nov 29: smaller amplitudes left the clear pose occluding
            if episode['object']=='asymmetric':amp,rise=-.20,.16
            f=FULL_OCCLUSION_CAMERA_FRACTION
            cmd[cmd.index('--frames')+1]=str(occlusion_frames(cycle))
            cmd+=['--occlusion-probe','--occlusion-centre-x',x+f*(eye[0]-x),
                  '--occlusion-y',y+f*(eye[1]-y),'--occlusion-z',z+f*(eye[2]-z),
                  '--occlusion-amplitude',amp,'--occlusion-clearance-rise',rise,'--occlusion-cycle-frames',cycle,
                  '--occlusion-cycle-override',cycle,'--occlusion-gripper-close',0.,
                  '--occlusion-lead-frames',OCCLUSION_LEAD]  # lead frames stay in the noncontact_sweep phase (task A)  # open fingers: wider silhouette
        elif episode['scenario']=='partial_occlusion':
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
            if MECHANISM.get(episode['scenario']) in ('slip','twist','regrasp'):
                cmd+=failed_grasp_arguments(s.get('failed_grasp'),MECHANISM[episode['scenario']],repeat)
        if 'design' in episode:
            cmd+=['--design-config',output.parent/'design.json','--ik-gain',c.get('diversity_ik_gain',1.)]
            if c.get('diversity_staged_descent',True):cmd+=['--staged-descent']
            if 'diversity_arm_stiffness' in c:
                cmd+=['--arm-stiffness',c['diversity_arm_stiffness'],'--arm-damping',c['diversity_arm_damping']]
            if 'diversity_gripper_max_torque_Nm' in s:
                cmd+=['--gripper-max-torque',s['diversity_gripper_max_torque_Nm']]
            if 'diversity_start_joint_positions_rad' in c:
                cmd+=['--start-joints-rad',*c['diversity_start_joint_positions_rad'],
                      '--preposition-frames',c['diversity_preposition_frames']]
        return list(map(str,cmd))

    def select_interval(self, episode, records):
        if episode['scenario'] in ('partial_occlusion','relative_motion_push'):
            if len(records)!=540:raise ValueError('Incomplete occlusion capture')
            return 300,540
        if episode['scenario'] in ('full_occlusion_short','full_occlusion_long'):
            sweep=[i for i,r in enumerate(records) if r['phase']=='noncontact_sweep']
            if not sweep or sweep[0]!=OCCLUSION_PREROLL or sweep[-1]!=len(records)-1:raise ValueError('Incomplete occlusion capture')
            return OCCLUSION_PREROLL,len(records)
        phases={name:[i for i,r in enumerate(records) if r['phase']==name]
                for name in ('descend','close','carry','retreat')}
        if not all(phases.values()):raise ValueError('Missing manipulation phases')
        grasping=DELIVERED[episode['scenario']] in ('grasp_transport','relative_motion')
        start=max(1,phases['descend'][0]-60) if grasping else phases['carry'][-1]-29
        if 'design' in episode and grasping:
            warmup=[i for i,r in enumerate(records) if r['phase']=='preposition']
            if warmup:start=max(start,warmup[-1]+1)
        if start<1:raise ValueError('Missing measured preceding state')
        return bounded_interval(self.config,start,len(records),records,'grasp_transport' if grasping else episode['scenario'],
                                trim_retreat=episode['scenario']=='relative_motion_regrasp')

    def prerequisites(self):
        c=self.config
        paths=[c['python'],c['scene'],'outputs/omy_robot_geometry_001/manifest.json',
               'outputs/omy_physics_inventory_001/physics_inventory.json']
        for s in c['objects'].values():paths.extend([s['model']+'/object.obj',s['model_audit']+'/report.json'])
        return paths

    def geometry_arguments(self, raw):
        return ['--robot-model',self.config.get('robot_model','outputs/omy_robot_geometry_001'),
                '--inventory',self.config.get('inventory','outputs/omy_physics_inventory_001/physics_inventory.json')]

    def validate_episode(self, episode):
        placement_offset(self.config,episode['repeat'])
        if type(self.config.get('diversity_staged_descent',True)) is not bool:raise ValueError('Staged descent setting must be boolean')
        if type(self.config.get('enable_self_collisions',False)) is not bool:raise ValueError('Self-collision setting must be boolean')
        if episode['robot']!='omy' or episode['object'] not in self.config['objects']:
            raise ValueError('Episode does not match the OMY capture configuration')
        if 'design' in episode:
            from .diversity import validate_design
            validate_design(episode['design'])
        self.camera_parameters(episode)


class FrankaPandaAdapter(OmyAdapter):
    """Native Panda drive control; every generated sample still needs all gates."""
    arm_joints=tuple(f'panda_joint{i}' for i in range(1,8))
    finger_joints=('panda_finger_joint1','panda_finger_joint2')
    base_link='panda_link0'
    hand_link='panda_hand'
    finger_links=('panda_leftfinger','panda_rightfinger')

    def camera_parameters(self, episode):
        from .cameras import resolve_camera
        base=self.config.get('camera',{'eye':[.9,-.9,2.6],'look':[.25,0.,1.25]})
        return resolve_camera(base,episode.get('camera_view'))

    def validate_episode(self, episode):
        placement_offset(self.config,episode['repeat'])
        opening=self.config.get('occlusion_finger_opening_m',.005)
        if type(opening) not in (int,float) or not math.isfinite(opening) or not 0<opening<=.04:
            raise ValueError('Occlusion finger opening must be in (0,0.04] metres')
        tail=self.config.get('retreat_tail_frames',90)
        if type(tail) is not int or tail<60:raise ValueError('Retreat requires at least 60 recovery frames')
        if type(self.config.get('enable_self_collisions',False)) is not bool:raise ValueError('Self-collision setting must be boolean')
        if episode['robot']!='franka_panda' or episode['object'] not in self.config.get('objects',{}):
            raise ValueError('Object has no Franka capture configuration')
        if self.config.get('robot')!='franka_panda':
            raise ValueError('Explicit Franka capture configuration required')
        if 'design' in episode:
            from .diversity import validate_design
            validate_design(episode['design'])
        self.camera_parameters(episode)

    def capture_command(self, episode, output, lighting_file):
        self.validate_episode(episode)
        c=self.config;obj=c['objects'][episode['object']];repeat=episode['repeat']
        dx,dy=placement_offset(c,repeat)
        release=episode['scenario']=='release_retreat'
        cmd=[c['python'],'scripts/qualify_franka_tasks.py',
            '--asset',c['asset'],'--scene',c['scene'],'--model',obj['model'],
            '--output',output,'--scenario',episode['scenario'],
            '--seed',episode['physics_seed'],'--appearance-seed',episode['variants'][0]['appearance_seed'],
            '--lighting-config',lighting_file,'--target-xy',.45+dx+.003*release,-.10+dy-.004*release,
            '--occlusion-offset',c.get('occlusion_offset_m',.035),
            '--occlusion-finger-opening',c.get('occlusion_finger_opening_m',.005),
            '--retreat-tail-frames',c.get('retreat_tail_frames',90)]
        # Objects beyond the workstation box (2026-12-08): YCB asset, pose, mass and grasp.
        if 'asset' in obj:
            cmd+=['--target-usd','https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/Props/YCB/Axis_Aligned/'+obj['asset']]
        for key,option in [('mass_kg','--target-mass'),('target_yaw_deg','--target-yaw'),('upright_axis','--upright-axis'),
                           ('upright_angle_deg','--upright-angle'),('collision','--collision-approximation'),
                           ('grasp_height_m','--grasp-height'),('grasp_yaw_deg','--grasp-yaw')]:
            if key in obj:cmd+=[option,obj[key]]
        scenario=episode['scenario']
        if scenario=='relative_motion_push':
            k=repeat%len(PUSH['frames']);mass=obj.get('mass_kg',.1)*obj.get('push_force_scale',1.)
            cmd+=['--disturbance-force-world-n',mass*PUSH['force_per_kg'][k][0],mass*PUSH['force_per_kg'][k][1],0,
                  '--disturbance-start-frame',c.get('push_sweep_frame',50),'--disturbance-frames',PUSH['frames'][k]]
            if 'push_occlusion_offset_m' in c:cmd[cmd.index('--occlusion-offset')+1]=str(c['push_occlusion_offset_m'])
            if 'push_occlusion_cycle_frames' in c:cmd+=['--occlusion-cycle-override',c['push_occlusion_cycle_frames']]
        elif scenario=='partial_occlusion' and 'partial_occlusion_offset_m' in c:
            # At the default 0.025 m the Panda hand left >= 64% visible (needs <= 60% for 15 frames); earlier
            # cohort retries passed at 0.015 m (0.56) and 0.005 m (0.50, pause_reverse).
            cmd[cmd.index('--occlusion-offset')+1]=str(c['partial_occlusion_offset_m'])
            # Centred (5 mm) the closed hand still left ~60% of the marker and banana visible (test2_franka_002):
            # open the fingers part way for a wider silhouette; full occlusion opens them to 0.04 m.
            # Open fingers (20 mm) helped the box but let the thin marker show through the gap (0.69 visible,
            # test2_franka_003); turning the hand along the object's long axis, as full occlusion does, is the next try.
            if 'partial_occlusion_finger_opening_m' in c:
                cmd[cmd.index('--occlusion-finger-opening')+1]=str(c['partial_occlusion_finger_opening_m'])
            if c.get('partial_occlusion_hand_yaw_deg') is not None:cmd+=['--grasp-yaw',c['partial_occlusion_hand_yaw_deg']]
        elif scenario in ('full_occlusion_short','full_occlusion_long'):
            cycle=self.occlusion_cycle(episode)
            cmd[cmd.index('--occlusion-offset')+1]='0'  # occluder centred on the camera ray
            cmd[cmd.index('--occlusion-finger-opening')+1]='0.04'  # open fingers: wider silhouette
            # Hand's long axis along the object's long axis. Per-kind override; null keeps the object's grasp yaw:
            # at yaw 0 the short sweep's hand lagged its target and never reached the ray (franka_005c, 54 mm off).
            kind=scenario.rsplit('_',1)[1]
            yaw=c.get('full_occlusion_hand_yaw_deg_by_kind',{}).get(kind,c.get('full_occlusion_hand_yaw_deg',0.))
            if yaw is not None:cmd+=['--grasp-yaw',yaw]
            cmd+=['--occlusion-cycle-override',cycle,'--occlusion-lead-frames',OCCLUSION_LEAD,
                  '--sweep-frames',self.sweep_frames(episode),'--occlusion-ray-fraction',c.get('full_occlusion_ray_fraction',.14)]
            # Overhead, the forearm hid the object at the clear end: sweep toward the base, well off the ray.
            x,y=.45+dx,-.10+dy;norm=math.hypot(x,y)
            cmd+=['--occlusion-side-xy',-x/norm,-y/norm,'--occlusion-clear-min-m',c.get('full_occlusion_clear_min_m',.18)]
        elif scenario=='hidden_grasp' and 'hidden_grasp_approach_offset_m' in c:
            # From overhead the hovering hand hid the object at clip start; approach from the base side.
            x,y=.45+dx,-.10+dy;norm=math.hypot(x,y);d=c['hidden_grasp_approach_offset_m']
            cmd+=['--approach-offset-xy',-d*x/norm,-d*y/norm]
        elif MECHANISM.get(scenario) in ('slip','twist','regrasp'):
            cmd+=failed_grasp_arguments(obj.get('failed_grasp'),MECHANISM[scenario],repeat,robot='franka_panda')
            if scenario=='relative_motion_regrasp':
                cmd+=['--frames',2100,'--regrasp-first-min-opening',obj['failed_grasp']['regrasp'].get('first_min_opening_m',0.)]  # two grasp attempts
        if 'design' in episode:cmd+=['--design-config',output.parent/'design.json']
        if c.get('enable_self_collisions'):cmd+=['--enable-self-collisions']
        if 'camera_view' in episode or 'camera' in c:
            camera=self.camera_parameters(episode)
            cmd+=['--camera-eye',*camera['eye'],'--camera-look',*camera['look']]
        return list(map(str,cmd))

    def geometry_arguments(self, raw):
        return ['--robot-model',self.config['robot_model'],'--inventory',raw/'joint_inventory.json']

    def occlusion_cycle(self, episode):
        model={k:tuple(v) for k,v in self.config.get('full_occlusion_model',{}).items()} or None
        return full_occlusion_cycle(episode['object'],episode['scenario'].rsplit('_',1)[1],episode['repeat'],model)

    def sweep_frames(self, episode):
        if episode['scenario'] in ('full_occlusion_short','full_occlusion_long'):
            # Sweep clear at 7/8 of the cycle, then >= 3 s; same rule as OMY without its preroll.
            return OCCLUSION_LEAD+max(240,round(self.occlusion_cycle(episode)*.875)+90)
        return 360

    def select_interval(self, episode, records):
        if episode['scenario'] in ('partial_occlusion','relative_motion_push','full_occlusion_short','full_occlusion_long'):
            indices=[i for i,r in enumerate(records) if r['phase']=='noncontact_sweep']
            if not indices or len(indices)!=self.sweep_frames(episode) or indices!=list(range(indices[0],indices[-1]+1)):
                raise ValueError('Incomplete noncontact sweep')
            if indices[0]<1:raise ValueError('Missing preceding measured state')
            return indices[0],indices[-1]+1
        if episode['scenario']=='release_retreat':
            for phase in ('carry','place','release','retreat'):
                if not any(r['phase']==phase for r in records):raise ValueError('Missing manipulation phases')
            start=next(i for i,r in enumerate(records) if r['phase']=='carry')
            if start<1:raise ValueError('Missing preceding measured state')
            return start,len(records)
        if episode['scenario']=='relative_motion_regrasp':
            # Two Panda grasp attempts plus place/release/retreat exceed 900 frames: start just before the first
            # close and allow regrasp_maximum_clip_frames (ending at the carry broke the final-rest check).
            phases={name:[i for i,r in enumerate(records) if r['phase']==name] for name in ('close','reopen','carry','retreat')}
            if not all(phases.values()):raise ValueError('Missing regrasp phases')
            start=phases['close'][0]-45
            if start<1:raise ValueError('Missing measured preceding state')
            return bounded_interval(dict(self.config,maximum_clip_frames=self.config.get('regrasp_maximum_clip_frames',900)),
                                    start,len(records),records,'grasp_transport',trim_retreat=True)
        return super().select_interval(episode,records)

    def prerequisites(self):
        c=self.config
        return [c['python'],c['asset'],c['scene'],c['robot_model']+'/manifest.json',
                *[s[key]+'/'+file for s in c['objects'].values()
                  for key,file in [('model','object.obj'),('model_audit','report.json')]]]


def get_adapter(robot, config):
    configured=config.get('robot','omy')
    if configured!=robot:raise ValueError('Plan robot and capture configuration disagree')
    if robot=='omy':return OmyAdapter(config)
    if robot=='franka_panda':return FrankaPandaAdapter(config)
    raise ValueError('Unknown robot adapter')
