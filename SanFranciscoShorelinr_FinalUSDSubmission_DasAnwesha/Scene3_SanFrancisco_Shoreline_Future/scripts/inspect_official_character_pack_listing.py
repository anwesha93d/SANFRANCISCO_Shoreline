import urllib.request, struct
url='https://d4i3qtqj3r0z5.cloudfront.net/Characters_NVD%4010012.zip'
length=int(urllib.request.urlopen(urllib.request.Request(url,method='HEAD')).headers['Content-Length'])
def read(a,b):
    req=urllib.request.Request(url,headers={'Range':f'bytes={a}-{b}'})
    with urllib.request.urlopen(req,timeout=30) as r:return r.read()
tail=read(length-65536,length-1);i=tail.rfind(b'PK\x05\x06')
_,_,_,_,_,size,offset,_=struct.unpack_from('<4s4H2IH',tail,i)
d=read(offset,offset+size-1);i=0;names={}
while i<len(d):
    f=struct.unpack_from('<4s6H3I5H2I',d,i);n,x,c=f[10:13];name=d[i+46:i+46+n].decode('utf8')
    parts=name.split('/')
    if len(parts)>4 and parts[:3]==['Assets','Characters','Reallusion']:
        key='/'.join(parts[:5] if parts[3]=='ActorCore' else parts[:4]); names[key]=names.get(key,0)+f[8]
    i+=46+n+x+c
for k,v in names.items(): print(k,v)
