"""Link present water height and the digital bar to 2026 monthly means.

Run with SanFrancisco_Present.usd open in Omniverse. Blue/yellow/orange are
relative low/middle/high thirds of this CSV's range, not flood warnings.
The stage water baseline is illustrative, not a surveyed datum. Month-to-month
transitions are interpolated for presentation; these means are not tidal data.
"""
from pathlib import Path
import csv,math
from pxr import Usd,UsdGeom,UsdShade,Sdf,Gf,Vt

ROOT='/World/Present_Digital_Glass_Wall'
WATER='/World/Present_Water/Water_Surface'
GROUP=ROOT+'/Level_Colour_Guide_2026'
FONT={'L':['100','100','100','100','111'],'O':['111','101','101','101','111'],
      'W':['101','101','111','111','101'],'M':['101','111','111','101','101'],
      'I':['111','010','010','010','111'],'D':['110','101','101','101','110'],
      'H':['101','101','111','101','101'],'G':['111','100','101','101','111'],
      'R':['110','101','110','101','101'],'E':['111','100','110','100','111'],
      'A':['010','101','111','101','101'],'T':['111','010','010','010','010'],
      'V':['101','101','101','101','010'],'0':['111','101','101','101','111'],
      '2':['111','001','111','100','111'],'6':['111','100','111','101','111'],
      ' ':['000','000','000','000','000']}
COLORS=((.04,.32,1.0),(1.0,.80,.035),(1.0,.27,.025))

def run(stage):
    if not stage:raise RuntimeError('Open SanFrancisco_Present.usd first.')
    root=stage.GetRootLayer()
    if not root.realPath or Path(root.realPath).name.lower()!='sanfrancisco_present.usd':raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=root:raise RuntimeError('Set the present USD root layer as Edit Target.')
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected a Y-up centimetre stage.')
    if stage.GetPrimAtPath(GROUP):raise RuntimeError('The 2026 water and colour update is already present; no duplicate was added.')
    water=stage.GetPrimAtPath(WATER);bar=stage.GetPrimAtPath(ROOT+'/Monthly_Level_Line');wall=stage.GetPrimAtPath(ROOT)
    reference=stage.GetPrimAtPath(ROOT+'/Reference_Average_2026');readings=[stage.GetPrimAtPath(ROOT+'/Reading_%02d'%i) for i in range(11)]
    if not all([water,bar,wall,reference]+readings):raise RuntimeError('The updated 2026 display or present water was not found; run the display correction first.')
    if UsdGeom.Xformable(stage.GetPrimAtPath('/World/Present_Water')).GetOrderedXformOps():raise RuntimeError('The water parent has an unexpected transform.')
    wat=water.GetAttribute('xformOp:translate');level=bar.GetAttribute('xformOp:translate');thickness=bar.GetAttribute('xformOp:scale')
    if not all([wat,level,thickness]) or wat.GetTimeSamples() or thickness.GetTimeSamples():raise RuntimeError('The water or bar has unexpected existing animation; no changes made.')
    w0=wat.Get();p0=level.Get(Usd.TimeCode(0));s0=thickness.Get()
    if w0 is None or p0 is None or s0 is None:raise RuntimeError('The water or bar transforms are incomplete.')
    data_path=Path(root.realPath).parent/'data'/'San_Francisco_water_levels_2026_monthly.csv'
    if not data_path.is_file():raise RuntimeError('The 2026 CSV is missing from the data folder.')
    with data_path.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    if len(rows)!=11:raise RuntimeError('The CSV and display should contain 11 months.')
    values=[]
    for i,row in enumerate(rows):
        if row.get('month')!='2026-%02d'%(i+1) or row.get('vertical_datum')!='MSL' or row.get('datum_epoch')!='1983-2001':raise RuntimeError('Unexpected month or datum in the CSV.')
        v=float(row['mean_water_level_m_relative_to_MSL'])
        stored=readings[i].GetAttribute('userProperties:meanLevelMetres').Get()
        if not math.isfinite(v) or stored is None or abs(stored-v)>1e-8:raise RuntimeError('Display and CSV values differ; no changes made.')
        values.append(v)
    visibility=[UsdGeom.Imageable(p).GetVisibilityAttr() for p in readings]
    frames=sorted(set(t for a in visibility for t in a.GetTimeSamples()))
    if len(frames)!=len(values):raise RuntimeError('Unexpected monthly display timing; no changes made.')
    for i,t in enumerate(frames):
        if [j for j,a in enumerate(visibility) if a.Get(Usd.TimeCode(t))!='invisible'] != [i]:raise RuntimeError('The month labels do not match the expected timeline.')
    end=stage.GetEndTimeCode()
    if end<=frames[-1]:raise RuntimeError('The timeline ends before the final month.')
    lo,hi=min(values),max(values)
    if hi-lo<=1e-9:raise RuntimeError('The dataset has no water-level variation.')
    first=lo+(hi-lo)/3;second=lo+2*(hi-lo)/3
    def color(v):return COLORS[0 if v<first else (1 if v<second else 2)]
    # The bar was originally plotted with January's measurement at frame 0.
    bar_base=p0[1]-values[0]*100.0;water_base=w0[1]
    # Preserve the current scene on an error, including unrelated unsaved edits.
    before=root.ExportToString()
    try:
        UsdGeom.Xform.Define(stage,GROUP)
        def material(name,c):
            m=UsdShade.Material.Define(stage,GROUP+'/'+name);sh=UsdShade.Shader.Define(stage,GROUP+'/'+name+'/Shader');sh.CreateIdAttr('UsdPreviewSurface')
            sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*c));sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*c));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.4)
            m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m,sh
        changing,shader=material('Animated_Bar',color(values[0]))
        static=[material(n,c)[0] for n,c in zip(('Blue_Low','Yellow_Middle','Orange_High'),COLORS)]
        diffuse=shader.GetInput('diffuseColor');emission=shader.GetInput('emissiveColor')
        # Hold monthly averages, then interpolate briefly before the next month.
        for t in level.GetTimeSamples():level.ClearAtTime(t)
        for i,(frame,v) in enumerate(zip(frames,values)):
            c=color(v);bar_pos=type(p0)(p0[0],bar_base+v*100,p0[2]);water_pos=type(w0)(w0[0],water_base+v*100,w0[2])
            next_t=frames[i+1] if i+1<len(frames) else end
            hold=max(frame,next_t-min(15.0,(next_t-frame)*.25)) if i+1<len(frames) else next_t
            for t in (frame,hold):
                level.Set(bar_pos,Usd.TimeCode(t));wat.Set(water_pos,Usd.TimeCode(t));diffuse.Set(Gf.Vec3f(*c),Usd.TimeCode(t));emission.Set(Gf.Vec3f(*c),Usd.TimeCode(t))
        wat.Set(type(w0)(w0[0],water_base+values[0]*100,w0[2]))
        thickness.Set(type(s0)(s0[0],5.0,s0[2]))
        UsdShade.MaterialBindingAPI.Apply(bar).Bind(changing)
        # A compact legend sits below the monthly text, above the animated line.
        pts=UsdGeom.Mesh(readings[0]).GetPointsAttr().Get()
        x=min(p[0] for p in pts); z=pts[0][2]; y=65.0
        txtmat=UsdShade.Material(stage.GetPrimAtPath(ROOT+'/Looks/Subtle_Cyan_Display'))
        if not txtmat:raise RuntimeError('The display text material is missing.')
        def text_mesh(name,text,left,base_y=y):
            points=[];indices=[];unit=3.0
            for ci,ch in enumerate(text):
                for yy,row in enumerate(FONT[ch]):
                    for xx,bit in enumerate(row):
                        if bit!='1':continue
                        px=left+(ci*4+xx)*unit;py=base_y+(4-yy)*unit;k=len(points)
                        points.extend([Gf.Vec3f(px,py,z),Gf.Vec3f(px+unit*.8,py,z),Gf.Vec3f(px+unit*.8,py+unit*.8,z),Gf.Vec3f(px,py+unit*.8,z)]);indices.extend([k,k+1,k+2,k+3])
            mesh=UsdGeom.Mesh.Define(stage,GROUP+'/'+name);mesh.CreatePointsAttr(Vt.Vec3fArray(points));mesh.CreateFaceVertexCountsAttr([4]*(len(indices)//4));mesh.CreateFaceVertexIndicesAttr(indices);mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(txtmat)
        for i,name in enumerate(('LOW','MID','HIGH')):
            start=x+i*100.0;swatch=UsdGeom.Cube.Define(stage,GROUP+'/Key_'+name);swatch.CreateSizeAttr(1);swatch.AddTranslateOp().Set(Gf.Vec3d(start+7,y+6,z));swatch.AddScaleOp().Set(Gf.Vec3f(14,14,1.5));UsdShade.MaterialBindingAPI.Apply(swatch.GetPrim()).Bind(static[i]);text_mesh('Label_'+name,name,start+20)
        text_mesh('Legend_Basis','2026 RELATIVE',x,45.0)
        prim=stage.GetPrimAtPath(GROUP)
        prim.CreateAttribute('userProperties:legend',Sdf.ValueTypeNames.String,custom=True).Set('Blue low / yellow mid / orange high: equal thirds of the observed 2026 monthly range, not flood-warning levels.')
        prim.CreateAttribute('userProperties:waterMeaning',Sdf.ValueTypeNames.String,custom=True).Set('Both water height and line follow monthly means in cm relative to the illustrative stage baseline. Brief interpolations are presentational, not observed tides.')
        prim.CreateAttribute('userProperties:rangeLowCm',Sdf.ValueTypeNames.Double,custom=True).Set(lo*100)
        prim.CreateAttribute('userProperties:rangeHighCm',Sdf.ValueTypeNames.Double,custom=True).Set(hi*100)
        prim.CreateAttribute('userProperties:blueYellowBoundaryCm',Sdf.ValueTypeNames.Double,custom=True).Set(first*100)
        prim.CreateAttribute('userProperties:yellowOrangeBoundaryCm',Sdf.ValueTypeNames.Double,custom=True).Set(second*100)
    except Exception as exc:
        if not root.ImportFromString(before):raise RuntimeError('Could not restore the scene after an error; do not save.') from exc
        raise
    print('Water and coloured bar now follow the 2026 monthly data; transitions are illustrative.')
    print('Blue / yellow / orange represent relative thirds of the 2026 range, not flood warnings.')
    print('Play the timeline to see the water move; review before saving.')

if __name__=='__main__':
    import omni.usd
    run(omni.usd.get_context().get_stage())
