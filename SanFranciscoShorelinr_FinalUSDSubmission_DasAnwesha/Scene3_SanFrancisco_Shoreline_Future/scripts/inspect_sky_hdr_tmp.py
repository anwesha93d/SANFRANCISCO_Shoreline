import bpy, array
paths=[r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\textures\kloppenheim_03_puresky_1k.hdr',r'C:\Users\anwes\OneDrive\Desktop\NVIDIA_Class1\kit-app-template\_build\windows-x86_64\release\extscache\omni.kit.stage_templates-2.0.3+00c488ae\data\CarLight_512x256.hdr']
for p in paths:
 i=bpy.data.images.load(p,check_existing=False)
 a=array.array('f',[0.0])*(i.size[0]*i.size[1]*4); i.pixels.foreach_get(a)
 vals=sorted((0.2126*a[k]+0.7152*a[k+1]+0.0722*a[k+2] for k in range(0,len(a),4)))
 print('SKY_STAT',p,tuple(i.size),tuple(vals[int((len(vals)-1)*q)] for q in (0,.1,.5,.9,.99,.999,1)))
