"""Make a separate low-planting variant without modifying the live scene."""
import sys, shutil, random, math, hashlib
from pathlib import Path
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

folder=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars')
source=folder/'Waterfront_Reference_Models_Telescoping_Furniture.usdc'
out=folder/'Waterfront_Reference_Models_CoastalPlanters.usdc'
checksum=hashlib.sha256(source.read_bytes()).hexdigest()
shutil.copyfile(source,out)
s=Usd.Stage.Open(str(out))
colors=[(.095,.19,.12),(.13,.25,.14),(.18,.29,.16),(.24,.32,.19)]
mats=[]
for i,col in enumerate(colors):
    m=UsdShade.Material.Define(s,'/root/_materials/CoastalLeaf_%02d'%i)
    sh=UsdShade.Shader.Define(s,m.GetPath().AppendChild('Preview'))
    sh.CreateIdAttr('UsdPreviewSurface')
    sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*col))
    sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.78)
    m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface')
    mats.append(m)
for i in range(30):
    p=s.GetPrimAtPath('/root/Plant_leaves'+('' if i==0 else '_%03d'%i))
    assert p
    UsdGeom.Imageable(p).MakeInvisible()
for suffix in ('','_001'):
    planter=s.GetPrimAtPath('/root/Planter'+suffix)
    assert planter
    for name in ('TreeTrunk','TreeLeafClusters_0','TreeLeafClusters_1','TreeLeafClusters_2'):
        old=s.GetPrimAtPath(planter.GetPath().AppendChild(name));assert old
        UsdGeom.Imageable(old).MakeInvisible()
    rng=random.Random(128 if not suffix else 419)
    groups=[([],[],[]) for _ in mats]
    # Compact broadleaf planting, 10-32 cm above the soil.  Three overlapping
    # rosettes fill the tub; individual leaf facets avoid the look of sticks.
    for centre_x in (-.40,0,.40):
        for j in range(120):
            angle=rng.uniform(0,2*math.pi)
            length=rng.uniform(.105,.235)
            width=rng.uniform(.028,.047)
            x=centre_x+rng.uniform(-.045,.045);y=rng.uniform(-.055,.055)
            z=.325+rng.uniform(.0,.05)
            dx,dy=math.cos(angle),math.sin(angle)
            rise=rng.uniform(.05,.19)
            reach=length*rng.uniform(.55,.95)
            tip=(x+dx*reach,y+dy*reach,z+rise)
            midx=x+dx*reach*.52;midy=y+dy*reach*.52;midz=z+rise*.70+.025
            px,py=-dy*width,dx*width
            points,counts,inds=groups[j%len(mats)];k=len(points)
            points.extend([Gf.Vec3f(x,y,z),Gf.Vec3f(midx+px,midy+py,midz-.012),Gf.Vec3f(*tip),Gf.Vec3f(midx-px,midy-py,midz-.012),Gf.Vec3f(midx,midy,midz+.012)])
            counts.extend([3,3,3,3]);inds.extend([k,k+1,k+4,k+1,k+2,k+4,k+2,k+3,k+4,k+3,k,k+4])
    for i,(points,counts,inds) in enumerate(groups):
        mesh=UsdGeom.Mesh.Define(s,planter.GetPath().AppendChild('CoastalBroadLeaves_%02d'%i))
        mesh.CreatePointsAttr(points);mesh.CreateFaceVertexCountsAttr(counts);mesh.CreateFaceVertexIndicesAttr(inds)
        mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True)
        UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mats[i])
assert s.GetRootLayer().Save()
assert hashlib.sha256(source.read_bytes()).hexdigest()==checksum
print('CREATED',out)
