"""Deterministic parent episodes and derivative variants, allocated before capture."""
import hashlib
import json
from pathlib import Path
from .lighting import validate_lighting

SCENARIOS = {'partial_occlusion': 'A', 'grasp_transport': 'B', 'release_retreat': 'C'}


def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def build_plan(config):
    required = {'version','role','robot','objects','scenarios','repetitions','seed','split','lighting'}
    if set(config)!=required or config['version']!=1:
        raise ValueError('Unknown or missing generation plan fields')
    if config['role']!='development' or config['split']!='train':
        raise ValueError('This qualification runner only produces development/train data')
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
