"""Create a subtle rock-aligned glass data wall and match future water lighting.

Run inside Omniverse with SanFrancisco_Present.usd open. The display is keyed
from the 2026 CSV: 0 cm is placed at the present scene water baseline, an
illustrative mapping, not a surveyed elevation. The water itself stays fixed.
November is flagged provisional/partial. Review before manually saving.
"""
import csv, math, shutil
from pathlib import Path
from pxr import Usd, UsdGeom, UsdShade, Sdf, Gf

ROOT='/World/Present_Digital_Glass_Wall'
OLD_WALL='/World/Present_Foundation/Seawall'
WATER='/World/Present_Water/Water_Surface'
WATER_SHADER='/World/Present_Water/Ocean_Material/Shader'
FUTURE_DIR='Scene3_SanFrancisco_Shoreline_Future'
FUTURE_FILE='SanFrancisco_Waterfront_Partial_Working_20261126.usd'
CSV_NAME='San_Francisco_water_levels_2026_monthly.csv'
HDR_NAME='Present_FutureSky_1k.hdr'
FONT={
 '0':['111','101','101','101','111'], '1':['010','110','010','010','111'],
 '2':['111','001','111','100','111'], '3':['111','001','111','001','111'],
 '4':['101','101','111','001','001'], '5':['111','100','111','001','111'],
 '6':['111','100','111','101','111'], '7':['111','001','010','010','010'],
 '8':['111','101','111','101','111'], '9':['111','101','111','001','111'],
 '-':['000','000','111','000','000'], '+':['000','010','111','010','000'],
 '.':['000','000','000','000','010'], '*':['101','010','111','010','101'],
 ' ':['000','000','000','000','000'], 'C':['111','100','100','100','111'],
 'M':['101','111','111','101','101'], 'S':['111','100','111','001','111'],
 'L':['100','100','100','100','111'], 'P':['110','101','110','100','100'],
 'A':['010','101','111','101','101'], 'R':['110','101','110','101','101'],
 'T':['111','010','010','010','010'], 'I':['111','010','010','010','111'],
}

def run(stage):
    if not stage: raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer: raise RuntimeError('Select the present USD root layer as Edit Target.')
    if not layer.realPath or Path(layer.realPath).name.lower()!='sanfrancisco_present.usd': raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected Y-up centimetre stage.')
    if stage.GetPrimAtPath(ROOT): raise RuntimeError('The digital wall already exists; no duplicate was created.')
    world=stage.GetPrimAtPath('/World'); old=stage.GetPrimAtPath(OLD_WALL); water=stage.GetPrimAtPath(WATER); shader=stage.GetPrimAtPath(WATER_SHADER)
    sky=stage.GetPrimAtPath('/Environment/Sky'); sun=stage.GetPrimAtPath('/Environment/DistantLight')
    if not all([world,old,water,shader,sky,sun]): raise RuntimeError('The existing wall, present water, or lighting was not found.')
    project=Path(layer.realPath).parent
    csv_path=project/'data'/CSV_NAME
    if not csv_path.is_file(): raise RuntimeError('Monthly water-level CSV is missing from the data folder.')
    with csv_path.open(encoding='utf-8-sig',newline='') as file:
        raw=list(csv.DictReader(file))
    rows=[]
    for r in raw:
        month=r.get('month',''); value=float(r['mean_water_level_m_relative_to_MSL'])
        if not (len(month)==7 and month.startswith('2026-') and math.isfinite(value)): raise RuntimeError('Unexpected CSV month or water level.')
        partial='partial' in (r.get('measurement_type','')+' '+r.get('quality_status','')).lower() or 'provisional' in r.get('quality_status','').lower()
        rows.append((month,value,partial))
    if len(rows)<2 or rows!=sorted(rows,key=lambda r:r[0]): raise RuntimeError('The 2026 CSV is empty or out of order.')
    future=Usd.Stage.Open(str(project.parent/FUTURE_DIR/FUTURE_FILE),load=Usd.Stage.LoadNone)
    if not future: raise RuntimeError('The future USD could not be opened.')
    future_sky=future.GetPrimAtPath('/Environment/Sky'); future_sun=future.GetPrimAtPath('/Environment/DistantLight'); future_shader=future.GetPrimAtPath('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader')
    if not all([future_sky,future_sun,future_shader]): raise RuntimeError('The future sky, sun, or water material was not found.')
    hdr_value=future_sky.GetAttribute('inputs:texture:file').Get()
    hdr_source=Path(hdr_value.resolvedPath) if hdr_value and hdr_value.resolvedPath else None
    if not hdr_source or not hdr_source.is_file(): raise RuntimeError('The future sky HDR could not be resolved.')
    assets=project/'assets'; hdr_dest=assets/HDR_NAME
    if not assets.is_dir(): raise RuntimeError('Present assets folder is missing.')
    if hdr_dest.exists() and hdr_dest.read_bytes()!=hdr_source.read_bytes(): raise RuntimeError('A different HDR already exists at the intended asset path.')
    # Consider only the foreground rocks placed by the user, not the distant hills.
    rocks=[p for p in world.GetAllChildren() if p.GetName().startswith('Moss_Rock_') and p.IsActive()]
    for p in rocks: stage.Load(p.GetPath())
    rocks=[p for p in rocks if UsdGeom.Imageable(p).ComputeVisibility()!='invisible']
    if not rocks: raise RuntimeError('No visible Moss_Rock_ shoreline pieces were found under /World.')
    cache=UsdGeom.BBoxCache(Usd.TimeCode.Default(),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy])
    rock_boxes=[cache.ComputeRelativeBound(p,world).ComputeAlignedBox() for p in rocks]
    if any(b.IsEmpty() for b in rock_boxes): raise RuntimeError('One or more rocks did not load; no wall was created.')
    wb=cache.ComputeRelativeBound(water,world).ComputeAlignedBox()
    oldbox=cache.ComputeRelativeBound(old,world).ComputeAlignedBox()
    if wb.IsEmpty() or oldbox.IsEmpty(): raise RuntimeError('The wall or water has no bounds.')
    start=min(b.GetMin()[0] for b in rock_boxes)-180; end=max(b.GetMax()[0] for b in rock_boxes)+180
    z=min(b.GetMin()[2] for b in rock_boxes)-100
    if end-start<200 or end-start>12000: raise RuntimeError('The rock group spans an unexpected distance.')
    # Keep the new wall on the pavement side of the rocks and away from the bridge.
    bridge=stage.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected')
    if bridge:
        stage.Load(bridge.GetPath()); bb=cache.ComputeRelativeBound(bridge,world).ComputeAlignedBox()
        if not bb.IsEmpty() and start<=bb.GetMax()[0]+100: raise RuntimeError('Rock group is too close to the bridge for the proposed wall.')
    baseline=wb.GetMax()[1]; top=baseline+240; bottom=baseline-20
    for month,value,partial in rows:
        y=baseline+value*100
        if not bottom<y<top: raise RuntimeError('A CSV level falls outside the proposed wall.')
    light_attrs=[(sky,'inputs:texture:file',Sdf.AssetPath('./assets/'+HDR_NAME)),(sky,'inputs:exposure',future_sky.GetAttribute('inputs:exposure').Get()),(sun,'inputs:exposure',future_sun.GetAttribute('inputs:exposure').Get()),(shader,'inputs:water_tint',future_shader.GetAttribute('inputs:water_tint').Get())]
    if any(not p.GetAttribute(n) or v is None for p,n,v in light_attrs): raise RuntimeError('A future lighting or water setting is missing.')
    before=[(p.GetAttribute(n),p.GetAttribute(n).Get()) for p,n,v in light_attrs]
    old_visible=UsdGeom.Imageable(old).GetVisibilityAttr().Get(); old_end=stage.GetEndTimeCode()
    if not hdr_dest.exists(): shutil.copy2(hdr_source,hdr_dest)
    try:
        UsdGeom.Xform.Define(stage,ROOT)
        looks=UsdGeom.Scope.Define(stage,ROOT+'/Looks')
        def material(name,color,rough,opacity=1,emission=None,metal=0):
            m=UsdShade.Material.Define(stage,looks.GetPath().AppendChild(name));sh=UsdShade.Shader.Define(stage,m.GetPath().AppendChild('Shader'));sh.CreateIdAttr('UsdPreviewSurface')
            sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(rough);sh.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal);sh.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(opacity)
            if emission: sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission))
            m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m
        glass=material('Clear_Blue_Glass',(.30,.55,.62),.12,.22)
        metal=material('Slim_Supports',(.24,.31,.33),.48,1,None,.5)
        glow=material('Subtle_Cyan_Display',(.05,.48,.55),.4,1,(.08,.65,.75))
        def block(path,loc,scale,mat):
            p=UsdGeom.Cube.Define(stage,path);p.CreateSizeAttr(1);p.AddTranslateOp().Set(Gf.Vec3d(*loc));p.AddScaleOp().Set(Gf.Vec3f(*scale));UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(mat);return p
        width=end-start; n=max(1,int(math.ceil(width/200))); piece=width/n
        for i in range(n):
            x=start+(i+.5)*piece
            block(ROOT+'/Panel_%02d'%i,(x,(bottom+top)/2,z),(piece-2,top-bottom,3),glass)
        for i in range(n+1):
            x=start+i*piece;block(ROOT+'/Support_%02d'%i,(x,(bottom+top)/2,z),(3,top-bottom,7),metal)
        block(ROOT+'/Top_Rail',((start+end)/2,top,z),(width+3,4,6),metal)
        # Key a true-scale line: each measured metre is 100 stage centimetres.
        bar=block(ROOT+'/Monthly_Level_Line',((start+end)/2,baseline,z+4),(width-5,2,1.5),glow)
        bar_op=UsdGeom.Xformable(bar).GetOrderedXformOps()[0]
        fps=stage.GetTimeCodesPerSecond(); frames=max(1,int(round(fps)))
        for i,(_,value,_) in enumerate(rows):
            t=i*frames;pos=Gf.Vec3d((start+end)/2,baseline+value*100,z+4)
            bar_op.Set(pos,Usd.TimeCode(t));bar_op.Set(pos,Usd.TimeCode((i+1)*frames-.001))
        # Sparse pixel meshes provide actual date/value labels without fonts or plugins.
        def label(path,text,x,y,zz,unit=3.0):
            pts=[];indices=[]
            for ci,ch in enumerate(text):
                if ch not in FONT: raise RuntimeError('Unsupported display character: '+ch)
                for yy,line in enumerate(FONT[ch]):
                    for xx,bit in enumerate(line):
                        if bit!='1':continue
                        px=x+(ci*4+xx)*unit;py=y+(4-yy)*unit;k=len(pts)
                        pts.extend([(px,py,zz),(px+unit*.8,py,zz),(px+unit*.8,py+unit*.8,zz),(px,py+unit*.8,zz)])
                        indices.extend([k,k+1,k+2,k+3])
            mesh=UsdGeom.Mesh.Define(stage,path);mesh.CreatePointsAttr(pts);mesh.CreateFaceVertexCountsAttr([4]*(len(indices)//4));mesh.CreateFaceVertexIndicesAttr(indices);mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(glow);return mesh
        text_x=(start+end)/2-105
        label(ROOT+'/Datum_Label','MSL 1983-2001',text_x,baseline+140,z+5,3)
        label(ROOT+'/Partial_Label','* PARTIAL',text_x,baseline+90,z+5,2.2)
        for i,(month,value,partial) in enumerate(rows):
            text=month+('*' if partial else '')+' '+('%+.1f'%(value*100))+'CM'
            mesh=label(ROOT+'/Reading_%02d'%i,text,text_x,baseline+115,z+5,3)
            mesh.GetPrim().CreateAttribute('userProperties:displayText',Sdf.ValueTypeNames.String,custom=True).Set(text)
            mesh.GetPrim().CreateAttribute('userProperties:meanLevelMetres',Sdf.ValueTypeNames.Double,custom=True).Set(value)
            mesh.GetPrim().CreateAttribute('userProperties:partialOrProvisional',Sdf.ValueTypeNames.Bool,custom=True).Set(partial)
            vis=UsdGeom.Imageable(mesh).CreateVisibilityAttr()
            vis.Set('inherited' if i==0 else 'invisible')
            for j in range(len(rows)):
                vis.Set('inherited' if i==j else 'invisible',Usd.TimeCode(j*frames))
        for prim,name,value in light_attrs: prim.GetAttribute(name).Set(value)
        UsdGeom.Imageable(old).MakeInvisible()
        if stage.GetEndTimeCode()<len(rows)*frames: stage.SetEndTimeCode(len(rows)*frames)
        group=stage.GetPrimAtPath(ROOT)
        group.CreateAttribute('userProperties:displayNote',Sdf.ValueTypeNames.String,custom=True).Set('NOAA station 9414290 monthly means; cm relative to MSL 1983-2001. * partial/provisional. Scene zero is illustrative, not surveyed. Water height remains unchanged.')
        group.CreateAttribute('userProperties:dataset',Sdf.ValueTypeNames.Asset,custom=True).Set(Sdf.AssetPath('./data/'+CSV_NAME))
    except Exception:
        stage.RemovePrim(ROOT)
        for attr,value in before: attr.Set(value)
        UsdGeom.Imageable(old).GetVisibilityAttr().Set(old_visible or UsdGeom.Tokens.inherited)
        stage.SetEndTimeCode(old_end)
        raise
    print('Created glass wall beside',len(rocks),'rocks and keyed',len(rows),'monthly readings.')
    print('Matched the future water tint, sky HDR, and light exposures. Water level itself remains fixed.')
    print('Labels marked * are partial/provisional; display zero is illustrative. Review and save manually.')

if __name__=='__main__':
    import omni.usd
    run(omni.usd.get_context().get_stage())
