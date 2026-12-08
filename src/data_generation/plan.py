"""Deterministic parent episodes and derivative variants, allocated before capture."""
import hashlib
import json
from pathlib import Path
from .lighting import validate_lighting

SCENARIOS = {'partial_occlusion': 'A', 'grasp_transport': 'B', 'release_retreat': 'C',
             # 2026-12-08 tracking request. Plan-level variants; the delivered label (DELIVERED) stays the
             # tracker's existing scenario name, and the variant is recorded as its mechanism.
             'relative_motion_push': 'A',        # arm sweeps past without contact; an external pulse moves the object
             'relative_motion_slip': 'B',        # failed grasp: object slides along the fingers while carried
             'relative_motion_twist': 'B',       # failed grasp: object rotates in the closed fingers while carried
             'relative_motion_regrasp': 'B',     # failed grasp: object drops to the table and is grasped again
             'full_occlusion_short': 'A',        # stationary object fully hidden for at most 1 s
             'full_occlusion_long': 'A',         # stationary object fully hidden for at least 3 s
             'hidden_grasp': 'B'}                # grasp/transport seen from above while the gripper covers the object
DELIVERED = {name: name.rsplit('_', 1)[0] if name.startswith(('relative_motion_', 'full_occlusion_')) else
             ('grasp_transport' if name == 'hidden_grasp' else name) for name in SCENARIOS}
MECHANISM = {name: name.rsplit('_', 1)[1] for name in SCENARIOS if name.startswith(('relative_motion_', 'full_occlusion_'))}
MECHANISM['hidden_grasp'] = 'hidden'
# Allowed (role, split) pairs. test2 is the second held-out test set: never trained on, opened once.
SPLITS = {('development', 'train'), ('evaluation', 'validation'), ('evaluation', 'test2')}


def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def build_plan(config):
    if config.get('version')==3:return build_viewpoint_plan(config)
    if config.get('version')==2:return build_diversity_plan(config)
    required = {'version','role','robot','objects','scenarios','repetitions','seed','split','lighting'}
    if set(config)!=required or config['version']!=1:
        raise ValueError('Unknown or missing generation plan fields')
    if (config['role'],config['split']) not in SPLITS:
        raise ValueError('Require development/train or explicitly reserved evaluation/validation or evaluation/test2 data')
    if config['robot'] not in ('omy','franka_panda'):
        raise ValueError('Unknown robot adapter')
    for key, supported in [('objects',{'box','cylinder','asymmetric'}),('scenarios',set(SCENARIOS))]:
        values=config[key]
        if not isinstance(values,list) or not values or len(set(values))!=len(values) or not set(values)<=supported:
            raise ValueError('Invalid '+key)
    for key in ('repetitions','seed'):
        if type(config[key]) is not int or config[key]<0:
            raise ValueError('Expected nonnegative integer '+key)
    if not 1<=config['repetitions']<=10 or not 0<=config['seed']<2**31:
        raise ValueError('Qualification repetitions/seed out of range')
    if not isinstance(config['lighting'],list) or not config['lighting']:
        raise ValueError('At least baseline lighting is required')
    for light in config['lighting']:validate_lighting(light)
    if config['lighting'][0] != {'name':'baseline','lights':[]}:
        raise ValueError('First variant must preserve the authored baseline lighting')
    if len({light['name'] for light in config['lighting']})!=len(config['lighting']):
        raise ValueError('Duplicate lighting names')
    episodes=[]
    for obj in config['objects']:
        for scenario in config['scenarios']:
            for repeat in range(config['repetitions']):
                identifier=f"{config['robot']}_{obj}_{scenario}_{repeat:02d}"
                physics_seed=int(fingerprint([config['seed'],identifier])[:8],16)
                parent=f"{physics_seed:08x}_{identifier}"
                episodes.append({'episode_id':identifier,'parent_group_id':parent,
                    'robot':config['robot'],'object':obj,'scenario':scenario,'repeat':repeat,
                    'physics_seed':physics_seed,'split':config['split'],'role':config['role'],
                    'variants':[{'variant_id':f'{identifier}_{i:02d}', 'parent_group_id':parent,
                        'split':config['split'],'appearance_seed':int(fingerprint([parent,i])[:8],16),
                        'lighting':light,'kind':'physical_capture' if i==0 else 'state_replay'}
                        for i,light in enumerate(config['lighting'])]})
    return {'schema_version':1,'plan_sha256':fingerprint(config),'configuration':config,
            'independent_episode_count':len(episodes),
            'video_target_count':sum(len(e['variants']) for e in episodes),
            'episodes':episodes,'status':'planned_not_generated'}


def load_plan(path):
    return build_plan(json.loads(Path(path).read_text()))


def build_diversity_plan(config):
    from .diversity import CONTEXTS,MOTIONS,design_spec
    base=dict(config)
    contexts=base.pop('contexts',None);motions=base.pop('motions',None)
    for values,supported in ((contexts,CONTEXTS),(motions,MOTIONS)):
        if not isinstance(values,list) or not values or len(values)!=len(set(values)) or not set(values)<=set(supported):
            raise ValueError('Invalid diversity factors')
    base['version']=1;original=build_plan(base)
    episodes=[]
    for source in original['episodes']:
        for motion in motions:
            physical_id=source['episode_id']+'_'+motion
            seed=int(fingerprint([config['seed'],physical_id,MOTIONS[motion]])[:8],16)
            parent=f'{seed:08x}_{physical_id}'
            for context in contexts:
                episode=dict(source,episode_id=physical_id+'_'+context,physics_seed=seed,
                    parent_group_id=parent,design=design_spec(context,motion))
                episode['variants']=[dict(v,variant_id=episode['episode_id']+f'_{i:02d}',parent_group_id=parent,
                    appearance_seed=int(fingerprint([parent,context,i])[:8],16)) for i,v in enumerate(source['variants'])]
                episodes.append(episode)
    return dict(schema_version=2,plan_sha256=fingerprint({'configuration':config,'recipes':MOTIONS,'context_version':2}),
        configuration=config,episodes=episodes,status='planned_not_generated',planned_capture_count=len(episodes),
        independent_episode_count=len({e['parent_group_id'] for e in episodes}),
        video_target_count=sum(len(e['variants']) for e in episodes),
        counting_note='Context variants share a physical-recipe group; neither renders nor frames establish statistical independence.')


def build_viewpoint_plan(config):
    from .cameras import VIEWPOINTS,view_spec
    base=dict(config);views=base.pop('viewpoints',None);base['version']=2
    if not isinstance(views,list) or not views or any(not isinstance(v,str) for v in views) or len(set(views))!=len(views) or not set(views)<=set(VIEWPOINTS):
        raise ValueError('Expected unique, known camera viewpoints')
    original=build_diversity_plan(base)
    episodes=[]
    for source in original['episodes']:
        for view in views:
            identifier=source['episode_id']+'_view_'+view
            episode=dict(source,episode_id=identifier,camera_view=view_spec(view))
            # Matched seeds isolate viewpoint as far as simulation permits. These
            # are fresh physical executions, not claims of identical trajectories.
            episode['variants']=[dict(v,variant_id=identifier+f'_{i:02d}') for i,v in enumerate(source['variants'])]
            episodes.append(episode)
    return dict(original,schema_version=3,configuration=config,episodes=episodes,
        plan_sha256=fingerprint({'configuration':config,'base_plan_sha256':original['plan_sha256'],
                                 'camera_recipes':{name:VIEWPOINTS[name] for name in views}}),
        planned_capture_count=len(episodes),video_target_count=sum(len(e['variants']) for e in episodes),
        counting_note='Viewpoints and contexts share conservative physical-recipe groups and splits. Each view requires its own physical and image qualification; planned views are not accepted data.')
