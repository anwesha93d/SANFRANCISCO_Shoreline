"""Create a standalone, timeline-driven sea-level display as USD.

Run using Blender's embedded Python; no current Omniverse scene is modified.
The standalone asset has Y-up, centimetre units and 60 time codes per second.
"""
import sys, os, csv, math
from pathlib import Path
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import bpy
from pxr import Usd, UsdGeom, UsdShade, Sdf, Gf

ROOT = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display')
ROOT.mkdir(parents=True, exist_ok=True)
OUT = ROOT / 'Sea_Level_2030_2100_Display.usdc'
CSV = Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\data\san_francisco_future_sea_level_scenarios.csv')
with CSV.open(newline='', encoding='utf-8-sig') as f:
    data = sorted((int(r['year']), float(r['rise_m_relative_to_2000'])) for r in csv.DictReader(f) if r['scenario']=='intermediate_high' and 2030 <= int(r['year']) <= 2100)
assert [y for y, v in data] == list(range(2030,2101,10)), 'Missing or duplicate scenario rows.'
origin = data[0][1]
samples = [(float((y-2030)*10), (v-origin)*100) for y,v in data]
assert abs(samples[-1][1] - 134.112)<0.0001

stage = Usd.Stage.CreateInMemory()
stage.SetStartTimeCode(0)
stage.SetEndTimeCode(700)
stage.SetTimeCodesPerSecond(60)
stage.SetFramesPerSecond(60)
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
UsdGeom.SetStageMetersPerUnit(stage, .01)
root = UsdGeom.Xform.Define(stage, '/SeaLevelDisplay')
stage.SetDefaultPrim(root.GetPrim())
UsdGeom.Scope.Define(stage, '/SeaLevelDisplay/Looks')

def material(name, color, metal=0.0, rough=.45, emissive=None):
    m = UsdShade.Material.Define(stage, '/SeaLevelDisplay/Looks/'+name)
    s = UsdShade.Shader.Define(stage, m.GetPath().AppendChild('Preview'))
    s.CreateIdAttr('UsdPreviewSurface')
    s.CreateInput('diffuseColor', Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    s.CreateInput('metallic', Sdf.ValueTypeNames.Float).Set(metal)
    s.CreateInput('roughness', Sdf.ValueTypeNames.Float).Set(rough)
    if emissive is not None:
        s.CreateInput('emissiveColor', Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emissive))
    m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(), 'surface')
    return m

mats = {
  'body': material('Enclosure',(.025,.045,.065), .25, .42),
  'edge': material('SilverTrim',(.58,.64,.67), .65,.30),
  'face': material('DisplayFace',(.009,.025,.036), .1,.4),
  'light': material('DisplayLight',(.08,.8,.95), .15,.35, (.08,.5,.65)),
  'label': material('Text',(.85,.91,.91),.1,.5, (.18,.20,.20)),
  'water': material('WaterBar',(.015,.35,.55),.25,.23,(.015,.10,.16)),
  'track': material('TrackBackground',(.008,.06,.09),.1,.45),
}

def bind(prim, mat):
    UsdShade.MaterialBindingAPI.Apply(prim)
    UsdShade.MaterialBindingAPI(prim).Bind(mats[mat])

def cube(name, pos, dims, mat):
    c=UsdGeom.Cube.Define(stage, '/SeaLevelDisplay/'+name)
    c.CreateSizeAttr(1)
    c.AddTranslateOp().Set(Gf.Vec3d(*pos))
    c.AddScaleOp().Set(Gf.Vec3f(*dims))
    bind(c.GetPrim(), mat)
    return c

# Freestanding panel, facing the +Z direction. Dimensions are in cm.
cube('Body', (-25,190,0), (400,300,16), 'body')
cube('Face', (-25,190,9), (384,284,3), 'face')
cube('TopEdge', (-25,339,10), (402,3,4), 'edge')
cube('BottomEdge', (-25,41,10), (402,3,4), 'edge')
cube('LeftEdge', (-224,190,10), (3,298,4), 'edge')
cube('RightEdge', (174,190,10), (3,298,4), 'edge')
cube('LeftFoot', (-155,20,0), (12,40,12), 'edge')
cube('RightFoot', (105,20,0), (12,40,12), 'edge')
cube('Footing', (-25,3,0), (334,6,48), 'body')
cube('HeaderAccent', (-25,326,13), (370,2.0,1.5), 'light')
cube('LeftAccent', (-216,190,13), (2.0,270,1.5), 'light')
cube('RightAccent', (166,190,13), (2.0,270,1.5), 'light')
cube('DataDivider', (-56,237,13), (300,1.2,1.5), 'edge')
cube('GaugeInnerLeft', (92,195,20), (2.0,216,22), 'edge')
cube('GaugeInnerRight', (148,195,20), (2.0,216,22), 'edge')
cube('GaugeTop', (120,302,20), (58,2,22), 'edge')
cube('GaugeBottom', (120,88,20), (58,2,22), 'edge')

# Baseline and moving fill are distinct: the numeric value is additional rise
# above the illustrative 2030 reference, not an absolute elevation.
cube('GaugeTrack', (120,195,12), (52,212,3), 'track')
cube('GaugeBaseline', (120,89,20), (43,10,20), 'water')
fill=UsdGeom.Cube.Define(stage, '/SeaLevelDisplay/GaugeRise')
fill.CreateSizeAttr(1)
tr=fill.AddTranslateOp(); sc=fill.AddScaleOp()
bind(fill.GetPrim(),'water')
for t, delta in samples:
    height=max(0.02, delta*1.35)
    tr.Set(Gf.Vec3d(120,94+height/2,20),t)
    sc.Set(Gf.Vec3f(43,height,20),t)
tr.Set(Gf.Vec3d(120,94.01,20)); sc.Set(Gf.Vec3f(43,.02,20))
for label, y in [('zero',94),('fifty',161.5),('hundred',229),('onefifty',296.5)]:
    cube('GaugeTick_'+label,(88,y,15),(10,1.6,2),'label')

# USD meshes converted from Blender's font geometry, embedded in the file.
font_path = r'C:\Windows\Fonts\segoeui.ttf'
if os.path.exists(font_path):
    try: font = bpy.data.fonts.load(font_path)
    except Exception: font = None
else: font = None

def label(name, text, x, y, size, mat='label'):
    curve=bpy.data.curves.new(name, type='FONT'); curve.body=text; curve.size=size
    curve.align_x='LEFT'; curve.align_y='BOTTOM_BASELINE'; curve.resolution_u=8
    if font: curve.font=font
    obj=bpy.data.objects.new(name,curve); bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active=obj
    bpy.ops.object.convert(target='MESH')
    mesh=obj.data
    p=UsdGeom.Mesh.Define(stage,'/SeaLevelDisplay/Labels/'+name)
    p.CreatePointsAttr([Gf.Vec3f(v.co.x,v.co.y,v.co.z) for v in mesh.vertices])
    p.CreateFaceVertexCountsAttr([len(poly.vertices) for poly in mesh.polygons])
    p.CreateFaceVertexIndicesAttr([i for poly in mesh.polygons for i in poly.vertices])
    p.CreateSubdivisionSchemeAttr('none')
    p.CreateDoubleSidedAttr(True)
    p.AddTranslateOp().Set(Gf.Vec3d(x,y,12))
    bind(p.GetPrim(),mat)
    bpy.data.objects.remove(obj,do_unlink=True)

UsdGeom.Xform.Define(stage, '/SeaLevelDisplay/Labels')
label('Title','SAN FRANCISCO',-208,300,19)
label('Subtitle','SEA LEVEL RISE',-208,274,14)
label('Scenario','INTERMEDIATE-HIGH SCENARIO',-208,251,9)
label('YearLabel','YEAR',-208,223,10)
label('RiseLabel','RISE SINCE 2030  /  CM',-208,161,10)
label('ZeroNote','2030 VIEW IS ILLUSTRATIVE',-208,77,8)
label('SourceNote','CSV: CA COASTAL COMMISSION 2024',-208,64,6.5)
label('ProjectedNote','PROJECTIONS  /  NOT LIVE MEASUREMENTS',-208,52,6.5)
label('GaugeLabel','CM',104,301,9)
label('Gauge0','0',67,91,7)
label('Gauge50','50',64,158,7)
label('Gauge100','100',59,225,7)
label('Gauge150','150',59,292,7)

# Standard seven segment digits. Emit only transition time samples, so updates
# are discrete but 0.1 cm accurate at integer frames; geometry and water bar
# remain ordinary USD and do not require live Python or graph execution.
digits = {
 '0':'abcdef','1':'bc','2':'abdeg','3':'abcdg','4':'bcfg',
 '5':'acdfg','6':'acdefg','7':'abc','8':'abcdefg','9':'abcdfg'
}
segment_defs={'a':(0,1.0,.72,.12),'g':(0,.50,.72,.12),'d':(0,0,.72,.12),
              'f':(-.36,.75,.12,.42),'b':(.36,.75,.12,.42),
              'e':(-.36,.25,.12,.42),'c':(.36,.25,.12,.42)}
def rise_at(frame):
    if frame >= 700: return samples[-1][1]
    k=int(frame//100)
    t0,v0=samples[k]; t1,v1=samples[k+1]
    return v0+(v1-v0)*(frame-t0)/(t1-t0)

def draw_digits(prefix, centres, bottom, height, provider):
    for index, x in enumerate(centres):
        for seg,(dx,dy,w,h) in segment_defs.items():
            c=cube(f'{prefix}_{index}_{seg}',(x+dx*height*.55,bottom+dy*height,14),
                   (w*height*.55,h*height,2),'light')
            attr=c.CreateVisibilityAttr()
            previous=None
            for frame in range(701):
                desired=UsdGeom.Tokens.inherited if seg in digits[provider(frame)[index]] else UsdGeom.Tokens.invisible
                if desired != previous:
                    attr.Set(desired,frame)
                    if previous is None: attr.Set(desired)
                    previous=desired

draw_digits('Year',[-191,-155,-119,-83],181,32,lambda f: str(2030 + f//10))
draw_digits('Rise',[-191,-155,-119,-66],110,32,lambda f: f'{min(9999,int(round(rise_at(f)*10))):04d}')
cube('DecimalPoint',(-92,110,14),(4,4,2),'light')
assert stage.GetRootLayer().Export(str(OUT))
print('DISPLAY ASSET:', OUT)
print('SCENARIO:', 'intermediate_high', '2030 baseline:', origin)
print('RISE:', samples)
print('TCPS:', stage.GetTimeCodesPerSecond(), 'FPS:', stage.GetFramesPerSecond())
