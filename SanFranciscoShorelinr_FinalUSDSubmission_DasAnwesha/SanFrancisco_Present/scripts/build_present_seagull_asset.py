"""Build one lightweight gull asset for instancing in the present shoreline."""
from pathlib import Path
from pxr import Usd,UsdGeom,UsdShade,Sdf,Gf

def build(path):
    path=Path(path)
    if path.exists():raise RuntimeError('The gull asset already exists: '+str(path))
    s=Usd.Stage.CreateNew(str(path));UsdGeom.SetStageUpAxis(s,'Y');UsdGeom.SetStageMetersPerUnit(s,.01);root=UsdGeom.Xform.Define(s,'/Gull');s.SetDefaultPrim(root.GetPrim());UsdGeom.Scope.Define(s,'/Gull/Looks')
    def mat(name,color):
        m=UsdShade.Material.Define(s,'/Gull/Looks/'+name);sh=UsdShade.Shader.Define(s,str(m.GetPath())+'/Surface');sh.CreateIdAttr('UsdPreviewSurface');sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.78);m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m
    body=mat('Feathers',(.69,.72,.70));wings=mat('Upper_Wings',(.52,.58,.59));tips=mat('Wing_Tips',(.12,.17,.18));beak=mat('Beak',(.70,.56,.27))
    def bind(p,m):UsdShade.MaterialBindingAPI.Apply(p).Bind(m)
    def ellipsoid(name,loc,scale,material):
        p=UsdGeom.Sphere.Define(s,'/Gull/'+name);p.CreateRadiusAttr(1.);p.AddTranslateOp().Set(Gf.Vec3d(*loc));p.AddScaleOp().Set(Gf.Vec3f(*scale));bind(p.GetPrim(),material)
    def mesh(path,pts,faces,material):
        p=UsdGeom.Mesh.Define(s,path);p.CreatePointsAttr([Gf.Vec3f(*v) for v in pts]);p.CreateFaceVertexCountsAttr([len(f) for f in faces]);p.CreateFaceVertexIndicesAttr([v for face in faces for v in face]);p.CreateSubdivisionSchemeAttr('none');p.CreateDoubleSidedAttr(True);bind(p.GetPrim(),material)
    ellipsoid('Body',(0,0,0),(28,9,10),body);ellipsoid('Head',(27,4,0),(8,7,7),body)
    mesh('/Gull/Beak',[(33,4,-3),(33,4,3),(44,1,0),(33,-1,0)],[(0,1,2),(0,2,3),(1,3,2)],beak)
    mesh('/Gull/Tail',[(-22,0,-7),(-22,0,7),(-46,-1,14),(-51,-1,0),(-46,-1,-14)],[(0,1,2,3,4)],body)
    for side in (1,-1):
        label='Left' if side==1 else 'Right';wing=UsdGeom.Xform.Define(s,'/Gull/Wing_'+label);wing.AddTranslateOp().Set(Gf.Vec3d(-2,3,side*6))
        mesh(str(wing.GetPath())+'/Feathers',[(13,0,0),(-17,0,0),(-25,-2,side*35),(-20,-4,side*65),(-5,-5,side*80),(3,-3,side*53),(8,-1,side*25)],[(0,1,2,6),(6,2,3,5),(5,3,4)],wings)
        mesh(str(wing.GetPath())+'/Dark_Tip',[(-20,-4,side*65),(-5,-5,side*80),(3,-3,side*53),(-2,-2,side*51)],[(0,1,2,3)],tips)
    root.GetPrim().CreateAttribute('userProperties:description',Sdf.ValueTypeNames.String,custom=True).Set('Lightweight gull with separately animated wings; modelled in centimetres, Y up.')
    s.GetRootLayer().Save();print('Built gull asset:',path)

if __name__=='__main__':
    import sys
    output=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'assets'/'Present_Seagull_2026.usda'
    build(output)
