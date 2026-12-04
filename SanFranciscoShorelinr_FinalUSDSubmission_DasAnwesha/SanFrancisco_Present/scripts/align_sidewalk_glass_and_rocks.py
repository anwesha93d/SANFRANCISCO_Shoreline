"""Align the user-placed sidewalk, existing digital wall, and shoreline rocks.

Run in Omniverse with the present scene open, including the newly added
HQ_free_long_sidewalk_3 asset. Changes are unsaved until the user saves.
The glass wall display animation and CSV keyframes are left intact.
"""
import math
from pxr import Usd, UsdGeom, Sdf, Gf
from pathlib import Path

SIDEWALK='/World/HQ_free_long_sidewalk_3'
WALL='/World/Present_Digital_Glass_Wall'
BRIDGE='/World/Golden_Gate_Bridge_Connected'
WATER='/World/Present_Water/Water_Surface'

def run(stage):
    if not stage: raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer=stage.GetRootLayer()
    if not layer.realPath or Path(layer.realPath).name.lower()!='sanfrancisco_present.usd': raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer: raise RuntimeError('Set the present USD root layer as the edit target.')
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected a Y-up, centimetre stage.')
    world=stage.GetPrimAtPath('/World');sidewalk=stage.GetPrimAtPath(SIDEWALK);wall=stage.GetPrimAtPath(WALL);bridge=stage.GetPrimAtPath(BRIDGE);water=stage.GetPrimAtPath(WATER)
    if not all([world,sidewalk,wall,bridge,water]): raise RuntimeError('Sidewalk, digital wall, bridge, or present water not found in the open stage.')
    if UsdGeom.Imageable(sidewalk).ComputeVisibility()=='invisible': raise RuntimeError('The added sidewalk is hidden; make it visible first.')
    for p in (sidewalk,bridge): stage.Load(p.GetPath())
    rocks=[p for p in world.GetAllChildren() if p.GetName().startswith('Moss_Rock_') and p.IsActive()]
    for p in rocks: stage.Load(p.GetPath())
    rocks=[p for p in rocks if UsdGeom.Imageable(p).ComputeVisibility()!='invisible']
    rocks.sort(key=lambda p:p.GetName())
    if not rocks: raise RuntimeError('No visible Moss_Rock_ shoreline assets were found.')
    def box(prim):
        cache=UsdGeom.BBoxCache(Usd.TimeCode.Default(),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy])
        b=cache.ComputeRelativeBound(prim,world).ComputeAlignedBox()
        if b.IsEmpty(): raise RuntimeError('Could not find geometry for '+str(prim.GetPath()))
        return b
    def ops_for(prim,required):
        ordered=UsdGeom.Xformable(prim).GetOrderedXformOps()
        d={o.GetOpName():o for o in ordered}
        if set(d)!=set(required) or any(o.GetTimeSamples() for o in ordered):
            raise RuntimeError('Unexpected or animated transforms on '+str(prim.GetPath())+'; no changes made.')
        return d
    sidewalk_ops=ops_for(sidewalk,['xformOp:translate','xformOp:rotateXYZ','xformOp:scale'])
    rock_ops=[ops_for(p,['xformOp:translate','xformOp:rotateXYZ','xformOp:scale']) for p in rocks]
    wall_x=UsdGeom.Xformable(wall);wall_original_ops=wall_x.GetOrderedXformOps()
    if wall_original_ops: raise RuntimeError('The digital wall already has a transform; please share the current scene view before adjusting it.')
    if not stage.GetPrimAtPath(WALL+'/Monthly_Level_Line'): raise RuntimeError('The digital water-level line is missing.')
    for name in ('Panel_00','Support_00','Top_Rail'):
        if not layer.GetPrimAtPath(WALL+'/'+name): raise RuntimeError('A glass wall panel or support is missing from the root layer.')
    saved=[]
    for ops in [sidewalk_ops]+rock_ops:
        for op in ops.values(): saved.append((op,op.Get()))
    original_wall_ops=list(wall_original_ops)
    extensions=[]
    try:
        # Level and straighten the user's almost-horizontal sidewalk.
        rot=sidewalk_ops['xformOp:rotateXYZ']; r=rot.Get()
        yaw=round(float(r[1])/90.0)*90.0
        if int(round(yaw/90))%2==0: raise RuntimeError('The sidewalk is not aligned lengthwise with the shoreline.')
        rot.Set(type(r)(0,yaw,0))
        sb=box(sidewalk);bb=box(bridge);wt=box(water)
        left,right=sb.GetMin()[0],sb.GetMax()[0]
        desired_left=max(left,bb.GetMax()[0]+200.0)
        desired_right=min(right,wt.GetMax()[0]-100.0)
        length=right-left; desired_length=desired_right-desired_left
        if length<=0 or desired_length<1000 or desired_length>length+1:
            raise RuntimeError('Could not safely fit the sidewalk between the bridge and the water edge.')
        # The asset runs along its local Z axis; adjust only its length.
        scale_op=sidewalk_ops['xformOp:scale'];sv=scale_op.Get()
        scale_op.Set(type(sv)(sv[0],sv[1],sv[2]*desired_length/length))
        sb=box(sidewalk);delta=(desired_left+desired_right)/2-(sb.GetMin()[0]+sb.GetMax()[0])/2
        trans=sidewalk_ops['xformOp:translate'];tv=trans.Get();trans.Set(type(tv)(tv[0]+delta,tv[1],tv[2]))
        sb=box(sidewalk); rb=[box(p) for p in rocks]
        walk_center_z=(sb.GetMin()[2]+sb.GetMax()[2])/2
        rocks_center_z=sum((b.GetMin()[2]+b.GetMax()[2])/2 for b in rb)/len(rb)
        water_side=1 if rocks_center_z>=walk_center_z else -1
        edge=sb.GetMax()[2] if water_side==1 else sb.GetMin()[2]
        # Put the glass on the rock/water side, just beyond the sidewalk edge.
        wb=box(wall); wall_z=(wb.GetMin()[2]+wb.GetMax()[2])/2
        wall_x_center=(wb.GetMin()[0]+wb.GetMax()[0])/2
        target_x=(sb.GetMin()[0]+sb.GetMax()[0])/2
        wall_top=wb.GetMax()[1]; target_top=sb.GetMax()[1]+180.0
        align=wall_x.AddTranslateOp(opSuffix='shoreAlignment')
        shift=Gf.Vec3d(target_x-wall_x_center,target_top-wall_top,edge+water_side*12.0-wall_z)
        align.Set(shift)
        wb=box(wall)
        # Extend the same glass panels and top rail to the ends of the walk.
        # Existing text and animated level line remain unchanged in the middle.
        inner_min,inner_max=wb.GetMin()[0],wb.GetMax()[0]
        outer_min,outer_max=sb.GetMin()[0]+5.0,sb.GetMax()[0]-5.0
        if inner_min<outer_min-10 or inner_max>outer_max+10:
            raise RuntimeError('The existing wall is longer than the sidewalk; no changes made.')
        def clone_shape(template,name,world_center,width=None):
            path=WALL+'/'+name
            if stage.GetPrimAtPath(path): raise RuntimeError('Extension already exists: '+name)
            if not Sdf.CopySpec(layer,Sdf.Path(WALL+'/'+template),layer,Sdf.Path(path)):
                raise RuntimeError('Could not extend glass panels.')
            extensions.append(path)
            p=stage.GetPrimAtPath(path);ops={o.GetOpName():o for o in UsdGeom.Xformable(p).GetOrderedXformOps()}
            pos=ops['xformOp:translate'].Get();ops['xformOp:translate'].Set(type(pos)(world_center-shift[0],pos[1],pos[2]))
            if width is not None:
                size=ops['xformOp:scale'].Get();ops['xformOp:scale'].Set(type(size)(width,size[1],size[2]))
        for side,a,b in [('Left',outer_min,inner_min),('Right',inner_max,outer_max)]:
            span=b-a
            if span<=4: continue
            n=int(math.ceil(span/200.0)); step=span/n
            for i in range(n):
                clone_shape('Panel_00','Extension_%s_Panel_%02d'%(side,i),a+(i+.5)*step,max(1,step-2))
                clone_shape('Support_00','Extension_%s_Post_%02d'%(side,i),a+i*step)
            clone_shape('Support_00','Extension_%s_Last_Post'%side,b)
            clone_shape('Top_Rail','Extension_%s_Top_Rail'%side,(a+b)/2,span)
        wb=box(wall)
        # Shrink oversized rock clusters conservatively, space them along the
        # shoreline and sink their lower portions beneath the water surface.
        water_top=wt.GetMax()[1]; walk_min,walk_max=sb.GetMin()[0],sb.GetMax()[0]
        for i,(p,ops) in enumerate(zip(rocks,rock_ops)):
            original=box(p); height=original.GetMax()[1]-original.GetMin()[1]
            if height<=0: raise RuntimeError('Unexpected rock height for '+p.GetName())
            ratio=min(1.0,150.0/height)
            so=ops['xformOp:scale'];sv=so.Get();so.Set(type(sv)(sv[0]*ratio,sv[1]*ratio,sv[2]*ratio))
            rb=box(p); half=(rb.GetMax()[0]-rb.GetMin()[0])/2
            if half*2>=walk_max-walk_min-100: raise RuntimeError('Rock cluster is too wide for the shoreline.')
            fraction=(i+1)/(len(rocks)+1)
            target=walk_min+fraction*(walk_max-walk_min)
            target=max(walk_min+half+20,min(walk_max-half-20,target))
            dx=target-(rb.GetMin()[0]+rb.GetMax()[0])/2
            dy=(water_top-35.0)-rb.GetMin()[1]
            if water_side==1: dz=(wb.GetMax()[2]+35.0)-rb.GetMin()[2]
            else: dz=(wb.GetMin()[2]-35.0)-rb.GetMax()[2]
            op=ops['xformOp:translate'];v=op.Get();op.Set(type(v)(v[0]+dx,v[1]+dy,v[2]+dz))
        print('Aligned sidewalk and digital wall; arranged',len(rocks),'rock groups on the water side.')
        print('Glass display keyframes were preserved. Review the scene and save manually if satisfied.')
    except Exception:
        for path in reversed(extensions): stage.RemovePrim(path)
        for op,value in saved: op.Set(value)
        wall_x.SetXformOpOrder(original_wall_ops)
        raise

if __name__=='__main__':
    import omni.usd
    run(omni.usd.get_context().get_stage())
