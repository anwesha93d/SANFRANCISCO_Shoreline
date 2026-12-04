"""Build an idealized pre-development bay shore inspired by the reference.

Open SanFrancisco_Past.usd in Composer and pause playback. The created camera
is /Past_Shoreline_Reference/Camera. Review and save manually. This is a
visual reconstruction, not a surveyed historical coastline or dataset.
"""
import math,random
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,UsdLux,Vt

ROOT='/Past_Shoreline_Reference'
FPS=60.; END=720.

def mat(stage,name,color,rough=.75,metal=0.,emission=0.):
    path=ROOT+'/Looks/'+name;m=UsdShade.Material.Define(stage,path);s=UsdShade.Shader.Define(stage,path+'/Shader');s.CreateIdAttr('UsdPreviewSurface')
    s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(rough);s.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal)
    if emission:s.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(x*emission for x in color)))
    m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');return m

def mesh(stage,path,pts,counts,indices,material):
    g=UsdGeom.Mesh.Define(stage,path);g.CreatePointsAttr(Vt.Vec3fArray(pts));g.CreateFaceVertexCountsAttr(Vt.IntArray(counts));g.CreateFaceVertexIndicesAttr(Vt.IntArray(indices));g.CreateSubdivisionSchemeAttr('none');g.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(g.GetPrim()).Bind(material);return g

def boundary(x):return 210.-.53*x+80.*math.sin(x/470.)+35.*math.sin(x/170.)
def elevation(x,z):
    d=z-boundary(x)
    ground=max(-35.,min(18.,d*.07))
    # Low marsh fingers extending into the bay on the right side.
    for cx,cz,sx,sz in ((1150,-760,920,115),(1750,-1500,1050,125),(2350,-2200,1050,110)):
        ground=max(ground,22.*math.exp(-((x-cx)/sx)**4-((z-cz)/sz)**2)-8.)
    return ground+1.6*math.sin(x/91.)*math.cos(z/87.)

def apply(stage):
    if not stage:raise RuntimeError('Open the separate SanFrancisco_Past.usd stage first.')
    layer=stage.GetRootLayer()
    if Path(layer.realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open SanFrancisco_Past.usd before running this script.')
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(ROOT):print('The reference shoreline is already present. No duplicate created.');return
    if abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8 or UsdGeom.GetStageUpAxis(stage)!='Y':raise RuntimeError('Expected a Y-up centimeter past stage.')
    before=layer.ExportToString();rng=random.Random(8317)
    try:
        UsdGeom.Xform.Define(stage,ROOT);UsdGeom.Scope.Define(stage,ROOT+'/Looks')
        sand=mat(stage,'Wet_Sandy_Mud',(.31,.225,.135));water=mat(stage,'Bay_Water',(.035,.30,.37),.20,.06);hill=mat(stage,'Distant_Hills',(.25,.36,.19));gold=mat(stage,'Golden_Marsh',(.52,.43,.095));green=mat(stage,'Green_Reeds',(.20,.34,.055));rock=mat(stage,'Pebbles',(.40,.37,.30));sky=mat(stage,'Sky',(.21,.50,.81),emission=.65);cloud=mat(stage,'Clouds',(.92,.96,.98),emission=.35)
        def grid(xmin,xmax,zmin,zmax,nx,nz,func):
            pts=[Gf.Vec3f(xmin+(xmax-xmin)*i/nx,func(xmin+(xmax-xmin)*i/nx,zmin+(zmax-zmin)*j/nz),zmin+(zmax-zmin)*j/nz) for j in range(nz+1) for i in range(nx+1)]
            ids=[]
            for j in range(nz):
                for i in range(nx):
                    k=j*(nx+1)+i;ids.extend((k,k+nx+1,k+nx+2,k+1))
            return pts,ids
        pts,ids=grid(-3400,3400,-3600,1900,100,80,elevation);mesh(stage,ROOT+'/Shore',pts,[4]*(len(ids)//4),ids,sand)
        def wave(x,z,t):
            phase=2*math.pi*t/END
            return 1.8+2.2*math.sin(z/90.+x/300.-phase)+.8*math.sin(z/39.+x/180.-phase*2.)
        pts,wi=grid(-4500,4500,-3900,1900,100,75,lambda x,z:wave(x,z,0));ocean=mesh(stage,ROOT+'/Water',pts,[4]*(len(wi)//4),wi,water)
        for t in range(0,721,60):
            positions,_=grid(-4500,4500,-3900,1900,100,75,lambda x,z:wave(x,z,t));ocean.GetPointsAttr().Set(Vt.Vec3fArray(positions),Usd.TimeCode(t))
        # A shallow winding channel crosses the foreground into the bay.
        channel=[];ci=[]
        for i in range(61):
            z=-250+i*32.;x=330+150*math.sin(z/250.)+42*math.sin(z/81.);w=24+8*math.sin(z/130.)
            for xx in (x-w,x+w):channel.append(Gf.Vec3f(xx,max(2.5,elevation(xx,z)+.6),z))
            if i: k=2*(i-1);ci.extend((k,k+1,k+3,k+2))
        mesh(stage,ROOT+'/Tidal_Channel',channel,[4]*60,ci,water)
        # A long low silhouette leaves the water and marsh as the focal point.
        hills=[]
        for i in range(101):
            x=-6500+i*130.;h=170+75*math.sin(i*.19)+42*math.sin(i*.47)+18*math.cos(i*.83)
            hills.extend([Gf.Vec3f(x,-45,-4000),Gf.Vec3f(x,h,-4000)])
        faces=[]
        for i in range(100):faces.extend((2*i,2*i+1,2*i+3,2*i+2))
        mesh(stage,ROOT+'/Hills',hills,[4]*100,faces,hill)
        mesh(stage,ROOT+'/SkyBackdrop',[(-9000,-700,-4400),(9000,-700,-4400),(9000,4800,-4400),(-9000,4800,-4400)],[4],[0,1,2,3],sky)
        # Low-cost instancing gives thousands of distinct clumps without
        # creating thousands of independent prims.
        inst=UsdGeom.PointInstancer.Define(stage,ROOT+'/MarshGrasses');proto=UsdGeom.Scope.Define(stage,ROOT+'/GrassPrototypes')
        targets=[]
        for j in range(2):
            path=ROOT+'/GrassPrototypes/Clump_%d'%j;blade=[];idx=[]
            for k in range(9):
                a=2*math.pi*k/9.;r=4.+(k%3)*2.;h=30.+(k%4)*8.;x=math.cos(a)*r;z=math.sin(a)*r
                base=len(blade);blade.extend([(x-2,0,z),(x+2,0,z),(x*2,h,z*2)]);idx.extend([base,base+1,base+2])
            g=mesh(stage,path,blade,[3]*9,idx,gold if j==0 else green);targets.append(Sdf.Path(path))
            for t in range(0,721,120):
                wind=5.*math.sin(2*math.pi*t/END+j*.7);arr=[Gf.Vec3f(p[0]+(wind if i%3==2 else 0),p[1],p[2]) for i,p in enumerate(blade)];g.GetPointsAttr().Set(Vt.Vec3fArray(arr),Usd.TimeCode(t))
        inst.CreatePrototypesRel().SetTargets(targets);positions=[];scales=[];orient=[];ids=[]
        for i in range(45000):
            x=rng.uniform(-3200,3200);z=rng.uniform(-3100,1650);y=elevation(x,z);d=z-boundary(x)
            if y<4 or (d>320 and rng.random()>.16):continue
            if rng.random()>.74:continue
            positions.append(Gf.Vec3f(x,y,z));s=rng.uniform(.55,1.35);scales.append(Gf.Vec3f(s,s*rng.uniform(.75,1.5),s));a=rng.uniform(0,2*math.pi);orient.append(Gf.Quath(math.cos(a/2),Gf.Vec3h(0,math.sin(a/2),0)));ids.append(0 if rng.random()<.68 else 1)
        inst.CreatePositionsAttr(Vt.Vec3fArray(positions));inst.CreateScalesAttr(Vt.Vec3fArray(scales));inst.CreateOrientationsAttr(Vt.QuathArray(orient));inst.CreateProtoIndicesAttr(Vt.IntArray(ids))
        pebbles=UsdGeom.PointInstancer.Define(stage,ROOT+'/ShorePebbles');p=UsdGeom.Sphere.Define(stage,ROOT+'/PebblePrototype');p.CreateRadiusAttr(1.);UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(rock);pebbles.CreatePrototypesRel().SetTargets([p.GetPath()])
        xyz=[];sz=[]
        for i in range(1400):
            x=rng.uniform(-3000,3000);z=rng.uniform(-300,1600);y=elevation(x,z);d=z-boundary(x)
            if y<3 or d<0:continue
            r=rng.uniform(2,7);xyz.append(Gf.Vec3f(x,y+.5*r,z));sz.append(Gf.Vec3f(r,r*.5,r*rng.uniform(.8,1.5)))
        pebbles.CreatePositionsAttr(Vt.Vec3fArray(xyz));pebbles.CreateScalesAttr(Vt.Vec3fArray(sz));pebbles.CreateProtoIndicesAttr(Vt.IntArray([0]*len(xyz)))
        boulders=UsdGeom.PointInstancer.Define(stage,ROOT+'/ForegroundBoulders');boulders.CreatePrototypesRel().SetTargets([p.GetPath()]);bp=[];bs=[]
        for i in range(18):
            x=rng.uniform(850,2750);z=rng.uniform(850,1700);r=rng.uniform(22,70);bp.append(Gf.Vec3f(x,elevation(x,z)+r*.3,z));bs.append(Gf.Vec3f(r,r*rng.uniform(.35,.65),r*rng.uniform(.8,1.5)))
        boulders.CreatePositionsAttr(Vt.Vec3fArray(bp));boulders.CreateScalesAttr(Vt.Vec3fArray(bs));boulders.CreateProtoIndicesAttr(Vt.IntArray([0]*len(bp)))
        flowers=UsdGeom.PointInstancer.Define(stage,ROOT+'/Wildflowers');flowerproto=UsdGeom.Sphere.Define(stage,ROOT+'/WildflowerPrototype');flowerproto.CreateRadiusAttr(1.);purple=mat(stage,'Wildflower_Lavender',(.40,.17,.57));UsdShade.MaterialBindingAPI.Apply(flowerproto.GetPrim()).Bind(purple);flowers.CreatePrototypesRel().SetTargets([flowerproto.GetPath()]);fp=[];fs=[]
        for i in range(270):
            x=rng.uniform(500,3000);z=rng.uniform(600,1650);y=elevation(x,z)
            if y<4:continue
            r=rng.uniform(2.,5.);fp.append(Gf.Vec3f(x,y+r*3,z));fs.append(Gf.Vec3f(r,r*1.7,r))
        flowers.CreatePositionsAttr(Vt.Vec3fArray(fp));flowers.CreateScalesAttr(Vt.Vec3fArray(fs));flowers.CreateProtoIndicesAttr(Vt.IntArray([0]*len(fp)))
        clouds=UsdGeom.PointInstancer.Define(stage,ROOT+'/SoftClouds');cp=UsdGeom.Sphere.Define(stage,ROOT+'/CloudPrototype');cp.CreateRadiusAttr(1.);UsdShade.MaterialBindingAPI.Apply(cp.GetPrim()).Bind(cloud);clouds.CreatePrototypesRel().SetTargets([cp.GetPath()]);pos=[];sizes=[]
        for i in range(35):
            x=rng.uniform(-6500,6500);y=rng.uniform(450,1800);z=-4250
            for j in range(rng.randrange(3,6)):
                pos.append(Gf.Vec3f(x+j*90,y+rng.uniform(-25,35),z));sizes.append(Gf.Vec3f(rng.uniform(110,200),rng.uniform(28,58),35))
        clouds.CreatePositionsAttr(Vt.Vec3fArray(pos));clouds.CreateScalesAttr(Vt.Vec3fArray(sizes));clouds.CreateProtoIndicesAttr(Vt.IntArray([0]*len(pos)))
        cam=UsdGeom.Camera.Define(stage,ROOT+'/Camera');cam.CreateFocalLengthAttr(27.);cam.CreateClippingRangeAttr(Gf.Vec2f(1.,30000.))
        cam.AddTransformOp().Set(Gf.Matrix4d(1.).SetLookAt(Gf.Vec3d(0,420,1800),Gf.Vec3d(0,100,-1500),Gf.Vec3d(0,1,0)).GetInverse())
        for name in ('/Environment/ground','/Environment/groundCollider'):
            p=stage.GetPrimAtPath(name)
            if p and p.IsA(UsdGeom.Imageable):UsdGeom.Imageable(p).MakeInvisible()
        stage.SetTimeCodesPerSecond(FPS);stage.SetStartTimeCode(0);stage.SetEndTimeCode(END)
        stage.GetPrimAtPath(ROOT).SetCustomDataByKey('description','Idealized pre-development shoreline inspired by reference; not a surveyed reconstruction or dataset.')
        print('Past shoreline created. Select camera '+ROOT+'/Camera, play the timeline and review. Scene not saved.')
        print('Grass clumps:',len(positions),'pebbles:',len(xyz),'timeline: 0-720 at 60 timecodes/sec.')
    except Exception:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the root layer; do not save.')
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running this script.')
    apply(omni.usd.get_context().get_stage())
