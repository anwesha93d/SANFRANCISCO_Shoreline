import json, math
from pathlib import Path
from collections import defaultdict
from pxr import Usd, UsdGeom, Gf, Vt, Sdf, UsdShade
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import bpy

source=Path(r'C:\Users\anwes\Downloads\Building_Footprints_20261117.geojson')
root=Path(__file__).parent/'San_Francisco_Actual_Footprints';root.mkdir(exist_ok=True)
data=json.loads(source.read_text(encoding='utf-8'))
lon0,lat0=-122.405,37.790
sx=111320*math.cos(math.radians(lat0));sy=111320
groups=defaultdict(lambda:[[],[],[]]); count=0; missing=0
for feature in data['features']:
    geom=feature.get('geometry') or {}; props=feature.get('properties') or {}
    if geom.get('type') not in ('Polygon','MultiPolygon'): continue
    polys=geom['coordinates'] if geom['type']=='MultiPolygon' else [geom['coordinates']]
    for poly in polys:
        ring=poly[0]
        if len(ring)<4: continue
        lon=sum(p[0] for p in ring[:-1])/(len(ring)-1);lat=sum(p[1] for p in ring[:-1])/(len(ring)-1)
        if not (-122.425<=lon<=-122.389 and 37.773<=lat<=37.805): continue
        try: h=float(props.get('hgt_median_m') or 0); ground=float(props.get('gnd_mediancm') or 0)/100
        except ValueError: continue
        if not 2<=h<=400: missing+=1; continue
        if not -10<=ground<=150: ground=0
        points=[((p[0]-lon0)*sx,(p[1]-lat0)*sy) for p in ring[:-1]]
        if len(points)<3: continue
        area=sum(points[i][0]*points[(i+1)%len(points)][1]-points[(i+1)%len(points)][0]*points[i][1] for i in range(len(points)))
        if abs(area)<1: continue
        if area<0: points.reverse()
        tile=(math.floor((lon-lon0)*sx/250),math.floor((lat-lat0)*sy/250))
        verts,counts,indices=groups[tile]; base=len(verts); n=len(points)
        verts.extend([(x,y,ground) for x,y in points]);verts.extend([(x,y,ground+h) for x,y in points])
        for i in range(n):counts.append(4);indices.extend([base+i,base+(i+1)%n,base+n+(i+1)%n,base+n+i])
        # Polygon faces are retained, allowing USD consumers to triangulate concave roofs.
        counts.append(n);indices.extend(range(base+n,base+2*n))
        count+=1

path=root/'San_Francisco_Downtown_Real_Footprints.usda'
stage=Usd.Stage.CreateNew(str(path));stage.SetMetadata('metersPerUnit',1.0);stage.SetMetadata('upAxis','Z')
world=UsdGeom.Xform.Define(stage,'/SanFrancisco');stage.SetDefaultPrim(world.GetPrim())
material=UsdShade.Material.Define(stage,'/SanFrancisco/BuildingMaterial');shader=UsdShade.Shader.Define(stage,'/SanFrancisco/BuildingMaterial/Surface');shader.CreateIdAttr('UsdPreviewSurface');shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.52,.56,.58));shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.72);material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
for (tx,ty),(verts,counts,indices) in groups.items():
    name=f'Tile_{tx+100}_{ty+100}';mesh=UsdGeom.Mesh.Define(stage,'/SanFrancisco/'+name)
    mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for p in verts]));mesh.CreateFaceVertexCountsAttr(Vt.IntArray(counts));mesh.CreateFaceVertexIndicesAttr(Vt.IntArray(indices));mesh.CreateSubdivisionSchemeAttr('none');UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material)
stage.GetRootLayer().Save();assert Usd.Stage.Open(str(path))
print('Buildings',count,'tiles',len(groups),'omitted without usable height',missing,flush=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.wm.usd_import(filepath=str(path))
assert len([o for o in bpy.context.scene.objects if o.type=='MESH'])==len(groups)
bpy.ops.object.camera_add(location=(4500,4700,2600));cam=bpy.context.object
cam.rotation_euler=(Vector((0,0,70))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=4900;cam.data.clip_end=20000
scene=bpy.context.scene;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True
scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.filepath=str(root/'Downtown_Footprints_Preview.png');bpy.ops.render.render(write_still=True)
