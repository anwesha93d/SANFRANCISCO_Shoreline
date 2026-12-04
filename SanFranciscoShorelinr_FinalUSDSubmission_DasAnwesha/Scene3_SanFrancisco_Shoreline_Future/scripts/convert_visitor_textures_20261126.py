"""Convert packed WebP textures to renderer-friendly PNG, preserving links."""
import bpy,sys,os,glob
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,Sdf
root=os.path.abspath('people_assets/visitors_converted')
for path in glob.glob(os.path.join(root,'textures','*.webp')):
 img=bpy.data.images.load(path,check_existing=False);_ = img.pixels[0];img.filepath_raw=os.path.splitext(path)[0]+'.png';img.file_format='PNG';img.save();bpy.data.images.remove(img)
for f in ('andre.usdc','mei.usdc'):
 stage=Usd.Stage.Open(os.path.join(root,f));n=0
 for p in stage.Traverse():
  for a in p.GetAttributes():
   if a.GetTypeName()==Sdf.ValueTypeNames.Asset:
    v=a.Get()
    if v and v.path.lower().endswith('.webp'):
     a.Set(Sdf.AssetPath(v.path[:-5]+'.png'));n+=1
 stage.GetRootLayer().Save();print(f,'textures changed',n)
