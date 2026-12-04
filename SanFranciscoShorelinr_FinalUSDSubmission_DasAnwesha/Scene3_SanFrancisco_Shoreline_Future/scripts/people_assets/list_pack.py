import urllib.request, struct
url = 'https://d4i3qtqj3r0z5.cloudfront.net/Characters_NVD%4010012.zip'
length = int(urllib.request.urlopen(urllib.request.Request(url, method='HEAD')).headers['Content-Length'])
def fetch(start,end):
    req=urllib.request.Request(url,headers={'Range':f'bytes={start}-{end}'})
    with urllib.request.urlopen(req,timeout=30) as r:
        return r.read()
tail=fetch(length-65536,length-1)
pos=tail.rfind(b'PK\x05\x06')
if pos<0: raise ValueError('zip end missing')
_, disk, first, count1, count, size, offset, c = struct.unpack_from('<4s4H2IH',tail,pos)
print('LENGTH',length,'ENTRIES',count,'DIRECTORY',size,offset)
directory=fetch(offset,offset+size-1)
i=0
totals={}
while i<len(directory):
    if directory[i:i+4] != b'PK\x01\x02': raise ValueError('bad directory '+str(i))
    f=struct.unpack_from('<4s6H3I5H2I',directory,i)
    n,x,c=f[10],f[11],f[12]
    name=directory[i+46:i+46+n].decode('utf-8','replace')
    for p in ('Assets/Characters/Reallusion/ActorCore/Business_F_0002/', 'Assets/Characters/Reallusion/ActorCore/Party_M_0001/', 'Assets/Characters/Reallusion/Worker/'):
        if name.startswith(p):
            totals[p] = totals.get(p, 0) + f[8]
            if name.lower().endswith('.usd') and ('motion/' in name.lower() or name.count('/') < 6): print(name, 'compressed',f[8],'uncompressed',f[9], 'offset',f[-1])
    i+=46+n+x+c
print('SUBSET BYTES:',totals)
