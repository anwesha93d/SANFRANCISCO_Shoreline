import os,sys,urllib.request,urllib.parse,xml.etree.ElementTree as ET,concurrent.futures
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import UsdUtils,Sdf
key='d63572fc-0690-11ef-ad97-b04f13dd02fd'
f=os.path.join('people_assets','isaac','DH_Characters',key,key+'.usd')
_,assets,unresolved=UsdUtils.ComputeAllDependencies(Sdf.AssetPath(f))
files=[str(x).replace('\\','/').split('/DH_Characters/',1)[-1] for x in unresolved if '/DH_Characters/' in str(x).replace('\\','/')]
base='https://omniverse-content-production.s3-us-west-2.amazonaws.com/'
prefix='Assets/Isaac/5.1/Isaac/People/DH_Characters/'
ns={'s':'http://s3.amazonaws.com/doc/2006-03-01/'}
def check(path):
 try:
  if '<UDIM>' not in path:
   req=urllib.request.Request(base+prefix+path,method='HEAD')
   with urllib.request.urlopen(req,timeout=35) as r:return (path,int(r.headers['Content-Length']),1)
  pre=prefix+path.split('<UDIM>')[0]
  url=base+'?'+urllib.parse.urlencode({'list-type':'2','prefix':pre})
  root=ET.fromstring(urllib.request.urlopen(url,timeout=35).read())
  entries=root.findall('s:Contents',ns)
  size=sum(int(e.find('s:Size',ns).text) for e in entries)
  return(path,size,len(entries))
 except Exception as e:return(path,0,str(e))
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as p: out=list(p.map(check,files))
for x in out:print(x[0],round(x[1]/1048576,2),'MiB',x[2])
print('Total',round(sum(x[1] for x in out)/1048576,2),'MiB')
