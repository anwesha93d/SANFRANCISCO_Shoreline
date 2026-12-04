"""Move the future side-wall readout to the right and remove the white helmet.

Run in the open future stage with playback paused, after the extra-cyclists and
side-wall script. The display's existing time samples are copied unchanged.
"""
from pxr import Gf,Sdf,Usd,UsdGeom

BASE='/Future_Extra_Cyclists_And_Side_Display_20261129'
WALL=BASE+'/SideWall'
SCREEN=WALL+'/Right_Hand_Readout_20261129'
HELMET=BASE+'/Cyclist_Terracotta/Asset/RiderHelmet'
CAMERA='/Waterfront_Full_View_Camera_20261123'
WATER='/World/Water'

def need(stage,path):
    p=stage.GetPrimAtPath(path)
    if not p:raise RuntimeError('Required scene element is missing: '+path)
    return p

def apply(stage):
    if not stage:raise RuntimeError('Open the future waterfront scene first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(SCREEN):
        print('The readout is already moved and the white band removed. No duplicate was made.');return
    if UsdGeom.GetStageUpAxis(stage)!='Y':raise RuntimeError('Expected the Y-up future scene.')
    wall=need(stage,WALL);panel=need(stage,WALL+'/Readout_Back');glass=need(stage,WALL+'/Glass');helmet=need(stage,HELMET)
    camera=need(stage,CAMERA);water=need(stage,WATER);wa=water.GetAttribute('xformOp:translate')
    water_times=wa.GetTimeSamples();water_vals=[wa.Get(t) for t in water_times]
    pos=panel.GetAttribute('xformOp:translate').Get();points=glass.GetAttribute('points').Get()
    if not pos or not points or len(points)!=98:raise RuntimeError('The existing side wall is not in the expected form.')
    children=[]
    for p in wall.GetChildren():
        n=p.GetName()
        if n in ('Readout_Back','Title','YearLabel','RiseLabel','Note','DecimalPoint') or n.startswith('Year_') or n.startswith('Rise_'):
            if not layer.GetPrimAtPath(p.GetPath()):raise RuntimeError('Display element is not authored in the editable root layer: '+str(p.GetPath()))
            children.append(p)
    if len(children)!=62:raise RuntimeError('The animated wall display differs from the expected layout; no changes made.')
    # Determine screen-right in the current view, and choose a point about
    # toward the open end of that side of the existing curved glass wall.
    cache=UsdGeom.XformCache(Usd.TimeCode(stage.GetStartTimeCode()))
    glass_matrix=cache.GetLocalToWorldTransform(glass)
    edge=[glass_matrix.Transform(Gf.Vec3d(points[2*i])) for i in range(49)]
    right=cache.GetLocalToWorldTransform(camera).TransformDir(Gf.Vec3d(1,0,0));right[1]=0
    if right.GetLength()<1e-6:raise RuntimeError('The camera direction could not be determined.')
    right.Normalize();middle=edge[24]
    index=max((8,40),key=lambda i:Gf.Dot(edge[i]-middle,right))
    if Gf.Dot(edge[index]-middle,right)<50.:raise RuntimeError('The right-hand wall position could not be determined.')
    tangent=edge[index-1]-edge[index+1]
    if tangent[0]<0:tangent=-tangent
    tangent[1]=0
    if tangent.GetLength()<1e-6:raise RuntimeError('The wall direction could not be determined.')
    tangent.Normalize()
    import math
    yaw=math.degrees(math.atan2(-tangent[2],tangent[0]))
    old_center=Gf.Vec3d(*pos);target=Gf.Vec3d(edge[index][0],old_center[1],edge[index][2]+4.)
    transform=Gf.Matrix4d(1.).SetTranslate(-old_center)*Gf.Matrix4d(1.).SetRotate(Gf.Rotation(Gf.Vec3d(0,1,0),yaw))*Gf.Matrix4d(1.).SetTranslate(target)
    before=layer.ExportToString()
    try:
        moved=UsdGeom.Xform.Define(stage,SCREEN);moved.AddTransformOp().Set(transform)
        for prim in children:
            dest=Sdf.Path(SCREEN).AppendChild(prim.GetName())
            if not Sdf.CopySpec(layer,prim.GetPath(),layer,dest):raise RuntimeError('Could not move display component: '+str(prim.GetPath()))
        # Deactivate only the old, overlapping screen parts. The copies retain
        # the original segment visibility animation and material bindings.
        for prim in children:prim.SetActive(False)
        UsdGeom.Imageable(helmet).MakeInvisible()
        if wa.GetTimeSamples()!=water_times or [wa.Get(t) for t in water_times]!=water_vals:raise RuntimeError('Water animation unexpectedly changed.')
        stage.GetPrimAtPath(SCREEN).SetCustomDataByKey('description','Original future water-rise display moved to the open right-hand part of the curved glass wall.')
        print('Screen moved right along the wall; white cyclist head band removed. Scene not saved.')
    except Exception:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the root layer; do not save the scene.')
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage())
