import bpy,json
bpy.ops.wm.open_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_female.blend')
obj=next(o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render)
uv=obj.data.uv_layers.active.data
ref=json.load(open(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\casual_usd_uv_centroids.json'))
ids=json.load(open(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\casual_jacket_face_indices.json'))
errs=[]
for i in ids:
 p=obj.data.polygons[i];actual=[sum(uv[j].uv[k] for j in p.loop_indices)/len(p.loop_indices) for k in (0,1)]
 errs.append(max(abs(actual[k]-ref[i][k]) for k in (0,1)))
print('UV FACE ALIGNMENT selected',len(ids),'max_error',max(errs),'mean_error',sum(errs)/len(errs),flush=True)
assert max(errs)<1e-5
