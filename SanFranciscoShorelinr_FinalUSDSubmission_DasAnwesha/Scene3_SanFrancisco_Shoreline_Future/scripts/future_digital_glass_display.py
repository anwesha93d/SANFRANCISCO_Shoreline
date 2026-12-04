"""Future waterfront digital glass. Run with the existing future stage open.

The display reads the existing water animation and checks the existing CSV.
The fill is an illustrative half-scale change, not water inside a tank.
This script never saves the stage or changes existing projection samples.
"""
import csv, math
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

ROOT='/Future_Digital_Glass_20261128'
WATER='/World/Water'
DECK='/World/Waterfront_Reference_Models/MOVING_overlook_deck'
CSV=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\data\san_francisco_future_sea_level_scenarios.csv')
FONT_PATH=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Present\scripts\clarify_2026_water_display.py')

def apply(stage):
 import importlib.util
 if not stage: raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit: raise RuntimeError('Select the editable root layer.')
 if stage.GetPrimAtPath(ROOT): raise RuntimeError('The future glass display already exists.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected the future Y-up centimeter scene.')
 water=stage.GetPrimAtPath(WATER);deck=stage.GetPrimAtPath(DECK)
 if not water or not deck: raise RuntimeError('Future water or waterfront deck not found.')
 attr=water.GetAttribute('xformOp:translate'); times=list(attr.GetTimeSamples()) if attr else []
 if len(times)!=9 or abs(times[-1]-stage.GetEndTimeCode())>.01: raise RuntimeError('The future water timeline does not match the expected eight projections and final hold.')
 with CSV.open(encoding='utf-8-sig',newline='') as f: rows=[r for r in csv.DictReader(f) if r['scenario']=='intermediate_high' and 2030<=int(r['year'])<=2100]
 rows.sort(key=lambda r:int(r['year']))
 if [int(r['year']) for r in rows]!=list(range(2030,2101,10)): raise RuntimeError('The future projection years are incomplete.')
 baseline=float(rows[0]['rise_m_relative_to_2000'])*100
 expected=[float(r['rise_m_relative_to_2000'])*100-baseline for r in rows]
 initial=attr.Get(times[0]); rises=[float(attr.Get(t)[1]-initial[1]) for t in times]
 if any(abs(a-b)>.02 for a,b in zip(rises,expected+[expected[-1]])): raise RuntimeError('The existing water animation does not match the future CSV; no changes made.')
 def bbox(p,t):return UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange()
 box=bbox(deck,times[0]);lo,hi=box.GetMin(),box.GetMax()
 if box.IsEmpty() or not 500<hi[2]-lo[2]<2000 or not 300<hi[0]-lo[0]<1000: raise RuntimeError('Unexpected deck dimensions; no changes made.')
 for t,r in zip(times,rises):
  if abs((bbox(deck,t).GetMin()[1]-lo[1])-r)>.05:raise RuntimeError('The deck and water no longer move together; no changes made.')
 spec=importlib.util.spec_from_file_location('present_font',str(FONT_PATH)); font=importlib.util.module_from_spec(spec);spec.loader.exec_module(font)
 before=layer.ExportToString()
 try:
  root=UsdGeom.Xform.Define(stage,ROOT);move=root.AddTranslateOp();root.AddRotateYOp().Set(90.)
  for t,r in zip(times,rises):move.Set(Gf.Vec3d(hi[0]+6,lo[1]-180+r,(lo[2]+hi[2])/2),Usd.TimeCode(t))
  def mat(name,color,opacity=1,emission=0):
   m=UsdShade.Material.Define(stage,ROOT+'/Looks/'+name);sh=UsdShade.Shader.Define(stage,ROOT+'/Looks/'+name+'/Shader');sh.CreateIdAttr('UsdPreviewSurface')
   sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(opacity);sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.28)
   sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(v*emission for v in color)));m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m
  metal=mat('Frame',(.10,.18,.22));glass=mat('Glass',(.44,.77,.83),.23);blue=mat('Fill',(.035,.35,.50),.65,.12);dark=mat('Screen',(.012,.025,.04));cyan=mat('Cyan',(.1,.8,.9),1,.5);white=mat('White',(.85,.95,.95),1,.25);amber=mat('Selected',(1,.58,.05),1,.65)
  def cube(name,pos,size,material):
   c=UsdGeom.Cube.Define(stage,ROOT+'/'+name);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(material);return c
  def label(name,value,x,y,z,unit,material):
   p,c,i=font.geometry(value,x,y,z,unit);m=UsdGeom.Mesh.Define(stage,ROOT+'/'+name);m.CreatePointsAttr(p);m.CreateFaceVertexCountsAttr(c);m.CreateFaceVertexIndicesAttr(i);m.CreateSubdivisionSchemeAttr('none');m.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(material);return m
  width=(hi[2]-lo[2])-35
  cube('Glass',(0,90,0),(width,180,3),glass)
  for i in range(9):cube('Post_%02d'%i,(-width/2+width*i/8,90,2),(6,180,6),metal)
  for y in (2,178):cube('Frame_%s'%y,(0,y,2),(width,5,7),metal)
  fill=cube('Illustrative_Fill',(0,20,-1),(width-12,40,2),blue); ops={o.GetOpName():o for o in fill.GetOrderedXformOps()}
  for t,r in zip(times,rises):
   h=40+r*.5
   if not 0<h<175: raise RuntimeError('Glass fill exceeds its frame.')
   ops['xformOp:translate'].Set(Gf.Vec3d(0,h/2,-1),Usd.TimeCode(t));ops['xformOp:scale'].Set(Gf.Vec3f(width-12,h,2),Usd.TimeCode(t))
  # Compact, steady graph on the front of the glass, with one bar per decade.
  cube('Graph_Frame',(0,108,5),(610,128,5),metal);cube('Graph_Face',(0,108,8),(600,120,1),dark)
  label('Title','SF SEA LEVEL PROJECTION',-286,155,9,1.4,white)
  label('Scenario','INTERMEDIATE HIGH  CM SINCE 2030',-286,143,9,1.05,cyan)
  label('Source','CA COASTAL COMMISSION 2024',-286,133,9,1.0,white)
  label('Scale','GLASS FILL X0.5  RELATIVE TO 2030',-286,122,9,1.0,white)
  for i,(row,val) in enumerate(zip(rows,expected)):
   x=-260+i*72; h=max(1.,val/134.112*40)
   cube('Bar_%02d'%i,(x,55+h/2,9),(25,h,1),cyan)
   label('Year_%02d'%i,str(row['year']),x-17,47,10,1.0,white)
   label('Value_%02d'%i,('%.1f'%val),x-20,58+h,10,.8,white)
   tag=cube('Active_%02d'%i,(x,43,10),(28,3,1),amber)
   vis=UsdGeom.Imageable(tag).GetVisibilityAttr();vis.Set('invisible')
   for j,t in enumerate(times):vis.Set('inherited' if min(j,7)==i else 'invisible',Usd.TimeCode(t))
  label('Balcony_Label','SEA RISE CM SINCE 2030',-220,195,5,1.3,white)
  cube('Balcony_Back',(-15,199,3),(435,20,3),dark)
  # Separate segment visibility keys make the balcony reading follow the
  # interpolated water at every timeline frame, not just at decade keys.
  digits={'0':'abcfed','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgecd','7':'abc','8':'abcdefg','9':'abfgcd'}
  segments={'a':(0,6,9,1.3),'b':(4.5,3,1.3,6),'c':(4.5,-3,1.3,6),'d':(0,-6,9,1.3),'e':(-4.5,-3,1.3,6),'f':(-4.5,3,1.3,6),'g':(0,0,9,1.3)}
  allvis={}
  for digit in range(4):
   for name,(sx,sy,sw,sh) in segments.items():
    geom=cube('Readout_%d_%s'%(digit,name),(40+digit*14+sx,199+sy,5),(sw,sh,1),amber)
    allvis[digit,name]=UsdGeom.Imageable(geom).GetVisibilityAttr()
  cube('Decimal_Point',(79,193,5),(2,2,1),amber)
  for frame in range(int(math.ceil(times[0])),int(math.floor(times[-1]))+1):
   value=max(0.,float(attr.Get(Usd.TimeCode(frame))[1]-initial[1])); chars='%04d'%int(round(value*10))
   for digit,ch in enumerate(chars):
    for name in segments:allvis[digit,name].Set('inherited' if name in digits[ch] else 'invisible',Usd.TimeCode(frame))
  if attr.GetTimeSamples()!=times or any(abs(attr.Get(t)[1]-initial[1]-r)>.0001 for t,r in zip(times,rises)):raise RuntimeError('Water animation unexpectedly changed.')
  print('Digital glass and projection graph added. The stage has not been saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Rollback failed. Do not save the stage.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running the script.')
 apply(omni.usd.get_context().get_stage())
