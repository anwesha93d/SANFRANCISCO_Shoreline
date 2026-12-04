from pxr import Usd,UsdGeom,UsdSkel
paths={
 'male':r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\research_scientist_assets\male\Motion\mobile_stand_m.usd',
 'female':r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\research_scientist_assets\female\Motion\corridor_idle-b_f.usd',
 'traffic':r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Uniform_F_0001\Motion\trafficguard_m.usd',
 'carry':r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Uniform_M_0001\Motion\carry-onehanded.usd'}
allj={}
for name,p in paths.items():
 s=Usd.Stage.Open(p);a=[UsdSkel.Animation(x) for x in s.Traverse() if x.IsA(UsdSkel.Animation)][0];js=a.GetJointsAttr().Get();times=a.GetRotationsAttr().GetTimeSamples();allj[name]=js
 print('CLIP',name,'joints',len(js),'time',len(times),times[0],times[-1],flush=True)
 if name=='female':print('NAMES',*[str(j).split('/')[-1] for j in js],flush=True)
for name in ('male','traffic','carry'):print('JOINTMATCH',name,allj[name]==allj['female'],flush=True)
