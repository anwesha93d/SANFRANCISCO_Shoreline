"""Produce a separate graph-equipped display; keep the original intact."""
import sys, math, os
from pathlib import Path
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
import bpy
from pxr import Usd, UsdGeom, UsdShade, Gf, Sdf

folder = Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display')
source = folder / 'Sea_Level_2030_2100_Display.usdc'
output = folder / 'Sea_Level_2030_2100_Display_Graph.usdc'
stage = Usd.Stage.Open(str(source))
assert stage and str(stage.GetDefaultPrim().GetPath()) == '/SeaLevelDisplay'
assert stage.GetTimeCodesPerSecond() == 60
root = '/SeaLevelDisplay'
points_data = [(0,0.0),(100,9.144),(200,18.288),(300,33.528),(400,54.864),(500,79.248),(600,103.632),(700,134.112)]
left,right,bottom,top = -45., 52., 94., 212.
def point(t,v):
    return Gf.Vec3f(left+(right-left)*t/700., bottom+(top-bottom)*v/150., 16.5)
def bind(p, material):
    UsdShade.MaterialBindingAPI.Apply(p)
    names={'track':'TrackBackground','edge':'SilverTrim','label':'Text','light':'DisplayLight'}
    UsdShade.MaterialBindingAPI(p).Bind(UsdShade.Material.Get(stage,root+'/Looks/'+names[material]))
def bar(name, position, size, material):
    c=UsdGeom.Cube.Define(stage,root+'/ProjectionGraph/'+name)
    c.CreateSizeAttr(1); c.AddTranslateOp().Set(Gf.Vec3d(*position)); c.AddScaleOp().Set(Gf.Vec3f(*size)); bind(c.GetPrim(),material)
    return c
UsdGeom.Xform.Define(stage, root+'/ProjectionGraph')
bar('Background', ((left+right)/2,(bottom+top)/2,14), (right-left+8,top-bottom+8,1),'track')
bar('VerticalAxis',(left,bottom+(top-bottom)/2,16),(1,top-bottom,1),'edge')
bar('HorizontalAxis',((left+right)/2,bottom,16),(right-left,1,1),'edge')
for i,y in enumerate((50,100,150)):
    yy=bottom+(top-bottom)*y/150.
    bar('Grid'+str(i),((left+right)/2,yy,15.5),(right-left,0.35,0.5),'edge')
# Entire data trajectory is visible as a thin line at all frames.
path=UsdGeom.BasisCurves.Define(stage,root+'/ProjectionGraph/Trajectory')
path.CreateTypeAttr('linear'); path.CreateCurveVertexCountsAttr([8]); path.CreatePointsAttr([point(t,v) for t,v in points_data]); path.CreateWidthsAttr([1.25]); path.SetWidthsInterpolation('constant'); bind(path.GetPrim(),'label')
# Bright line reveals the history. Vertex count stays fixed; unvisited points
# coincide with the marker, following precisely the same linear interpolation.
reveal=UsdGeom.BasisCurves.Define(stage,root+'/ProjectionGraph/Progress')
reveal.CreateTypeAttr('linear'); reveal.CreateCurveVertexCountsAttr([8]); reveal.CreateWidthsAttr([2.5]); reveal.SetWidthsInterpolation('constant'); bind(reveal.GetPrim(),'light')
marker=UsdGeom.Sphere.Define(stage,root+'/ProjectionGraph/Current')
marker.CreateRadiusAttr(2.8); mt=marker.AddTranslateOp(); bind(marker.GetPrim(),'light')
for frame in range(701):
    index=min(frame//100,6); a,b=points_data[index:index+2]
    frac=(frame-a[0])/(b[0]-a[0]); value=a[1]+(b[1]-a[1])*frac
    current=point(frame,value)
    ps=[point(t,v) if t < frame else current for t,v in points_data]
    reveal.GetPointsAttr().Set(ps,frame)
    mt.Set(Gf.Vec3d(current[0],current[1],17.5),frame)
reveal.GetPointsAttr().Set([point(0,0)]*8)
mt.Set(Gf.Vec3d(left,bottom,17.5))

# Embedded mesh labels; no system font is needed when the asset is loaded.
font_path=r'C:\Windows\Fonts\segoeui.ttf'
font=bpy.data.fonts.load(font_path) if os.path.isfile(font_path) else None
def label(name,content,x,y,size):
    curve=bpy.data.curves.new(name,type='FONT'); curve.body=content; curve.size=size; curve.align_x='LEFT'; curve.align_y='BOTTOM_BASELINE'; curve.resolution_u=8
    if font: curve.font=font
    obj=bpy.data.objects.new(name,curve); bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active=obj; bpy.ops.object.convert(target='MESH')
    mesh=obj.data; p=UsdGeom.Mesh.Define(stage,root+'/ProjectionGraph/'+name)
    p.CreatePointsAttr([Gf.Vec3f(v.co.x,v.co.y,v.co.z) for v in mesh.vertices]); p.CreateFaceVertexCountsAttr([len(poly.vertices) for poly in mesh.polygons]); p.CreateFaceVertexIndicesAttr([i for poly in mesh.polygons for i in poly.vertices]); p.CreateSubdivisionSchemeAttr('none'); p.CreateDoubleSidedAttr(True); p.AddTranslateOp().Set(Gf.Vec3d(x,y,17)); bind(p.GetPrim(),'label'); bpy.data.objects.remove(obj,do_unlink=True)
label('Title','RISE TREND / CM',left,219,6)
label('Start','2030',left,85,6)
label('End','2100',right-18,85,6)
label('Upper','150',left+2,top-7,5)
label('Lower','0',left+2,bottom+3,5)
assert stage.GetRootLayer().Export(str(output))
print('GRAPH ASSET:',output)
