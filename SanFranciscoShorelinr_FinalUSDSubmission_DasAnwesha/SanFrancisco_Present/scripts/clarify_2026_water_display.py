"""Clarify the existing present-day water-level display using its 2026 CSV.

Run in Omniverse with the present USD open. Keeps the animated water-level
line and the existing month timing. Changes are not saved automatically.
"""
from pathlib import Path
import csv,math
from pxr import Usd,UsdGeom,UsdShade,Sdf,Gf,Vt

ROOT='/World/Present_Digital_Glass_Wall'
MONTHS=('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC')
FONT={
'A':['010','101','111','101','101'],'B':['110','101','110','101','110'],
'C':['111','100','100','100','111'],'D':['110','101','101','101','110'],
'E':['111','100','110','100','111'],'F':['111','100','110','100','100'],
'G':['111','100','101','101','111'],'H':['101','101','111','101','101'],
'I':['111','010','010','010','111'],'J':['001','001','001','101','111'],
'K':['101','101','110','101','101'],'L':['100','100','100','100','111'],
'M':['101','111','111','101','101'],'N':['101','111','111','111','101'],
'O':['111','101','101','101','111'],'P':['110','101','110','100','100'],
'Q':['111','101','101','111','001'],'R':['110','101','110','101','101'],
'S':['111','100','111','001','111'],'T':['111','010','010','010','010'],
'U':['101','101','101','101','111'],'V':['101','101','101','101','010'],
'W':['101','101','111','111','101'],'X':['101','101','010','101','101'],
'Y':['101','101','010','010','010'],'Z':['111','001','010','100','111'],
'0':['111','101','101','101','111'],'1':['010','110','010','010','111'],
'2':['111','001','111','100','111'],'3':['111','001','111','001','111'],
'4':['101','101','111','001','001'],'5':['111','100','111','001','111'],
'6':['111','100','111','101','111'],'7':['111','001','010','010','010'],
'8':['111','101','111','101','111'],'9':['111','101','111','001','111'],
'-':['000','000','111','000','000'], '+':['000','010','111','010','000'],
'.':['000','000','000','000','010'],' ':['000','000','000','000','000'],
}

def geometry(text,x,y,z,unit):
    points=[];indices=[]
    for ci,ch in enumerate(text):
        if ch not in FONT:raise RuntimeError('Unsupported display character: '+ch)
        for yy,line in enumerate(FONT[ch]):
            for xx,bit in enumerate(line):
                if bit!='1':continue
                px=x+(ci*4+xx)*unit;py=y+(4-yy)*unit;k=len(points)
                points.extend([Gf.Vec3f(px,py,z),Gf.Vec3f(px+unit*.8,py,z),Gf.Vec3f(px+unit*.8,py+unit*.8,z),Gf.Vec3f(px,py+unit*.8,z)])
                indices.extend([k,k+1,k+2,k+3])
    return Vt.Vec3fArray(points),Vt.IntArray([4]*(len(indices)//4)),Vt.IntArray(indices)

def run(stage):
    if not stage:raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer=stage.GetRootLayer()
    if not layer.realPath or Path(layer.realPath).name.lower()!='sanfrancisco_present.usd':raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer:raise RuntimeError('Set the present USD root layer as Edit Target.')
    group=stage.GetPrimAtPath(ROOT);header=stage.GetPrimAtPath(ROOT+'/Datum_Label');partial=stage.GetPrimAtPath(ROOT+'/Partial_Label');back=stage.GetPrimAtPath(ROOT+'/Display_Contrast/Backing')
    material=stage.GetPrimAtPath(ROOT+'/Looks/Subtle_Cyan_Display');line=stage.GetPrimAtPath(ROOT+'/Monthly_Level_Line')
    readings=[stage.GetPrimAtPath(ROOT+'/Reading_%02d'%i) for i in range(11)]
    if not all([group,header,partial,back,material,line]+readings):raise RuntimeError('The current glass display is incomplete; no changes made.')
    if stage.GetPrimAtPath(ROOT+'/Reference_Average_2026'):raise RuntimeError('The 2026 display update is already present; no duplicate was added.')
    csv_path=Path(layer.realPath).parent/'data'/'San_Francisco_water_levels_2026_monthly.csv'
    if not csv_path.is_file():raise RuntimeError('The 2026 water-level CSV is missing from the data folder.')
    with csv_path.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    if len(rows)!=len(readings):raise RuntimeError('The CSV month count differs from the existing display.')
    values=[]
    for i,r in enumerate(rows):
        if r.get('month')!='2026-%02d'%(i+1) or r.get('vertical_datum')!='MSL' or r.get('datum_epoch')!='1983-2001':raise RuntimeError('Unexpected month or vertical datum in the CSV.')
        v=float(r['mean_water_level_m_relative_to_MSL'])
        if not math.isfinite(v):raise RuntimeError('Invalid water-level value in the CSV.')
        status=(r.get('measurement_type','')+' '+r.get('quality_status','')).lower()
        values.append((v,'partial' in status or 'provisional' in status))
    if not any(partial for _,partial in values):raise RuntimeError('Expected a partial or provisional month in the CSV.')
    pts=UsdGeom.Mesh(readings[0]).GetPointsAttr().Get()
    if not pts:raise RuntimeError('The existing reading geometry is missing.')
    x=min(p[0] for p in pts);z=pts[0][2]
    label_specs=[(header,'SAN FRANCISCO WATER LEVEL 2026',195.0,4.8),
                 (partial,'NOV PARTIAL',95.0,4.2)]
    label_specs += [(p,MONTHS[i]+' '+('%+.1f'%(values[i][0]*100))+' CM',158.0,5.4) for i,p in enumerate(readings)]
    planned=[(p,t,geometry(t,x,y,z,u)) for p,t,y,u in label_specs]
    reference_text='REFERENCE AVG 1983-2001'
    reference_geometry=geometry(reference_text,x,125.0,z,4.2)
    visibility=[UsdGeom.Imageable(p).GetVisibilityAttr() for p in readings]
    frames=sorted(set(t for a in visibility for t in a.GetTimeSamples()))
    if len(frames)<len(rows):raise RuntimeError('The existing monthly display timing is incomplete.')
    # Validate the current visibility schedule before touching the scene.
    for frame in frames:
        active=[i for i,a in enumerate(visibility) if a.Get(Usd.TimeCode(frame))!='invisible']
        if len(active)!=1:raise RuntimeError('The existing monthly display timing is ambiguous.')
    pop=UsdGeom.Xformable(back).GetOrderedXformOps();ops={o.GetOpName():o for o in pop}
    if set(ops)!={'xformOp:translate','xformOp:scale'}:raise RuntimeError('Unexpected display backing transform.')
    # A layer snapshot permits an all-or-nothing rollback while retaining unsaved edits.
    before=layer.ExportToString()
    try:
        def set_mesh(p,g,text):
            mesh=UsdGeom.Mesh(p);mesh.GetPointsAttr().Set(g[0]);mesh.GetFaceVertexCountsAttr().Set(g[1]);mesh.GetFaceVertexIndicesAttr().Set(g[2])
            p.CreateAttribute('userProperties:displayText',Sdf.ValueTypeNames.String,custom=True).Set(text)
        for p,text,g in planned:set_mesh(p,g,text)
        ref=UsdGeom.Mesh.Define(stage,ROOT+'/Reference_Average_2026');ref.CreatePointsAttr(reference_geometry[0]);ref.CreateFaceVertexCountsAttr(reference_geometry[1]);ref.CreateFaceVertexIndicesAttr(reference_geometry[2]);ref.CreateSubdivisionSchemeAttr('none');ref.CreateDoubleSidedAttr(True)
        UsdShade.MaterialBindingAPI.Apply(ref.GetPrim()).Bind(UsdShade.Material(material))
        ref.GetPrim().CreateAttribute('userProperties:displayText',Sdf.ValueTypeNames.String,custom=True).Set(reference_text)
        # Only show the partial note for a month flagged partial or provisional.
        note=UsdGeom.Imageable(partial).GetVisibilityAttr();note.Set('invisible')
        for frame in frames:
            i=next(i for i,a in enumerate(visibility) if a.Get(Usd.TimeCode(frame))!='invisible')
            note.Set('inherited' if values[i][1] else 'invisible',Usd.TimeCode(frame))
        # Grow the glass backing to fit the clearer wording, leaving its depth unchanged.
        all_points=[p for _,_,g in planned for p in g[0]]+list(reference_geometry[0])
        xmin=min(p[0] for p in all_points);xmax=max(p[0] for p in all_points);ymin=min(p[1] for p in all_points);ymax=max(p[1] for p in all_points)
        tr=ops['xformOp:translate'].Get();sc=ops['xformOp:scale'].Get()
        ops['xformOp:translate'].Set(type(tr)((xmin+xmax)/2,(ymin+ymax)/2,tr[2]))
        ops['xformOp:scale'].Set(type(sc)(xmax-xmin+35,ymax-ymin+25,sc[2]))
        group.CreateAttribute('userProperties:displayNote',Sdf.ValueTypeNames.String,custom=True).Set('2026 monthly means; centimetres relative to NOAA MSL datum epoch 1983-2001. November is partial/provisional. Scene baseline is illustrative; water surface is not dataset-driven.')
    except Exception as e:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene after the error; do not save.') from e
        raise
    print('Updated the 2026 display and reference label; November partial notice is shown only for the applicable month.')
    print('Existing water-level line and monthly timing are unchanged. Review and save manually.')

if __name__=='__main__':
    import omni.usd
    run(omni.usd.get_context().get_stage())
