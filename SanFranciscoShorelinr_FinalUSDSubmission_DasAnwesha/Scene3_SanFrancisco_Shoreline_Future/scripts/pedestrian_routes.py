"""Position pedestrians on the fixed promenade, sloping ramp and moving deck.

``routes(stage)`` is read-only. Points are in world centimeters at 60 fps;
Y is the pavement surface and heading is a Y-up yaw, where +Z is 0 degrees.
These are illustrative paths, not navigation or a physics simulation.
"""
import math
from pxr import Usd, UsdGeom

REF='/World/Waterfront_Reference_Models/'
DECK=REF+'MOVING_overlook_deck'
PAVING=REF+'Overlook_stone_paving'
RAMP=REF+'SEPARATE_connection_deck'
PROM=REF+'FIXED_curved_promenade'
WATER='/World/Water'

def _bounds(prim,t):
    box=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(prim).ComputeAlignedRange()
    if box.IsEmpty(): raise RuntimeError('Cannot measure walkable surface '+str(prim.GetPath()))
    return box

def _path(keys,t):
    for (ta,xa,za),(tb,xb,zb) in zip(keys,keys[1:]):
        if t<=tb:
            a=max(0.,min(1.,(t-ta)/(tb-ta)))
            return xa+(xb-xa)*a,za+(zb-za)*a
    return keys[-1][1:]

def _headings(positions):
    # Face the movement direction. During a pause turn gradually toward the
    # direction of the next leg, rather than instantly snapping around.
    result=[]
    for i in range(len(positions)):
        if i+1<len(positions):
            dx=positions[i+1][0]-positions[i][0]; dz=positions[i+1][2]-positions[i][2]
        else: dx=dz=0.
        result.append(math.degrees(math.atan2(dx,dz)) if dx*dx+dz*dz>1e-8 else None)
    moving=[i for i,v in enumerate(result) if v is not None]
    if not moving: return [0.]*len(result)
    for i in range(moving[0]): result[i]=result[moving[0]]
    last=moving[-1]
    for i in range(last+1,len(result)): result[i]=result[last]
    for a,b in zip(moving,moving[1:]):
        if b==a+1: continue
        start=result[a]; delta=(result[b]-start+180.)%360.-180.
        for i in range(a+1,b):
            u=(i-a)/(b-a); u=u*u*(3-2*u)
            result[i]=start+delta*u
    # Unwrap angles to keep 359 -> 0 from producing a full rotation.
    for i in range(1,len(result)):
        result[i]=result[i-1]+(result[i]-result[i-1]+180.)%360.-180.
    return result

def routes(stage):
    if not stage or stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=1240 or stage.GetTimeCodesPerSecond()!=60:
        raise RuntimeError('Expected the 0–1240 waterfront scene at 60 fps.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected the Y-up centimeter stage.')
    prims=[stage.GetPrimAtPath(p) for p in (DECK,PAVING,RAMP,PROM,WATER)]
    if not all(prims): raise RuntimeError('Required waterfront walking surfaces are missing.')
    deck,paving,ramp,promenade,water=prims
    pbox=_bounds(promenade,0); dbox=_bounds(paving,0); rbox=_bounds(ramp,0)
    ymin=float(pbox.GetMax()[1]); deck0=float(dbox.GetMax()[1]); ramp0=float(rbox.GetMax()[1])
    shore_z=float(rbox.GetMin()[2]); deck_z=float(rbox.GetMax()[2]); span=deck_z-shore_z
    if abs(ymin-152.113)>1 or abs(deck0-158.113)>1 or abs(ramp0-160.113)>1 or abs(span-280)>1:
        raise RuntimeError('Walking surfaces differ from the measured scene.')
    rise_attr=water.GetAttribute('xformOp:translate'); deck_attr=deck.GetAttribute('xformOp:translate')
    if not rise_attr or not deck_attr: raise RuntimeError('Water or deck rise is unavailable.')
    keys=[0.,160.,320.,480.,640.,800.,960.,1120.,1240.]
    if rise_attr.GetTimeSamples()!=keys or deck_attr.GetTimeSamples()!=keys:
        raise RuntimeError('Unexpected water or deck animation timing.')
    baseline=float(rise_attr.Get(0)[1]); deck_y0=float(_bounds(deck,0).GetMax()[1])
    for t in keys:
        rise=float(rise_attr.Get(t)[1])-baseline
        actual=float(_bounds(deck,t).GetMax()[1])-deck_y0
        if abs(rise-actual)>.01: raise RuntimeError('Water and deck do not rise together.')
    schedules=[
        ('promenade_to_waterfront',[(0,135,1400),(90,135,1510),(250,120,1810),(450,145,2230),(600,145,2230),(780,120,1810),(950,135,1510),(1010,135,1400),(1240,135,1400)]),
        ('promenade_crossing',[(0,-600,1350),(480,600,1350),(600,600,1350),(1080,-600,1350),(1240,-600,1350)]),
        ('waterfront_stroll',[(0,-190,2300),(200,-190,2600),(330,-190,2600),(530,-190,2300),(660,-190,2300),(860,-190,2600),(990,-190,2600),(1190,-190,2300),(1240,-190,2300)]),
    ]
    output=[]
    for name,keys2 in schedules:
        positions=[]
        for t in range(1241):
            x,z=_path(keys2,t); rise=float(rise_attr.Get(Usd.TimeCode(t))[1])-baseline
            if z<shore_z:
                # Allow a small step-up at the entrance to the ramp.
                blend=max(0.,min(1.,(z-(shore_z-25.))/25.))
                y=ymin+(ramp0-ymin)*blend
            elif z<=deck_z:
                fraction=max(0.,min(1.,(z-shore_z)/span))
                y=ramp0+rise*fraction
                # Blend the final 10 cm into the deck paving (a 2 cm lip).
                q=max(0.,min(1.,(z-(deck_z-10.))/10.))
                y=y*(1-q)+(deck0+rise)*q
            else: y=deck0+rise
            positions.append((float(x),float(y),float(z)))
        headings=_headings(positions)
        walking=[(abs(positions[min(t+1,1240)][0]-p[0])+abs(positions[min(t+1,1240)][2]-p[2]))>1e-5 for t,p in enumerate(positions)]
        output.append({'name':name,'positions':positions,'headings_degrees':headings,'walking':walking})
    for t in range(1241):
        for i in range(len(output)):
            for j in range(i):
                a=output[i]['positions'][t]; b=output[j]['positions'][t]
                if math.hypot(a[0]-b[0],a[2]-b[2])<80:
                    raise RuntimeError('Walking routes approach too closely at frame '+str(t))
    return output
