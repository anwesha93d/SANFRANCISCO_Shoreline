"""Ground the city buildings on an illustrative, locally shaped shoreline.

Run inside the open Composer stage. Only new city-scoped geometry is authored;
existing skyline meshes, windows, water, lights and animation remain intact.
"""
import math, uuid
from pathlib import Path
from collections import defaultdict
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

COAST=Sdf.Path('/SanFrancisco_City_Backdrop/ColoredWaterfront')
CITY=COAST.AppendPath('CityPlacement/City')
LAND=COAST.AppendChild('CoastalLand')
NEW=COAST.AppendChild('CityGrounding')
WATER=Sdf.Path('/World/Water')
BRIDGE=Sdf.Path('/World/Golden_Gate_Bridge_Connected')
GRID=64
ASSET_ROOT=Sdf.Path('/CityGrounding')
ASSET_DIR=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\city_grounding')

def _bounds(p,t=0):
    b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
    if b.IsEmpty(): raise RuntimeError('Cannot measure '+str(p.GetPath()))
    return b

def _motion(stage):
    out=[]
    for path in (WATER,BRIDGE,Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck')):
        p=stage.GetPrimAtPath(path);a=p.GetAttribute('xformOp:translate') if p else None
        if not a: raise RuntimeError('Expected waterfront animation is missing: '+str(path))
        times=a.GetTimeSamples();out.append((str(a.GetPath()),tuple(times),tuple(a.Get(Usd.TimeCode(t)) for t in times)))
    return (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),tuple(out))

def _hull(points):
    points=sorted(set(points))
    if len(points)<3: raise RuntimeError('City footprint is too small.')
    def cross(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    lower=[]
    for p in points:
        while len(lower)>=2 and cross(lower[-2],lower[-1],p)<=0: lower.pop()
        lower.append(p)
    upper=[]
    for p in reversed(points):
        while len(upper)>=2 and cross(upper[-2],upper[-1],p)<=0: upper.pop()
        upper.append(p)
    return lower[:-1]+upper[:-1]

def _inside(hull,x,z):
    for a,b in zip(hull,hull[1:]+hull[:1]):
        if (b[0]-a[0])*(z-a[1])-(b[1]-a[1])*(x-a[0]) < -1e-4: return False
    return True

def _mesh(stage,path,pts,faces,mat,counts=None):
    mesh=UsdGeom.Mesh.Define(stage,path)
    points=Vt.Vec3fArray(pts)
    mesh.CreatePointsAttr(points);mesh.CreateFaceVertexCountsAttr(Vt.IntArray(counts if counts is not None else [4]*(len(faces)//4)))
    mesh.CreateFaceVertexIndicesAttr(Vt.IntArray(faces));mesh.CreateSubdivisionSchemeAttr('none')
    mesh.CreateDoubleSidedAttr(True)
    ext=UsdGeom.PointBased.ComputeExtent(points)
    mesh.CreateExtentAttr(ext)
    if not UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mat):
        raise RuntimeError('Could not bind city foundation material.')
    return mesh

def _copy_material(stage,name,source):
    """Create a compact local USD Preview Surface matching the source."""
    surface=source.GetPrim().GetChild('Surface')
    if not surface: raise RuntimeError('Missing source material shader: '+str(source.GetPath()))
    color=surface.GetAttribute('inputs:diffuseColor').Get()
    rough=surface.GetAttribute('inputs:roughness').Get()
    if color is None: raise RuntimeError('Missing source material color: '+str(source.GetPath()))
    path=ASSET_ROOT.AppendPath('Looks/'+name)
    mat=UsdShade.Material.Define(stage,path);shader=UsdShade.Shader.Define(stage,path.AppendChild('Surface'))
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(color)
    shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(float(rough) if rough is not None else .7)
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
    return mat

def preflight(stage):
    if not stage: raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected the Y-up centimeter waterfront stage.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=1240 or stage.GetTimeCodesPerSecond()!=60:
        raise RuntimeError('Expected the 0–1240 waterfront animation.')
    coast=stage.GetPrimAtPath(COAST);city=stage.GetPrimAtPath(CITY);land=stage.GetPrimAtPath(LAND);water=stage.GetPrimAtPath(WATER)
    if not all((coast,city,land,water)) or not land.IsA(UsdGeom.Mesh): raise RuntimeError('Expected city, land or water is missing.')
    if stage.GetPrimAtPath(NEW): raise RuntimeError('The city grounding already exists.')
    for p in (coast,city,land):
        if UsdGeom.Imageable(p).ComputeVisibility(0)==UsdGeom.Tokens.invisible: raise RuntimeError('City or land is hidden: '+str(p.GetPath()))
    landbox=_bounds(land); waterbox=_bounds(water); citybox=_bounds(city)
    # Slightly above the original land plane to avoid coplanar flickering.
    top=float(landbox.GetMax()[1])+.10;water_y=float(waterbox.GetMax()[1]); endwater=float(_bounds(water,1120).GetMax()[1])
    if not (endwater+1<top<water_y+250): raise RuntimeError('City land or water heights differ from expected.')
    parent_m=UsdGeom.XformCache(0).GetLocalToWorldTransform(coast)
    if abs(parent_m.GetDeterminant())<1e-10: raise RuntimeError('City transform cannot be inverted.')
    landmat=UsdShade.MaterialBindingAPI(land).ComputeBoundMaterial()[0]
    if not landmat: raise RuntimeError('City land material is missing.')
    # Existing colored city consists of locally referenced, static building tiles.
    tiles=[];materials={}
    for p in Usd.PrimRange(city):
        if not p.IsA(UsdGeom.Mesh) or p.GetName().endswith('_window'): continue
        m=UsdGeom.Mesh(p);attrs=(m.GetPointsAttr(),m.GetFaceVertexCountsAttr(),m.GetFaceVertexIndicesAttr())
        if any(not a or a.GetTimeSamples() for a in attrs): raise RuntimeError('A city tile is animated: '+str(p.GetPath()))
        pts,counts,ids=(a.Get() for a in attrs)
        if pts is None or counts is None or ids is None or sum(counts)!=len(ids): raise RuntimeError('Invalid city tile: '+str(p.GetPath()))
        material=UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0]
        if not material: raise RuntimeError('Building material is missing: '+str(p.GetPath()))
        matrix=UsdGeom.XformCache(0).GetLocalToWorldTransform(p)
        # Building source meshes use Z-up; their Z direction must map to +Y.
        d=matrix.TransformDir(Gf.Vec3d(0,0,1))
        if d[1]<=0 or abs(d[0])>1e-5 or abs(d[2])>1e-5: raise RuntimeError('Unexpected city tile orientation.')
        materials[str(material.GetPath())]=material
        tiles.append((p,pts,counts,ids,matrix,str(material.GetPath())))
    if len(tiles)<100 or len(materials)<3: raise RuntimeError('Expected colored skyline tiles are incomplete.')
    return {'stage':stage,'root':root,'before':root.ExportToString(),'coast':coast,'city':city,'land':land,
            'top':top,'water_y':water_y,'citybox':citybox,'landmat':landmat,'parent_inv':parent_m.GetInverse(),
            'tiles':tiles,'materials':materials,'motion':_motion(stage)}

def apply(stage,plan):
    if plan.get('stage')!=stage or stage.GetPrimAtPath(NEW): raise RuntimeError('City changed after preflight.')
    root=plan['root'];top=plan['top'];inv=plan['parent_inv'];asset_path=None
    try:
        # Identify actual bottom edges from the existing generated facade quads.
        # Each edge is retained with its original material; roofs/windows are untouched.
        segments=[];xy=[]
        for p,pts,counts,ids,matrix,matpath in plan['tiles']:
            off=0
            for n in counts:
                if n==4:
                    a,b,c,d=(pts[ids[off+j]] for j in range(4))
                    if abs(a[2]-b[2])<1e-4 and abs(c[2]-d[2])<1e-4 and c[2]-a[2]>.01:
                        q=matrix.Transform(Gf.Vec3d(a));r=matrix.Transform(Gf.Vec3d(b))
                        if abs(q[1]-r[1])>.01: raise RuntimeError('Unexpected building bottom edge.')
                        segments.append((q,r,matpath));xy.append((float(q[0]),float(q[2])));xy.append((float(r[0]),float(r[2])))
                off+=n
        if len(segments)<10000: raise RuntimeError('Unexpectedly few building walls; no changes made.')
        landmesh=UsdGeom.Mesh(plan['land']);landm=UsdGeom.XformCache(0).GetLocalToWorldTransform(plan['land'])
        outline=[landm.Transform(Gf.Vec3d(v)) for v in landmesh.GetPointsAttr().Get()[1:]]
        hull=_hull(xy+[(float(p[0]),float(p[2])) for p in outline]);cx=sum(x for x,z in hull)/len(hull);cz=sum(z for x,z in hull)/len(hull)
        # Keep a modest buffer around the city so even border buildings have land.
        hull=[(cx+(x-cx)*1.015,cz+(z-cz)*1.015) for x,z in hull]
        xmin=min(x for x,z in hull);xmax=max(x for x,z in hull);zmin=min(z for x,z in hull);zmax=max(z for x,z in hull)
        dx=(xmax-xmin)/GRID;dz=(zmax-zmin)/GRID
        if not (20<dx<500 and 20<dz<500): raise RuntimeError('Unexpected skyline dimensions.')
        # Per-cell minimum heights provide conservative terrain: no terrain
        # triangle exceeds the lowest building base in that cell.
        inf=float('inf');cell=[[inf]*GRID for _ in range(GRID)]
        for q,r,_ in segments:
            # Include entire wall edges, not just endpoints: nearby grid cells
            # must not rise through a long building wall between its corners.
            steps=max(1,math.ceil(max(abs(r[0]-q[0])/dx,abs(r[2]-q[2])/dz)))
            for k in range(steps+1):
                u=k/steps;x=q[0]+(r[0]-q[0])*u;z=q[2]+(r[2]-q[2])*u
                i=max(0,min(GRID-1,int((x-xmin)/dx)));j=max(0,min(GRID-1,int((z-zmin)/dz)))
                for a in range(max(0,i-1),min(GRID,i+2)):
                    for b in range(max(0,j-1),min(GRID,j+2)):
                        cell[a][b]=min(cell[a][b],float(q[1]))
        # Lift the grid a hair over the apron to avoid z-fighting.
        height=[[top+.08]* (GRID+1) for _ in range(GRID+1)]
        for i in range(GRID+1):
            for j in range(GRID+1):
                vals=[cell[a][b] for a in (i-1,i) for b in (j-1,j) if 0<=a<GRID and 0<=b<GRID and cell[a][b]<inf]
                if vals: height[i][j]=max(top+.08,min(vals)-1.0)
        # Only quads entirely inside the hull receive raised terrain. The
        # underlying low ground and apron cover the outer city perimeter.
        valid=[[False]*GRID for _ in range(GRID)]
        for i in range(GRID):
            for j in range(GRID):
                valid[i][j]=all(_inside(hull,xmin+(i+a)*dx,zmin+(j+b)*dz) for a,b in ((0,0),(1,0),(1,1),(0,1)))
        def terrain(x,z):
            u=max(0.,min(GRID-1e-9,(x-xmin)/dx));v=max(0.,min(GRID-1e-9,(z-zmin)/dz));i=int(u);j=int(v);u-=i;v-=j
            if not valid[i][j]: return top
            # This matches the diagonal triangulation of the rendered quad.
            h00=height[i][j];h10=height[i+1][j];h11=height[i+1][j+1];h01=height[i][j+1]
            return h00+(h10-h00)*u+(h11-h10)*v if v<=u else h00+(h11-h01)*u+(h01-h00)*v
        # Store detailed new meshes in a separate binary layer; the user's
        # main stage only gains a small reference. Existing source assets stay
        # untouched and the added dependency remains inside the workspace.
        ground_stage=Usd.Stage.CreateInMemory()
        ground_stage.SetDefaultPrim(UsdGeom.Xform.Define(ground_stage,ASSET_ROOT).GetPrim())
        UsdGeom.SetStageUpAxis(ground_stage,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(ground_stage,.01)
        landmat=_copy_material(ground_stage,'Land',plan['landmat'])
        materials={path:_copy_material(ground_stage,'Facade_%02d'%i,mat) for i,(path,mat) in enumerate(plan['materials'].items())}
        def local(x,y,z): return Gf.Vec3f(inv.Transform(Gf.Vec3d(x,y,z)))
        # An irregular, low sloped shore reaches water with no vertical slab.
        n=len(hull);apron=[local(cx,top,cz)]+[local(x,top,z) for x,z in hull]
        apron += [local(cx+(x-cx)*1.04,plan['water_y']-25,cz+(z-cz)*1.04) for x,z in hull]
        faces=[];apron_counts=[]
        for i in range(n):
            j=(i+1)%n;faces.extend([0,1+i,1+j]);apron_counts.append(3)
            faces.extend([1+i,1+n+i,1+n+j,1+j]);apron_counts.append(4)
        _mesh(ground_stage,ASSET_ROOT.AppendChild('LowShoreApron'),apron,faces,landmat,apron_counts)
        tpts=[local(xmin+i*dx,height[i][j],zmin+j*dz) for i in range(GRID+1) for j in range(GRID+1)]
        tfaces=[]
        for i in range(GRID):
            for j in range(GRID):
                if valid[i][j]:
                    a=i*(GRID+1)+j;b=(i+1)*(GRID+1)+j;c=b+1;d=a+1
                    # Match the terrain calculation to the rendered diagonal.
                    tfaces.extend([a,b,c,a,c,d])
        _mesh(ground_stage,ASSET_ROOT.AppendChild('CityTerrain'),tpts,tfaces,landmat,[3]*(len(tfaces)//3))
        groups=defaultdict(lambda:[[],[],{}]);maxgap=0.;count=0
        for q,r,matpath in segments:
            tq=terrain(q[0],q[2]);tr=terrain(r[0],r[2])
            if tq>q[1]+.01 or tr>r[1]+.01: raise RuntimeError('Terrain intersects a building base.')
            if max(q[1]-tq,r[1]-tr)<.05: continue
            pts,faces,lookup=groups[matpath]
            def index(x,y,z):
                key=(float(x),float(y),float(z))
                if key not in lookup:
                    lookup[key]=len(pts);pts.append(local(*key))
                return lookup[key]
            # Extend down to the low apron: raised terrain occludes the lower
            # part and guarantees contact even where an edge crosses grid cells.
            faces.extend([index(q[0],top-.1,q[2]),index(r[0],top-.1,r[2]),index(r[0],r[1],r[2]),index(q[0],q[1],q[2])])
            maxgap=max(maxgap,q[1]-tq,r[1]-tr);count+=1
        for i,(matpath,(pts,faces,lookup)) in enumerate(groups.items()):
            _mesh(ground_stage,ASSET_ROOT.AppendChild('Foundation_%02d'%i),pts,faces,materials[matpath])
        ASSET_DIR.mkdir(parents=True,exist_ok=True)
        asset_path=ASSET_DIR/('city_grounding_'+uuid.uuid4().hex+'.usdc')
        if asset_path.exists() or not ground_stage.GetRootLayer().Export(str(asset_path)):
            raise RuntimeError('Could not create a compact city grounding asset.')
        if not asset_path.is_file() or asset_path.stat().st_size<10000:
            raise RuntimeError('The city grounding asset is incomplete.')
        ref=UsdGeom.Xform.Define(stage,NEW)
        if not ref.GetPrim().GetReferences().AddReference(str(asset_path).replace('\\','/')):
            raise RuntimeError('Could not attach the city grounding asset.')
        if not stage.GetPrimAtPath(NEW.AppendChild('CityTerrain')):
            raise RuntimeError('The city terrain did not compose.')
        if _motion(stage)!=plan['motion']: raise RuntimeError('Waterfront animation or timeline changed unexpectedly.')
        print('City grounded: %d building edges, terrain grid %dx%d, max visible foundation at edge %.1f cm.'%(count,GRID,GRID,maxgap))
        print('Created compact city grounding asset: '+str(asset_path))
        print('Existing building roofs, windows and waterfront animation were not changed. Scene not saved.')
    except Exception as error:
        if not root.ImportFromString(plan['before']) or root.ExportToString()!=plan['before']:
            raise RuntimeError('Could not restore the stage. Do not save.') from error
        if asset_path is not None and asset_path.is_file():
            try: asset_path.unlink()
            except OSError: print('Could not remove unused generated asset: '+str(asset_path))
        raise RuntimeError('No changes kept; prior scene restored. '+str(error)) from error

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback first.')
    stage=omni.usd.get_context().get_stage();apply(stage,preflight(stage))
