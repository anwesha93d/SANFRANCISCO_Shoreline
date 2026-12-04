import urllib.request, struct
url='https://d4i3qtqj3r0z5.cloudfront.net/Characters_NVD%4010012.zip'
length=int(urllib.request.urlopen(urllib.request.Request(url,method='HEAD'),timeout=30).headers['Content-Length'])
def fetch(a,b):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'Range':f'bytes={a}-{b}'}),timeout=30) as r:
        if r.status != 206: raise RuntimeError('Range request unsupported')
        return r.read()
tail=fetch(length-65536,length-1); p=tail.rfind(b'PK\x05\x06')
if p<0: raise RuntimeError('ZIP directory missing')
_,_,_,_,_,size,offset,_=struct.unpack_from('<4s4H2IH',tail,p)
data=fetch(offset,offset+size-1); i=0
while i<len(data):
    f=struct.unpack_from('<4s6H3I5H2I',data,i)
    if f[0]!=b'PK\x01\x02': raise RuntimeError('Invalid directory')
    n,x,c=f[10:13]; name=data[i+46:i+46+n].decode('utf8','replace')
    if 'walk' in name.lower() or 'locomot' in name.lower(): print(name, f[8], f[9])
    i+=46+n+x+c
