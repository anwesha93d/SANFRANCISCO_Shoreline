"""Build the lightweight 7 m sailboat asset for the present waterfront."""
from pathlib import Path
from pxr import Usd,UsdGeom,UsdShade,Sdf,Gf

def build(path):
    path=Path(path)
    if path.exists():raise RuntimeError('The sailboat asset already exists: '+str(path))
    stage=Usd.Stage.CreateNew(str(path));UsdGeom.SetStageUpAxis(stage,'Y');UsdGeom.SetStageMetersPerUnit(stage,.01)
    root=UsdGeom.Xform.Define(stage,'/Sailboat');stage.SetDefaultPrim(root.GetPrim());UsdGeom.Scope.Define(stage,'/Sailboat/Looks')
    def material(name,color,rough=.55,metallic=0.):
        mat=UsdShade.Material.Define(stage,'/Sailboat/Looks/'+name);sh=UsdShade.Shader.Define(stage,str(mat.GetPath())+'/Surface');sh.CreateIdAttr('UsdPreviewSurface');sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(rough);sh.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metallic);mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return mat
    hull=material('Hull_Ivory',(.77,.82,.80),.32); stripe=material('Hull_Navy',(.025,.12,.19),.35);deck=material('Deck',(.57,.40,.25),.72);canvas=material('Canvas',(.86,.87,.80),.9);canvas2=material('Jib',(.73,.79,.77),.9);metal=material('Rigging',(.20,.23,.23),.38,.35);glass=material('Cockpit',(.04,.09,.11),.3)
    def mesh(name,pts,faces,mat):
        p=UsdGeom.Mesh.Define(stage,'/Sailboat/'+name);p.CreatePointsAttr([Gf.Vec3f(*v) for v in pts]);p.CreateFaceVertexCountsAttr([len(f) for f in faces]);p.CreateFaceVertexIndicesAttr([i for face in faces for i in face]);p.CreateSubdivisionSchemeAttr('none');p.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(mat);return p
    # Seven transverse stations give the hull a pointed bow and rounded stern.
    stations=[(-350,35),(-310,79),(-220,104),(-80,112),(80,100),(245,67),(360,0)]
    pts=[]
    for x,w in stations:pts.extend([(x,55,-w),(x,55,w),(x,-18,-w*.82),(x,-18,w*.82),(x,-58,0)])
    faces=[]
    for i in range(len(stations)-1):
        a=i*5;b=(i+1)*5
        faces.extend([(a,b,b+2,a+2),(a+1,a+3,b+3,b+1),(a+2,b+2,b+4,a+4),(a+3,a+4,b+4,b+3)])
    faces.extend([(0,2,4,3,1),(30,31,33,34,32)])
    mesh('Hull',pts,faces,hull)
    linepts=[];linefaces=[]
    for x,w in stations:linepts.extend([(x,42,-w*.97),(x,42,w*.97),(x,30,-w*.94),(x,30,w*.94)])
    for i in range(len(stations)-1):
        a=i*4;b=(i+1)*4;linefaces.extend([(a,b,b+2,a+2),(a+1,a+3,b+3,b+1)])
    mesh('Navy_Waterline_Stripe',linepts,linefaces,stripe)
    deckpts=[]
    for x,w in stations:deckpts.extend([(x,56,-w*.93),(x,56,w*.93)])
    mesh('Deck',deckpts,[(i*2,(i+1)*2,(i+1)*2+1,i*2+1) for i in range(len(stations)-1)],deck)
    mesh('Cockpit',[(-230,58,-50),(-80,58,-50),(-80,58,50),(-230,58,50)],[(0,1,2,3)],glass)
    mast=UsdGeom.Cylinder.Define(stage,'/Sailboat/Mast');mast.CreateRadiusAttr(4.2);mast.CreateHeightAttr(545);mast.CreateAxisAttr('Y');mast.AddTranslateOp().Set(Gf.Vec3d(-25,329,0));UsdShade.MaterialBindingAPI.Apply(mast.GetPrim()).Bind(metal)
    # Slightly curved two-sided sail panels, with a lower spar.
    mesh('Mainsail',[(-29,90,0),(-29,594,0),(-150,333,13),(-310,90,0)],[(0,1,2),(0,2,3)],canvas)
    mesh('Jib',[(-20,100,-3),(-20,575,-3),(280,75,-3),(115,300,-16)],[(0,1,3),(0,3,2)],canvas2)
    boom=UsdGeom.Cylinder.Define(stage,'/Sailboat/Boom');boom.CreateRadiusAttr(3);boom.CreateHeightAttr(285);boom.CreateAxisAttr('X');boom.AddTranslateOp().Set(Gf.Vec3d(-170,85,0));UsdShade.MaterialBindingAPI.Apply(boom.GetPrim()).Bind(metal)
    rig=UsdGeom.BasisCurves.Define(stage,'/Sailboat/Shrouds');rig.CreateTypeAttr('linear');rig.CreateCurveVertexCountsAttr([2,2,2]);rig.CreatePointsAttr([Gf.Vec3f(-25,590,0),Gf.Vec3f(-170,58,-85),Gf.Vec3f(-25,590,0),Gf.Vec3f(-170,58,85),Gf.Vec3f(-25,590,0),Gf.Vec3f(330,58,0)]);rig.CreateWidthsAttr([1.6]);rig.SetWidthsInterpolation('constant');UsdShade.MaterialBindingAPI.Apply(rig.GetPrim()).Bind(metal)
    root.GetPrim().CreateAttribute('userProperties:description',Sdf.ValueTypeNames.String,custom=True).Set('Lightweight, locally authored 7 m sailboat for the 2026 waterfront. Centimetre units; Y up.')
    stage.GetRootLayer().Save();print('Built sailboat asset:',path)

if __name__=='__main__':
    import sys
    output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'/'Present_Sailboat_2026.usda'
    build(output)
