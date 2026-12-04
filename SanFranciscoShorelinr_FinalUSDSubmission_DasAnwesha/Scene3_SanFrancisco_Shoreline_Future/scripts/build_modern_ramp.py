"""Build a self-contained, Y-up, centimetre-scale concept ramp in OpenUSD."""
from math import sin, cos, pi, sqrt
from pathlib import Path

OUT = Path(__file__).with_name('Waterfront_Modern_Ramp.usda')
N = 48
R = 1500.0
HALF_WIDTH = 100.0
ANGLE = pi / 3
RISE = 90.0
THICKNESS = 18.0

def path(t, offset=0, height=0):
    a = ANGLE * t
    radius = R + offset
    return (radius * sin(a), RISE * t + height, R * (1-cos(a)) - offset*cos(a))

def vadd(a,b): return tuple(x+y for x,y in zip(a,b))
def vsub(a,b): return tuple(x-y for x,y in zip(a,b))
def vmul(a,b): return tuple(x*b for x in a)
def cross(a,b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def unit(a):
    n = sqrt(sum(v*v for v in a))
    return tuple(v/n for v in a)

class Mesh:
    def __init__(self): self.points=[]; self.faces=[]
    def face(self, pts):
        first=len(self.points); self.points.extend(pts); self.faces.append(list(range(first, first+len(pts))))
    def tube(self,a,b,r=2.0,sides=8):
        axis=unit(vsub(b,a)); ref=(0,1,0) if abs(axis[1])<0.9 else (1,0,0)
        u=unit(cross(axis,ref)); v=unit(cross(axis,u))
        ring=lambda c,i: vadd(c, vadd(vmul(u,r*cos(2*pi*i/sides)),vmul(v,r*sin(2*pi*i/sides))))
        for i in range(sides):
            j=(i+1)%sides
            self.face([ring(a,i),ring(a,j),ring(b,j),ring(b,i)])
        self.face([ring(a,i) for i in reversed(range(sides))])
        self.face([ring(b,i) for i in range(sides)])
    def usd(self,name,material):
        fmt=lambda p:'('+', '.join(f'{x:.4f}' for x in p)+')'
        points=', '.join(fmt(p) for p in self.points)
        counts=', '.join(str(len(f)) for f in self.faces)
        inds=', '.join(str(x) for f in self.faces for x in f)
        return f'''    def Mesh "{name}" (
        prepend apiSchemas = ["MaterialBindingAPI"]
    ) {{
        uniform token subdivisionScheme = "none"
        point3f[] points = [{points}]
        int[] faceVertexCounts = [{counts}]
        int[] faceVertexIndices = [{inds}]
        rel material:binding = </ModernRamp/Materials/{material}>
    }}
'''

deck=Mesh(); trim=Mesh(); posts=Mesh(); rails=Mesh(); seams=Mesh()
for i in range(N):
    t0=i/N; t1=(i+1)/N
    l0=path(t0,-HALF_WIDTH); l1=path(t1,-HALF_WIDTH)
    r0=path(t0,HALF_WIDTH); r1=path(t1,HALF_WIDTH)
    # Top winding is ordered for an upward-facing surface.
    deck.face([l0,l1,r1,r0])
    deck.face([path(t0,HALF_WIDTH,-THICKNESS),path(t1,HALF_WIDTH,-THICKNESS),path(t1,-HALF_WIDTH,-THICKNESS),path(t0,-HALF_WIDTH,-THICKNESS)])
    deck.face([l1,l0,path(t0,-HALF_WIDTH,-THICKNESS),path(t1,-HALF_WIDTH,-THICKNESS)])
    deck.face([r0,r1,path(t1,HALF_WIDTH,-THICKNESS),path(t0,HALF_WIDTH,-THICKNESS)])
    for side in (-1,1):
        off=side*(HALF_WIDTH-5)
        for h,rad in [(20,2.2),(75,2.2),(103,3.0)]:
            rails.tube(path(t0,off,h),path(t1,off,h),rad,6)
        trim.tube(path(t0,side*(HALF_WIDTH-2),3),path(t1,side*(HALF_WIDTH-2),3),2.0,6)
    if i%3==0:
        seams.tube(path(t0,-HALF_WIDTH+6,0.35),path(t0,HALF_WIDTH-6,0.35),0.55,4)
for t in [i/16 for i in range(17)]:
    for side in (-1,1):
        off=side*(HALF_WIDTH-5)
        posts.tube(path(t,off,0),path(t,off,105),2.8,8)
        posts.tube(path(t,off,0.2),path(t,off,3),6.0,10)
for t in (0,1):
    deck.face([path(t,-HALF_WIDTH),path(t,HALF_WIDTH),path(t,HALF_WIDTH,-THICKNESS),path(t,-HALF_WIDTH,-THICKNESS)])

def material(name,color,metal,rough):
    return f'''        def Material "{name}" {{
            token outputs:surface.connect = </ModernRamp/Materials/{name}/Preview.outputs:surface>
            def Shader "Preview" {{
                uniform token info:id = "UsdPreviewSurface"
                color3f inputs:diffuseColor = {color}
                float inputs:metallic = {metal}
                float inputs:roughness = {rough}
                token outputs:surface
            }}
        }}
'''

head='''#usda 1.0
(
    defaultPrim = "ModernRamp"
    metersPerUnit = 0.01
    upAxis = "Y"
    documentation = "Curved waterfront access ramp concept. Visual model only; no accessibility or engineering certification."
)

def Xform "ModernRamp" {
    def Scope "Materials" {
'''
out=head+material('DeckStone','(0.65, 0.60, 0.52)',0,0.78)+material('RailMetal','(0.42, 0.43, 0.40)',0.8,0.26)+material('Joint','(0.30, 0.29, 0.27)',0,0.85)+'    }\n'
out+=deck.usd('CurvedDeck','DeckStone')+trim.usd('DeckEdgeTrim','RailMetal')+rails.usd('ContinuousHandrails','RailMetal')+posts.usd('RailPosts','RailMetal')+seams.usd('PavingJoints','Joint')+'}\n'
OUT.write_text(out,encoding='utf-8')
print(f'Created {OUT}; deck length {R*ANGLE/100:.1f} m, width {2*HALF_WIDTH/100:.1f} m, rise {RISE/100:.2f} m.')
