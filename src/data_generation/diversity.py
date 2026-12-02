"""Explicit motion/context factors; versioned recipes, not seed-only diversity."""
import copy
import math

CONTEXTS=('workbench','desk','shelf_backdrop')
MOTIONS={
    'compact':dict(carry_xy_m=[.045,-.04],yaw_deg=30.,lift_m=.10,bend_m=0.,
                   travel_frames=60,carry_frames=150,occlusion_cycle_frames=120,
                   sweep_xy_m=[-.07,.035],clearance_m=.08,retreat_xy_m=[0.,.12]),
    'wide_arc':dict(carry_xy_m=[.09,.055],yaw_deg=-60.,lift_m=.16,bend_m=.04,
                    travel_frames=90,carry_frames=195,occlusion_cycle_frames=180,
                    sweep_xy_m=[-.13,-.045],clearance_m=.12,retreat_xy_m=[.04,.14]),
    'pause_reverse':dict(carry_xy_m=[-.055,.065],yaw_deg=45.,lift_m=.13,bend_m=-.025,
                         travel_frames=120,carry_frames=210,occlusion_cycle_frames=150,
                         sweep_xy_m=[-.10,.065],clearance_m=.10,retreat_xy_m=[-.04,.14]),
}


def design_spec(context,motion):
    if context not in CONTEXTS or motion not in MOTIONS:raise ValueError('Unknown context or motion')
    return dict(version=2,context=context,motion=motion,parameters=copy.deepcopy(MOTIONS[motion]))


def validate_design(spec):
    if spec!=design_spec(spec.get('context'),spec.get('motion')):
        raise ValueError('Design must match its versioned motion recipe')
    return spec


def smooth(value):
    value=max(0.,min(1.,float(value)))
    return value*value*(3-2*value)


def progress(fraction,motion):
    """Includes an actual pause and backward segment in the third recipe."""
    if motion not in MOTIONS:raise ValueError('Unknown motion')
    t=max(0.,min(1.,float(fraction)))
    if motion!='pause_reverse':return smooth(t)
    if t<.35:return .7*smooth(t/.35)
    if t<.50:return .7
    if t<.70:return .7-.35*smooth((t-.50)/.20)
    return .35+.65*smooth((t-.70)/.30)


def displacement(fraction,spec):
    p=progress(fraction,spec['motion']);v=spec['parameters']['carry_xy_m']
    length=math.hypot(*v);bend=spec['parameters']['bend_m']*math.sin(math.pi*p)
    return [p*v[0]-bend*v[1]/length,p*v[1]+bend*v[0]/length],p


def sweep_coverage(fraction,spec):
    # Clear beginning/end, including >=2 s recovery in the fixed 240-frame OMY clip.
    if fraction<.5:return progress((fraction-.125)/.25,spec['motion'])
    return 1-progress((fraction-.625)/.25,spec['motion'])


def apply_context(stage,spec):
    """Procedural background contexts; the validated support geometry stays fixed.

    Props are static colliders behind the task area, not grasp targets. Shelf
    backdrop is deliberately not called in-shelf manipulation.
    """
    validate_design(spec)
    from pxr import UsdGeom,UsdShade,UsdPhysics,Sdf,Gf
    context=spec['context']
    if context=='workbench':return {'context':context,'added_props':[],'support_geometry_changed':False}
    root='/World/Background/DiversityContext'
    if stage.GetPrimAtPath(root):raise ValueError('Context already authored')
    UsdGeom.Xform.Define(stage,root)
    def material(name,color):
        mat=UsdShade.Material.Define(stage,root+'/Materials/'+name)
        shader=UsdShade.Shader.Define(stage,str(mat.GetPath())+'/Shader');shader.CreateIdAttr('UsdPreviewSurface')
        shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
        shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.75)
        mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
        return mat
    wood=material('Wood',(.30,.16,.07));dark=material('Dark',(.035,.045,.055))
    neutral=material('Neutral',(.55,.57,.60));props=[]
    def cube(name,position,size,mat):
        prim=UsdGeom.Cube.Define(stage,root+'/'+name);prim.CreateSizeAttr(1.)
        xf=UsdGeom.Xformable(prim);xf.AddTranslateOp().Set(Gf.Vec3d(*position));xf.AddScaleOp().Set(Gf.Vec3f(*size))
        UsdShade.MaterialBindingAPI.Apply(prim.GetPrim()).Bind(mat)
        UsdPhysics.CollisionAPI.Apply(prim.GetPrim()).CreateCollisionEnabledAttr(True)
        props.append({'path':str(prim.GetPath()),'position_m':position,'size_m':size})
    table=stage.GetPrimAtPath('/World/PackingTable')
    if not table:raise ValueError('Expected validated packing-table support')
    UsdShade.MaterialBindingAPI.Apply(table).Bind(wood if context=='desk' else neutral,
        bindingStrength=UsdShade.Tokens.strongerThanDescendants)
    if context=='desk':
        cube('Monitor',[-.45,-.25,1.15],[.30,.04,.26],dark)
        cube('MonitorStand',[-.45,-.25,1.02],[.08,.12,.052],dark)
        cube('Keyboard',[-.39,-.42,1.01],[.28,.10,.025],neutral)
        cube('Notebook',[-.61,-.40,1.016],[.15,.18,.035],material('Notebook',(.12,.28,.38)))
    else:
        # A compact tabletop bookcase at the left of the workspace stays in view
        # without intersecting the robot's central manipulation corridor.
        for i,y in enumerate((-.55,.05)):cube('Upright'+str(i),[-.55,y,1.20],[.18,.025,.40],wood)
        for level,z in enumerate((1.02,1.18,1.34)):
            cube('Shelf'+str(level),[-.55,-.25,z],[.18,.65,.025],wood)
            for i,y in enumerate((-.48,-.38,-.28,-.18,-.08,.02)):
                color=((.52,.12,.10),(.12,.27,.42),(.45,.36,.12))[(i+level)%3]
                cube(f'Book{level}_{i}',[-.55,y,z+.075],[.13,.055,.12],material(f'BookMat{level}_{i}',color))
    return {'context':context,'added_props':props,'support_geometry_changed':False,
            'scope':'Static background/appearance context; no in-shelf insertion or prop interaction'}
