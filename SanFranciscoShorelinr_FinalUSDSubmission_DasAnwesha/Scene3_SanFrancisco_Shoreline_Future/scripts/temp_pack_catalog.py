import urllib.request,struct,collections
u='https://d4i3qtqj3r0z5.cloudfront.net/Characters_NVD%4010012.zip'
n=int(urllib.request.urlopen(urllib.request.Request(u,method='HEAD')).headers['Content-Length'])
def f(a,b): return urllib.request.urlopen(urllib.request.Request(u,headers={'Range':f'bytes={a}-{b}'}),timeout=30).read()
t=f(n-65536,n-1);p=t.rfind(b'PK\x05\x06');s,o=struct.unpack_from('<4s4H2IH',t,p)[5:7];d=f(o,o+s-1);counts=collections.Counter(); i=0
while i<len(d):
 h=struct.unpack_from('<4s6H3I5H2I',d,i); ln,ex,cm=h[10:13];name=d[i+46:i+46+ln].decode('utf8');q=name.split('/')
 if len(q)>4 and q[:3]==['Assets','Characters','Reallusion']:
  k='/'.join(q[:5] if q[3]=='ActorCore' else q[:4]);counts[k]+=h[8]
 i+=46+ln+ex+cm
for k,v in counts.items():print(k,v)
