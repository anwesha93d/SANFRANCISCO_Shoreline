"""Continuously moving illustrative paths for five waterfront pedestrians.

All path geometry is read-only; Y samples follow the existing moving ramp/deck.
This is authored motion, not a live navigation or collision simulation.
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
    if box.IsEmpty(): raise RuntimeError('Cannot measure '+str(prim.GetPath()))
    return box

def _stadium(u, lo, hi, center, radius, axis):
    """Constant-speed oval with semicircular moving turns."""
    length=hi-lo
    d=(u%1.0)*(2*length+2*math.pi*radius)
    if d<length:
        a,b=center-radius,lo+d
    elif d<length+math.pi*radius:
        angle=math.pi-(d-length)/radius
        a,b=center+radius*math.cos(angle),hi+radius*math.sin(angle)
    elif d<2*length+math.pi*radius:
        a,b=center+radius,hi-(d-length-math.pi*radius)
    else:
        angle=-(d-2*length-math.pi*radius)/radius
        a,b=center+radius*math.cos(angle),lo+radius*math.sin(angle)
    return (a,b) if axis=='z' else (b,a)

def routes(stage):
    if not stage or stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=1240 or stage.GetTimeCodesPerSecond()!=60:
        raise RuntimeError('Expected the 0–1240 waterfront timeline at 60 fps.')
    if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected a Y-up centimeter stage.')
    prims=[stage.GetPrimAtPath(p) for p in (DECK,PAVING,RAMP,PROM,WATER)]
    if not all(prims): raise RuntimeError('Waterfront walking surfaces are missing.')
    deck,paving,ramp,prom,water=prims
    ymin=float(_bounds(prom,0).GetMax()[1]); deck0=float(_bounds(paving,0).GetMax()[1])
    rb=_bounds(ramp,0); ramp0=float(rb.GetMax()[1]); z0=float(rb.GetMin()[2]); z1=float(rb.GetMax()[2])
    if abs(ymin-152.113)>1 or abs(deck0-158.113)>1 or abs(ramp0-160.113)>1 or abs(z1-z0-280)>1:
        raise RuntimeError('Walking surfaces differ from the measured scene.')
    rise=water.GetAttribute('xformOp:translate'); move=deck.GetAttribute('xformOp:translate')
    keys=[0.,160.,320.,480.,640.,800.,960.,1120.,1240.]
    if not rise or not move or rise.GetTimeSamples()!=keys or move.GetTimeSamples()!=keys:
        raise RuntimeError('Unexpected water or deck animation.')
    base=float(rise.Get(0)[1]); deckbase=float(_bounds(deck,0).GetMax()[1])
    for t in keys:
        if abs(float(_bounds(deck,t).GetMax()[1])-deckbase-(float(rise.Get(t)[1])-base))>.01:
            raise RuntimeError('Deck and water movement are not synchronized.')
    # Two people share the promenade oval, spaced half a circuit apart;
    # two use a separate deck oval. A fifth uses the ramp between levels.
    specs=[
        ('ramp_walk',1420.,1900.,105.,25.,'z',1.,0.),
        ('promenade_a',-500.,500.,1300.,55.,'x',1.,.0),
        ('deck_a',2320.,2580.,-190.,50.,'z',2.,0.),
        ('promenade_b',-500.,500.,1300.,55.,'x',1.,.5),
        ('deck_b',2320.,2580.,-190.,50.,'z',2.,.5),
    ]
    result=[]
    for name,lo,hi,c,r,axis,cycles,offset in specs:
        positions=[];headings=[]
        for t in range(1241):
            phase=offset+cycles*t/1240.
            x,z=_stadium(phase,lo,hi,c,r,axis)
            ahead=_stadium(phase+0.00001,lo,hi,c,r,axis)
            h=math.degrees(math.atan2(ahead[0]-x,ahead[1]-z))
            if headings: h=headings[-1]+(h-headings[-1]+180.)%360.-180.
            height=float(rise.Get(Usd.TimeCode(t))[1])-base
            if z<z0:
                blend=max(0.,min(1.,(z-(z0-25.))/25.))
                y=ymin+(ramp0-ymin)*blend
            elif z<=z1:
                fraction=(z-z0)/(z1-z0)
                y=ramp0+height*fraction
                q=max(0.,min(1.,(z-(z1-10.))/10.))
                y=y*(1-q)+(deck0+height)*q
            else: y=deck0+height
            positions.append((float(x),float(y),float(z)));headings.append(h)
        result.append({'name':name,'positions':positions,'headings_degrees':headings,'walking':[True]*1241})
    for t in range(1241):
        for i,a in enumerate(result):
            for b in result[:i]:
                p=a['positions'][t];q=b['positions'][t]
                if math.hypot(p[0]-q[0],p[2]-q[2])<80:
                    raise RuntimeError('Pedestrian routes approach too closely at frame '+str(t))
        if t<1240:
            for a in result:
                p=a['positions'][t];q=a['positions'][t+1]
                if math.hypot(p[0]-q[0],p[2]-q[2])<.01:
                    raise RuntimeError('Pedestrian unexpectedly stops at frame '+str(t))
    return result
