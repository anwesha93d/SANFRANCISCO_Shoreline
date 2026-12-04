"""Add two styled cyclists and a future-data glass wall to the future scene.

Run in Composer, paused, with the future waterfront open. Existing water and
projection samples, other riders and all original scene elements are retained.
The rider motion is illustrative, not a physics/collision simulation.
"""
import importlib.util
import math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,UsdSkel,Vt

HERE=Path(__file__).resolve().parent
RIDER_HELPER=HERE/'future_sidewalk_cyclist_and_skater.py'
CYCLIST=HERE/'rider_assets'/'cyclist.usdc'
FONT=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Present\scripts\clarify_2026_water_display.py')
ROOT='/Future_Extra_Cyclists_And_Side_Display_20261129'
WATER='/World/Water'
EDGE='/Future_Side_Pavement_Glass_20261128/Glass_0'
ORIGINAL='/Future_Broad_Sidewalk_Riders_20261129'

def load_module(path,name):
    if not path.is_file():raise RuntimeError('Required project file is missing: '+str(path))
    spec=importlib.util.spec_from_file_location(name,str(path));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def need(stage,path):
    p=stage.GetPrimAtPath(path)
    if not p:raise RuntimeError('Required scene element missing: '+path)
    return p

def mat(stage,path,color,opacity=1.,emission=0.,metal=0.):
    m=UsdShade.Material.Define(stage,path);sh=UsdShade.Shader.Define(stage,path+'/Surface');sh.CreateIdAttr('UsdPreviewSurface')
    sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    sh.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(float(opacity))
    sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.35)
    sh.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(float(metal))
    sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(c*emission for c in color)))
    m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m

def cube(stage,path,pos,size,material):
    p=UsdGeom.Cube.Define(stage,path);p.CreateSizeAttr(1);p.AddTranslateOp().Set(Gf.Vec3d(*pos));p.AddScaleOp().Set(Gf.Vec3f(*size))
    UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(material);return p

def mesh(stage,path,points,counts,indices,material):
    p=UsdGeom.Mesh.Define(stage,path);p.CreatePointsAttr(points);p.CreateFaceVertexCountsAttr(counts);p.CreateFaceVertexIndicesAttr(indices)
    p.CreateSubdivisionSchemeAttr('none');p.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(material);return p

def year_at(t,times):
    for i in range(7):
        if t<times[i+1]:return 2030+10*i+10.*(t-times[i])/(times[i+1]-times[i])
    return 2100.

def apply(stage):
    if not stage:raise RuntimeError('Open the future waterfront scene first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(ROOT):
        print('The extra cyclists and side-wall display are already present. No duplicate was made.');return
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
    need(stage,ORIGINAL+'/Cyclist');need(stage,ORIGINAL+'/Skateboarder')
    water=need(stage,WATER);wa=water.GetAttribute('xformOp:translate');times=list(wa.GetTimeSamples()) if wa else []
    start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
    if len(times)!=9 or abs(times[0]-start)>.01 or abs(times[-1]-end)>.01:raise RuntimeError('The existing future water timeline differs from the expected eight projection steps and hold.')
    water_values=[wa.Get(t) for t in times];base_y=float(water_values[0][1])
    if any(float(water_values[i+1][1])<float(water_values[i][1])-.01 for i in range(8)):raise RuntimeError('Unexpected future water animation; no changes made.')
    edge=need(stage,EDGE);points=edge.GetAttribute('points').Get()
    if not points or len(points)!=98:raise RuntimeError('The side promenade glass edge is not the expected shape.')
    edge_matrix=UsdGeom.XformCache(Usd.TimeCode(start)).GetLocalToWorldTransform(edge)
    line=[edge_matrix.Transform(Gf.Vec3d(points[i*2+1])) for i in range(49)]
    if max(p[1] for p in line)-min(p[1] for p in line)>.2:raise RuntimeError('Side promenade edge is not level.')
    if not CYCLIST.is_file():raise RuntimeError('The existing cyclist asset is missing: '+str(CYCLIST))
    asset=Usd.Stage.Open(str(CYCLIST));animation=UsdSkel.Animation(asset.GetPrimAtPath('/Rider/Rig/Rig/RigAction')) if asset else None
    if not animation or len(animation.GetRotationsAttr().GetTimeSamples())<40:raise RuntimeError('The original cycling animation is missing.')
    helper=load_module(RIDER_HELPER,'future_sidewalk_route_helper');font=load_module(FONT,'future_side_display_font')
    sample=helper.sidewalk_sampler(stage)
    # Parallel paths, offset longitudinally from both existing riders.
    specs=(('Cyclist_Teal',-300.,1550.,350.,(.055,.31,.29),(.20,.50,.46)),
           ('Cyclist_Terracotta',-1400.,450.,700.,(.48,.18,.10),(.82,.72,.55)))
    profiles={}
    for name,x0,x1,z,outfit,bike in specs:
        data=[]
        for i in range(81):
            x=x0+(x1-x0)*i/80.;back,front=sample(x-61,z),sample(x+61,z)
            data.append(((back+front)*.5,math.degrees(-math.atan2(front-back,122.))))
        profiles[name]=data
    before=layer.ExportToString()
    try:
        UsdGeom.Xform.Define(stage,ROOT)
        for name,x0,x1,z,outfit,bike in specs:
            path=ROOT+'/'+name;root=UsdGeom.Xform.Define(stage,path);move=root.AddTranslateOp();root.AddRotateYOp().Set(90.);pitch=root.AddRotateXOp()
            actor=UsdGeom.Xform.Define(stage,path+'/Asset');actor.AddRotateXOp().Set(-90.);actor.AddScaleOp().Set(Gf.Vec3f(100,100,100))
            actor.GetPrim().GetReferences().AddReference(str(CYCLIST).replace('\\','/'))
            target=UsdSkel.Animation(need(stage,path+'/Asset/Rig/Rig/RigAction'));rot=target.GetRotationsAttr()
            outfitmat=mat(stage,path+'/Looks/Outfit',outfit);bikemat=mat(stage,path+'/Looks/Bike',bike,metal=.45)
            helmetmat=mat(stage,path+'/Looks/Helmet',(.12,.16,.18) if name.endswith('Teal') else (.79,.77,.68))
            shoes=mat(stage,path+'/Looks/Shoes',(.12,.15,.16) if name.endswith('Teal') else (.31,.19,.13))
            UsdShade.MaterialBindingAPI.Apply(need(stage,path+'/Asset/Rig/Outfit_original/Mesh_001')).Bind(outfitmat)
            UsdShade.MaterialBindingAPI.Apply(need(stage,path+'/Asset/Rig/Shoes/Mesh_004')).Bind(shoes)
            for i in range(6):
                group=need(stage,path+'/Asset/Frame_%d'%i)
                for p in Usd.PrimRange(group):
                    if p.IsA(UsdGeom.Mesh):UsdShade.MaterialBindingAPI.Apply(p).Bind(bikemat)
            # Head remains steady in the existing pedal clip; fit each helmet
            # to its head position in the cyclist asset's own meter units.
            helmet=UsdGeom.Sphere.Define(stage,path+'/Asset/RiderHelmet');helmet.CreateRadiusAttr(.11)
            helmet.AddTranslateOp().Set(Gf.Vec3d(0.,-.165,1.745));helmet.AddScaleOp().Set(Gf.Vec3f(1.,1.1,.62));UsdShade.MaterialBindingAPI.Apply(helmet.GetPrim()).Bind(helmetmat)
            pedals=[]
            for part in ('Pedal_Left','Pedal_Right'):
                a=need(stage,path+'/Asset/'+part).GetAttribute('xformOp:translate');src=asset.GetPrimAtPath('/Rider/'+part).GetAttribute('xformOp:translate');pedals.append((a,src))
            wheels=[UsdGeom.Xformable(need(stage,path+'/Asset/'+part)).AddRotateXOp(opSuffix='rolling') for part in ('Rear_Wheel','Front_Wheel')]
            for t in sorted(set([start,end]+[start+i*5. for i in range(int((end-start)/5.)+1)])):
                q=(t-start)/(end-start);x=x0+(x1-x0)*q;u=q*80;j=min(79,int(u));mix=u-j;profile=profiles[name]
                y=profile[j][0]*(1-mix)+profile[j+1][0]*mix;slope=profile[j][1]*(1-mix)+profile[j+1][1]*mix
                move.Set(Gf.Vec3d(x,y,z),Usd.TimeCode(t));pitch.Set(float(slope),Usd.TimeCode(t))
                distance=x-x0;phase=(distance/120.*48.)%48.;rot.Set(animation.GetRotationsAttr().Get(Usd.TimeCode(phase)),Usd.TimeCode(t))
                for a,src in pedals:a.Set(src.Get(Usd.TimeCode(phase)),Usd.TimeCode(t))
                for wheel in wheels:wheel.Set(float(math.degrees(distance/33.)),Usd.TimeCode(t))
        wall=ROOT+'/SideWall';UsdGeom.Scope.Define(stage,wall)
        glass=mat(stage,wall+'/Looks/Glass',(.30,.55,.62),.22);frame=mat(stage,wall+'/Looks/Frame',(.16,.24,.27),metal=.4)
        cyan=mat(stage,wall+'/Looks/Cyan',(.07,.72,.8),emission=.65);white=mat(stage,wall+'/Looks/White',(.78,.92,.91),emission=.25)
        dark=mat(stage,wall+'/Looks/DisplayGlass',(.012,.035,.045),.70);amber=mat(stage,wall+'/Looks/Reading',(1.,.63,.10),emission=.7)
        # Above-pavement wall follows the existing curved waterfront edge.
        verts=[]
        for p in line:verts.extend([Gf.Vec3f(p[0],p[1]+2,p[2]+6),Gf.Vec3f(p[0],p[1]+105,p[2]+6)])
        inds=[]
        for i in range(48):inds.extend([2*i,2*i+1,2*i+3,2*i+2])
        mesh(stage,wall+'/Glass',Vt.Vec3fArray(verts),Vt.IntArray([4]*48),Vt.IntArray(inds),glass)
        for i in range(0,49,4):
            p=line[i];cube(stage,wall+'/Post_%02d'%i,(p[0],p[1]+53.5,p[2]+6),(3,103,3),frame)
        # Slim continuous strips sit at the top and foot of the glass.
        for level,which,material in ((103,'Top',frame),(4,'DataLine',cyan)):
            v=[]
            for p in line:v.extend([Gf.Vec3f(p[0],p[1]+level-1,p[2]+8),Gf.Vec3f(p[0],p[1]+level+1,p[2]+8)])
            mesh(stage,wall+'/'+which,Vt.Vec3fArray(v),Vt.IntArray([4]*48),Vt.IntArray(inds),material)
        center=line[24];cx,base,cz=float(center[0]),float(center[1]),float(center[2])+10.
        cube(stage,wall+'/Readout_Back',(cx,base+65,cz),(390,76,1.5),dark)
        def label(name,text,x,y,unit,material):
            p,c,i=font.geometry(text,cx+x,base+y,cz+2.,unit);mesh(stage,wall+'/'+name,p,c,i,material)
        label('Title','SAN FRANCISCO SEA LEVEL',-180,93,1.8,cyan)
        label('YearLabel','YEAR',-175,76,1.6,white)
        label('RiseLabel','RISE SINCE 2030  CM',-70,76,1.6,white)
        label('Note','INTERMEDIATE HIGH PROJECTION',-175,38,1.4,white)
        segments={'a':(0,6,9,1.3),'b':(4.5,3,1.3,6),'c':(4.5,-3,1.3,6),'d':(0,-6,9,1.3),'e':(-4.5,-3,1.3,6),'f':(-4.5,3,1.3,6),'g':(0,0,9,1.3)}
        digits={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgecd','7':'abc','8':'abcdefg','9':'abfgcd'}
        readers={}
        for group,x0 in (('Year',-165),('Rise',-45)):
            for i in range(4):
                for seg,(x,y,w,h) in segments.items():
                    p=cube(stage,wall+'/%s_%d_%s'%(group,i,seg),(cx+x0+i*17+x,base+58+y,cz+2.),(w,h,1.),amber if group=='Rise' else cyan)
                    readers[group,i,seg]=UsdGeom.Imageable(p.GetPrim()).GetVisibilityAttr()
        cube(stage,wall+'/DecimalPoint',(cx-2.5,base+52.,cz+2.),(2,2,1),amber)
        last={}
        # Hold unchanged segments, author only transitions to keep playback light.
        for t in range(int(math.ceil(start)),int(math.floor(end))+1):
            rise=max(0.,float(wa.Get(Usd.TimeCode(t))[1])-base_y);reading=min(9999,int(round(rise*10)))
            vals={'Year':'%04d'%int(year_at(t,times)+1e-8),'Rise':'%04d'%reading}
            for group,text in vals.items():
                for i,ch in enumerate(text):
                    for seg in segments:
                        key=(group,i,seg);state=seg in digits[ch]
                        if key not in last:
                            readers[key].Set('inherited' if state else 'invisible');last[key]=state
                        if last[key]!=state or t==int(math.ceil(start)):
                            readers[key].Set('inherited' if state else 'invisible',Usd.TimeCode(t));last[key]=state
        stage.GetPrimAtPath(wall).SetCustomDataByKey('description','Future projection: displayed rise in cm follows the existing animated water height relative to 2030; the year follows its existing decade time samples.')
        if wa.GetTimeSamples()!=times or [wa.Get(t) for t in times]!=water_values:raise RuntimeError('Water data unexpectedly changed.')
        print('Two styled cyclists and the future-data side glass wall are ready. Scene not saved.')
    except Exception:
        if not layer.ImportFromString(before):raise RuntimeError('Rollback failed. Do not save the scene.')
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running this script.')
    apply(omni.usd.get_context().get_stage())
