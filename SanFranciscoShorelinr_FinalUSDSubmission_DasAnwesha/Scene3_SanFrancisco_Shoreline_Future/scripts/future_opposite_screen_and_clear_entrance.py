"""Move the future wall readout to the other side and clear its entrance.

Run in the open future scene with playback paused, after the side-wall and
screen-move scripts. Leaves the future water data and readout animation intact.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

BASE='/Future_Extra_Cyclists_And_Side_Display_20261129'
WALL=BASE+'/SideWall'
SCREEN=WALL+'/Right_Hand_Readout_20261129'
CONNECTOR='/World/Waterfront_Reference_Models/SEPARATE_connection_deck'
WATER='/World/Water'
MARK=WALL+'/Clear_Entrance_And_Opposite_Screen_20261129'

def need(stage,path):
    p=stage.GetPrimAtPath(path)
    if not p:raise RuntimeError('Required scene element is missing: '+path)
    return p

def clip_strip(points,world,low,high):
    """Clip a continuous two-vertex strip against a world-X opening."""
    if len(points)!=98:raise RuntimeError('Unexpected glass strip geometry.')
    out=[];indices=[];crossings=[]
    for i in range(48):
        a0,a1=Gf.Vec3d(points[2*i]),Gf.Vec3d(points[2*i+1])
        b0,b1=Gf.Vec3d(points[2*i+2]),Gf.Vec3d(points[2*i+3])
        x0=world.Transform(a0)[0];x1=world.Transform(b0)[0]
        cuts=[0.,1.]
        if abs(x1-x0)>1e-8:
            for x in (low,high):
                u=(x-x0)/(x1-x0)
                if 0.<u<1.:cuts.append(u)
        cuts.sort()
        for u,v in zip(cuts,cuts[1:]):
            xm=x0+(x1-x0)*(u+v)*.5
            if low<xm<high:continue
            q=[a0+(b0-a0)*u,a1+(b1-a1)*u,a1+(b1-a1)*v,a0+(b0-a0)*v]
            index=len(out);out.extend(Gf.Vec3f(p) for p in q);indices.extend((index,index+1,index+2,index+3))
        for u in cuts[1:-1]:
            crossings.append((world.Transform(a0+(b0-a0)*u),world.Transform(a1+(b1-a1)*u)))
    if len(crossings)!=2 or not out:raise RuntimeError('Could not form exactly one opening in the side wall.')
    return Vt.Vec3fArray(out),Vt.IntArray([4]*(len(indices)//4)),Vt.IntArray(indices),crossings

def apply(stage):
    if not stage:raise RuntimeError('Open the future waterfront scene first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(MARK):
        print('The opposite screen and clear entrance are already in place. No changes made.');return
    wall=need(stage,WALL);screen=need(stage,SCREEN);glass=need(stage,WALL+'/Glass');connector=need(stage,CONNECTOR)
    water=need(stage,WATER);wa=water.GetAttribute('xformOp:translate');water_times=wa.GetTimeSamples();water_values=[wa.Get(t) for t in water_times]
    start=float(stage.GetStartTimeCode());cache=UsdGeom.XformCache(Usd.TimeCode(start))
    bbox=UsdGeom.BBoxCache(Usd.TimeCode(start),['default','render','proxy']).ComputeWorldBound(connector).ComputeAlignedRange()
    if bbox.IsEmpty():raise RuntimeError('The entrance connector has no visible geometry. Load it before running this script.')
    minimum,maximum=bbox.GetMin(),bbox.GetMax();low=float(minimum[0])-5.;high=float(maximum[0])+5.
    if not 150.<high-low<600.:raise RuntimeError('The connector has an unexpected width; no changes made.')
    raw=glass.GetAttribute('points').Get();glassworld=cache.GetLocalToWorldTransform(glass)
    if not raw or len(raw)!=98:raise RuntimeError('The glass wall does not have the expected geometry.')
    edge=[glassworld.Transform(Gf.Vec3d(raw[2*i])) for i in range(49)]
    if not (minimum[2]-30<edge[24][2]<maximum[2]+30):raise RuntimeError('The connector does not meet this glass wall; no changes made.')
    strips=[]
    for name in ('Glass','Top','DataLine'):
        prim=need(stage,WALL+'/'+name);geom=UsdGeom.Mesh(prim)
        if not geom or geom.GetPointsAttr().GetTimeSamples():raise RuntimeError('Unexpected animated wall geometry: '+name)
        points=geom.GetPointsAttr().Get();trans=cache.GetLocalToWorldTransform(prim)
        strips.append((geom,clip_strip(points,trans,low,high)))
    screenpos=need(stage,SCREEN+'/Readout_Back').GetAttribute('xformOp:translate').Get()
    op=screen.GetAttribute('xformOp:transform')
    if not screenpos or not op or op.GetTimeSamples():raise RuntimeError('The existing readout placement differs from the expected layout.')
    original=Gf.Vec3d(*screenpos);current=cache.GetLocalToWorldTransform(screen).Transform(original)
    index=max((8,40),key=lambda i:(edge[i]-current).GetLength())
    target_edge=edge[index]
    if low<target_edge[0]<high:raise RuntimeError('The proposed readout position overlaps the entrance.')
    tangent=edge[index-1]-edge[index+1]
    if tangent[0]<0:tangent=-tangent
    tangent[1]=0.
    if tangent.GetLength()<1e-8:raise RuntimeError('Cannot determine the wall angle.')
    tangent.Normalize();yaw=math.degrees(math.atan2(-tangent[2],tangent[0]))
    target=Gf.Vec3d(target_edge[0],original[1],target_edge[2]+4.)
    # Screen children store the original world-space geometry; rotate around
    # their center and re-anchor to the other end of the same wall.
    new_matrix=Gf.Matrix4d(1.).SetTranslate(-original)*Gf.Matrix4d(1.).SetRotate(Gf.Rotation(Gf.Vec3d(0,1,0),yaw))*Gf.Matrix4d(1.).SetTranslate(target)
    frame=UsdShade.Material(need(stage,WALL+'/Looks/Frame'))
    posts=[]
    for p in wall.GetChildren():
        if p.GetName().startswith('Post_'):
            pos=cache.GetLocalToWorldTransform(p).ExtractTranslation()
            if low<pos[0]<high and minimum[2]-30<pos[2]<maximum[2]+30:
                a=UsdGeom.Imageable(p).GetVisibilityAttr()
                if a.GetTimeSamples():raise RuntimeError('Entrance frame post has unexpected visibility animation.')
                posts.append(p)
    if not posts:raise RuntimeError('No central glass post found at the connector; no changes made.')
    before=layer.ExportToString()
    try:
        UsdGeom.Scope.Define(stage,MARK)
        for geom,(points,counts,indices,crossings) in strips:
            geom.GetPointsAttr().Set(points);geom.GetFaceVertexCountsAttr().Set(counts);geom.GetFaceVertexIndicesAttr().Set(indices)
        for p in posts:UsdGeom.Imageable(p).MakeInvisible()
        wall_to_world=cache.GetLocalToWorldTransform(wall);world_to_wall=wall_to_world.GetInverse()
        for i,(bottom,top) in enumerate(strips[0][1][3]):
            center=world_to_wall.Transform((bottom+top)*.5);h=(top-bottom).GetLength()
            p=UsdGeom.Cube.Define(stage,MARK+'/OpeningPost_%d'%i);p.CreateSizeAttr(1);p.AddTranslateOp().Set(center);p.AddScaleOp().Set(Gf.Vec3f(3.,h,3.));UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(frame)
        op.Set(new_matrix)
        if wa.GetTimeSamples()!=water_times or [wa.Get(t) for t in water_times]!=water_values:raise RuntimeError('Existing water values unexpectedly changed.')
        print('Screen moved to the other side and the entrance opened to the connector width. Scene not saved.')
    except Exception:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the root layer. Do not save the scene.')
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage())
