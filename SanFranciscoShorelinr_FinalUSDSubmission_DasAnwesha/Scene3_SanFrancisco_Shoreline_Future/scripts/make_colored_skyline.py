import json, math
from pathlib import Path
from collections import defaultdict
from pxr import Usd, UsdGeom, Gf, Vt, Sdf, UsdShade
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import bpy

source=Path(r'C:\Users\anwes\Downloads\Building_Footprints_20261117.geojson')
root=Path(__file__).parent/'San_Francisco_Colored_Footprints';root.mkdir(exist_ok=True)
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
        tx=math.floor((lon-lon0)*sx/250);ty=math.floor((lat-lat0)*sy/250)
        # Materials are approximations: the city data does not include facade colors.
        seed=sum(ord(c) for c in str(props.get('sf16_bldgid','')))
        style = ('glass_wall' if h>75 and seed%4!=0 else ['stone','sandstone','warm_gray','brick'][seed%4])
        tile=(tx,ty,style)
        verts,counts,indices=groups[tile]; base=len(verts); n=len(points)
        verts.extend([(x,y,ground) for x,y in points]);verts.extend([(x,y,ground+h) for x,y in points])
        for i in range(n):counts.append(4);indices.extend([base+i,base+(i+1)%n,base+n+(i+1)%n,base+n+i])
        # Polygon faces are retained, allowing USD consumers to triangulate concave roofs.
        counts.append(n);indices.extend(range(base+n,base+2*n))
        # Repeated inset-looking panes follow the true polygon edges, with gaps for mullions.
        if h>=18:
            gv,gc,gi=groups[(tx,ty,'window')]
            for i in range(n):
                x1,y1=points[i];x2,y2=points[(i+1)%n]; dx=x2-x1;dy=y2-y1; length=math.hypot(dx,dy)
                if length<5: continue
                ux,uy=dx/length,dy/length; ox,oy=uy*.09,-ux*.09
                cols=min(24,max(1,int(length/3.5)));floors=min(85,int((h-3)/3.5))
                for col in range(cols):
                    t0=(col+.11)/cols;t1=(col+.89)/cols
                    ax=x1+dx*t0+ox;ay=y1+dy*t0+oy;bx=x1+dx*t1+ox;by=y1+dy*t1+oy
                    for floor in range(floors):
                        bottom=ground+2+floor*3.5;top=min(bottom+2.65,ground+h-.5)
                        if top<=bottom: continue
                        idx=len(gv);gv.extend([(ax,ay,bottom),(bx,by,bottom),(bx,by,top),(ax,ay,top)]);gc.append(4);gi.extend([idx,idx+1,idx+2,idx+3])
        count+=1

path=root/'San_Francisco_Downtown_Colored.usda'
stage=Usd.Stage.CreateNew(str(path));stage.SetMetadata('metersPerUnit',1.0);stage.SetMetadata('upAxis','Z')
world=UsdGeom.Xform.Define(stage,'/SanFrancisco');stage.SetDefaultPrim(world.GetPrim())
palette={'stone':(.58,.57,.53),'sandstone':(.68,.62,.51),'warm_gray':(.50,.51,.49),'brick':(.44,.30,.25),'glass_wall':(.28,.37,.39),'window':(.12,.22,.27)}
materials={}
for name,color in palette.items():
    material=UsdShade.Material.Define(stage,'/SanFrancisco/Mat_'+name);shader=UsdShade.Shader.Define(stage,'/SanFrancisco/Mat_'+name+'/Surface');shader.CreateIdAttr('UsdPreviewSurface');shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.3 if name=='window' else .72);material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface');materials[name]=material
for (tx,ty,style),(verts,counts,indices) in groups.items():
    if not verts: continue
    name=f'Tile_{tx+100}_{ty+100}_{style}';mesh=UsdGeom.Mesh.Define(stage,'/SanFrancisco/'+name)
    mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for p in verts]));mesh.CreateFaceVertexCountsAttr(Vt.IntArray(counts));mesh.CreateFaceVertexIndicesAttr(Vt.IntArray(indices));mesh.CreateSubdivisionSchemeAttr('none');UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(materials[style])
stage.GetRootLayer().Save();assert Usd.Stage.Open(str(path))
print('Buildings',count,'tiles',len(groups),'omitted without usable height',missing,flush=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.wm.usd_import(filepath=str(path))
assert len([o for o in bpy.context.scene.objects if o.type=='MESH'])==sum(1 for v in groups.values() if v[0])
bpy.ops.object.camera_add(location=(4500,4700,2600));cam=bpy.context.object
cam.rotation_euler=(Vector((0,0,70))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=4900;cam.data.clip_end=20000
scene=bpy.context.scene;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True
scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.filepath=str(root/'Downtown_Colored_Preview.png');bpy.ops.render.render(write_still=True)
