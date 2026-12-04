"""WORK IN PROGRESS: combine the existing thermometer and a fixed water ruler.

Requires the prior cloud/research preview and bridge/screen development pass.
This is not a release preview; full-scene RTX visual validation is pending.
"""
import importlib.util
from pathlib import Path
from pxr import Usd,UsdGeom,UsdShade,Sdf,Gf

METER=Sdf.Path('/Floating_Rise_Thermometer_20261126/Calibrated_Rise_Thermometer')
GUIDE=Sdf.Path('/Concept_GoldenGate_LeverLift/ActualBridgeRiseGuide')
MARK=Sdf.Path('/Combined_Water_Gauges_Working_20261126')

def apply(stage):
 if not stage or stage.GetPrimAtPath(MARK):raise RuntimeError('Stage missing or work already applied.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer.')
 for path in (METER,GUIDE,GUIDE.AppendChild('WaterRiseIndicator_20261126'),METER.AppendPath('Looks/TickMarks')):
  if not stage.GetPrimAtPath(path):raise RuntimeError('Required preview component missing: '+str(path))
 path=Path(__file__).resolve().parent/'preview_research_thermometer_20261124.py'
 spec=importlib.util.spec_from_file_location('meter_letters',str(path));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.METER=METER
 before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  for name in ('Title','Baseline','Units'):
   old=stage.GetPrimAtPath(METER.AppendChild(name))
   if old:UsdGeom.Imageable(old).MakeInvisible()
  material=UsdShade.Material(stage.GetPrimAtPath(METER.AppendPath('Looks/TickMarks')))
  # Clear spacing prevents the title from colliding with the baseline text.
  m._text(stage,'ReadingTitle_20261126','SEA RISE',-84,413,3.2,material)
  m._text(stage,'ReadingBaseline_20261126','SINCE 2030',-86,386,2.8,material)
  m._text(stage,'ReadingUnits_20261126','CM',45,357,3.,material)
  m.METER=GUIDE
  for name in ('Tick2030','Tick2100','Year2030','Year2100'):
   p=stage.GetPrimAtPath(GUIDE.AppendChild(name))
   if p:UsdGeom.Imageable(p).MakeInvisible()
  guide_material=UsdShade.Material(stage.GetPrimAtPath(GUIDE.AppendPath('Looks/Labels')))
  if not guide_material:raise RuntimeError('Ruler label material missing.')
  m._text(stage,'RulerTitle_20261126','SEA RISE',-42,164,1.05,guide_material)
  m._text(stage,'RulerUnits_20261126','CM',27,155,1.05,guide_material)
  for value in (0,50,100,150):
   m._cube(stage,'RulerTick_%d_20261126'%value,(6,value,9),(11,2,2),guide_material)
   m._text(stage,'RulerNumber_%d_20261126'%value,str(value),14,value-4,1.35,guide_material)
  # Existing fixed guide has 2030 and 2100 marks; the independent indicator
  # follows the scene water in world coordinates. It is an illustrative ruler.
  gp=stage.GetPrimAtPath(GUIDE);gp.SetCustomDataByKey('description','Fixed water rise ruler: indicator shows scene water rise in centimeters relative to 2030; not a live measurement.')
  print('WORK IN PROGRESS: thermometer labels spaced and fixed water-rise guide retained; RTX review still required.')
 except Exception:
  if not layer.ImportFromString(before) or layer.ExportToString()!=before:raise RuntimeError('Rollback failed; do not save.')
  raise
 return before
