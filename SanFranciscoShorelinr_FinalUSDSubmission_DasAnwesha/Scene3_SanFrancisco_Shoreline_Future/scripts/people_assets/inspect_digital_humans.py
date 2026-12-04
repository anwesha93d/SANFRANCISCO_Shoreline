import concurrent.futures, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
base='https://omniverse-content-production.s3-us-west-2.amazonaws.com/'
prefix='Assets/Isaac/5.1/Isaac/People/DH_Characters/'
url=base+'?'+urllib.parse.urlencode({'list-type':'2','prefix':prefix,'delimiter':'/'})
root=ET.fromstring(urllib.request.urlopen(url,timeout=45).read())
ns={'s':'http://s3.amazonaws.com/doc/2006-03-01/'}
ids=[x.text.split('/')[-2] for x in root.findall('s:CommonPrefixes/s:Prefix',ns) if x.text.split('/')[-2]!='Common']
out=Path('people_assets/digital_human_thumbnails');out.mkdir(exist_ok=True)
def get(id):
 url=base+prefix+id+'/.thumbs/256x256/'+id+'.usd.png'
 try:
  (out/(id+'.png')).write_bytes(urllib.request.urlopen(url,timeout=30).read());return (id,'OK')
 except Exception as e:return (id,str(e))
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as p:
 for id,result in p.map(get,ids):print(id,result)
