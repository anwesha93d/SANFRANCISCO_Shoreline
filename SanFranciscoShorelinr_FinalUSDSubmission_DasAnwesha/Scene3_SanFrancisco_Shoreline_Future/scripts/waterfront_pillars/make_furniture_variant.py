"""Create an alternate overlook asset; no live scene is modified."""
import sys, shutil, hashlib, random, math
from pathlib import Path
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

folder=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars')
src=folder/'Waterfront_Reference_Models_Telescoping.usdc'
out=folder/'Waterfront_Reference_Models_Telescoping_Furniture.usdc'
before=hashlib.sha256(src.read_bytes()).hexdigest()
shutil.copyfile(src,out)
s=Usd.Stage.Open(str(out))

def mat(name,color,metal=0.0,rough=.5):
    m=UsdShade.Material.Define(s,'/root/_materials/'+name)
    shader=UsdShade.Shader.Define(s,m.GetPath().AppendChild('Preview'))
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal)
    shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(rough)
    m.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
    return m

wood=mat('Furniture_Teak',(.48,.24,.085),.0,.48)
metal=mat('Furniture_Graphite',(.095,.14,.17),.55,.36)
rim=mat('Planter_Brushed_Metal',(.46,.54,.56),.7,.3)
soil=mat('Planter_Soil',(.055,.035,.022),.0,.95)
trunk=mat('Tree_Bark',(.20,.105,.055),.0,.95)
foliage=[mat('Tree_Foliage_'+str(i),c,.0,.9) for i,c in enumerate(((.035,.16,.07),(.07,.24,.095),(.13,.30,.10)))]

def bind(p,m):
    UsdShade.MaterialBindingAPI.Apply(p).Bind(m)

def cube(parent,name,pos,dims,m):
    x=UsdGeom.Cube.Define(s,parent.AppendChild(name));x.CreateSizeAttr(1)
    x.AddTranslateOp().Set(Gf.Vec3d(*pos));x.AddScaleOp().Set(Gf.Vec3f(*dims))
    bind(x.GetPrim(),m)

def cylinder(parent,name,pos,radius,height,m):
    x=UsdGeom.Cylinder.Define(s,parent.AppendChild(name));x.CreateAxisAttr('Z')
    x.CreateRadiusAttr(radius);x.CreateHeightAttr(height)
    x.AddTranslateOp().Set(Gf.Vec3d(*pos));bind(x.GetPrim(),m)

def sphere(parent,name,pos,radii,m):
    x=UsdGeom.Sphere.Define(s,parent.AppendChild(name));x.CreateRadiusAttr(1)
    x.AddTranslateOp().Set(Gf.Vec3d(*pos));x.AddScaleOp().Set(Gf.Vec3f(*radii))
    bind(x.GetPrim(),m)

def leaf_canopy(parent,seed):
    # Individual low-poly leaves are clustered around a small trunk; they stay
    # under the animated planter, so no extra stage-level animation is needed.
    rng=random.Random(seed)
    for group in range(3):
        points=[]; counts=[]; indices=[]
        for i in range(130):
            angle=rng.uniform(0,2*math.pi)
            az=rng.uniform(-1,1)
            radius=rng.uniform(.3,1)**(1/3)
            lat=math.sqrt(max(0,1-az*az))
            x=.40*radius*lat*math.cos(angle)
            y=.31*radius*lat*math.sin(angle)
            z=1.42+.37*radius*az
            theta=rng.uniform(0,2*math.pi)
            ux,uy=math.cos(theta)*.077,math.sin(theta)*.077
            vx,vy=-math.sin(theta)*.03,math.cos(theta)*.03
            tilt=rng.uniform(-.04,.04)
            k=len(points)
            points.extend([Gf.Vec3f(x-ux,y-uy,z-tilt),Gf.Vec3f(x-vx,y-vy,z),Gf.Vec3f(x+ux,y+uy,z+tilt),Gf.Vec3f(x+vx,y+vy,z)])
            counts.append(4);indices.extend([k,k+1,k+2,k+3])
        mesh=UsdGeom.Mesh.Define(s,parent.AppendChild('TreeLeafClusters_%d'%group))
        mesh.CreatePointsAttr(points);mesh.CreateFaceVertexCountsAttr(counts);mesh.CreateFaceVertexIndicesAttr(indices)
        mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True)
        bind(mesh.GetPrim(),foliage[group])

for suffix in ('','_001'):
    for kind in ('Bench_seat','Bench_back'):
        prim=s.GetPrimAtPath('/root/'+kind+suffix); assert prim
        for child in prim.GetChildren():
            if child.IsA(UsdGeom.Mesh): UsdGeom.Imageable(child).MakeInvisible()
        path=prim.GetPath()
        if kind=='Bench_seat':
            for i in range(6): cube(path,'TeakSeatSlat_%02d'%i,(0,-.225+i*.09,0),(1.76,.071,.095),wood)
            for x in (-.84,.84): cube(path,'SeatEndTrim_'+str(int((x+.84)*100)),(x,0,-.01),(.045,.53,.12),metal)
        else:
            for i in range(5): cube(path,'TeakBackSlat_%02d'%i,(0,0,-.28+i*.14),(1.76,.075,.102),wood)
            for x in (-.84,.84): cube(path,'BackEndTrim_'+str(int((x+.84)*100)),(x,0,0),(.045,.10,.70),metal)
    p=s.GetPrimAtPath('/root/Planter'+suffix); assert p
    for child in p.GetChildren():
        if child.IsA(UsdGeom.Mesh): UsdGeom.Imageable(child).MakeInvisible()
    q=p.GetPath()
    cube(q,'TubBody',(0,0,-.015),(1.35,.80,.62),metal)
    cube(q,'TubSoil',(0,0,.307),(1.24,.69,.018),soil)
    cube(q,'RimFront',(0,-.375,.32),(1.35,.05,.05),rim)
    cube(q,'RimBack',(0,.375,.32),(1.35,.05,.05),rim)
    cube(q,'RimLeft',(-.65,0,.32),(.05,.70,.05),rim)
    cube(q,'RimRight',(.65,0,.32),(.05,.70,.05),rim)
    cylinder(q,'TreeTrunk',(0,0,.80),.045,.96,trunk)
    leaf_canopy(q, 104 if not suffix else 211)
assert s.GetRootLayer().Save()
assert hashlib.sha256(src.read_bytes()).hexdigest()==before
verify=Usd.Stage.Open(str(out))
for suffix in ('','_001'):
    assert verify.GetPrimAtPath('/root/Bench_seat'+suffix+'/TeakSeatSlat_00')
    assert verify.GetPrimAtPath('/root/Bench_back'+suffix+'/TeakBackSlat_00')
    assert verify.GetPrimAtPath('/root/Planter'+suffix+'/TubSoil')
    assert verify.GetPrimAtPath('/root/Planter'+suffix+'/TreeLeafClusters_0')
for suffix in ('','_001','_002','_003'):
    assert verify.GetPrimAtPath('/root/MOVING_telescoping_rod'+suffix)
print('FURNITURE_VARIANT_SUCCESS',out)
