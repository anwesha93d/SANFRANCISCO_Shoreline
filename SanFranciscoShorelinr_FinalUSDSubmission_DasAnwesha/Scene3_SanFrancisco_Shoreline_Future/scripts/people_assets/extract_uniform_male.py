"""Extract the small Uniform_M_0001 character and license from NVIDIA's pack."""
import pathlib, struct, urllib.request, zlib
url='https://d4i3qtqj3r0z5.cloudfront.net/Characters_NVD%4010012.zip'
root=pathlib.Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters').resolve()
length=int(urllib.request.urlopen(urllib.request.Request(url,method='HEAD')).headers['Content-Length'])
def fetch(a,b):
    req=urllib.request.Request(url,headers={'Range':f'bytes={a}-{b}'})
    with urllib.request.urlopen(req,timeout=90) as r:
        if r.status != 206: raise ValueError('Range request unavailable')
        return r.read()
tail=fetch(length-65536,length-1)
end=tail.rfind(b'PK\x05\x06')
if end<0: raise ValueError('missing zip directory')
_,_,_,_,_,size,offset,_=struct.unpack_from('<4s4H2IH',tail,end)
directory=fetch(offset,offset+size-1)
selected=[];i=0
prefix='Assets/Characters/Reallusion/ActorCore/Uniform_M_0001/'
while i<len(directory):
    f=struct.unpack_from('<4s6H3I5H2I',directory,i)
    if f[0] != b'PK\x01\x02': raise ValueError('bad zip directory')
    n,x,c=f[10:13];name=directory[i+46:i+46+n].decode('utf8')
    if (name.startswith(prefix) or name=='PACKAGE-LICENSES/Characters_NVD-license.txt') and not name.endswith('/'):
        selected.append((name,f[4],f[7],f[8],f[9],f[-1]))
    i += 46+n+x+c
if not selected: raise ValueError('asset absent')
first=min(e[5] for e in selected if e[0].startswith(prefix));last=max(e[5]+e[3]+1024 for e in selected if e[0].startswith(prefix))
block=fetch(first,last)
for name,method,crc,compressed,raw,off in selected:
    data = block[off-first:] if name.startswith(prefix) else fetch(off,off+compressed+1024)
    if data[:4] != b'PK\x03\x04': raise ValueError('bad local header: '+name)
    header=struct.unpack_from('<4s5H3I2H',data,0); start=30+header[-2]+header[-1]
    packed=data[start:start+compressed]
    unpacked=zlib.decompress(packed,-15) if method==8 else packed if method==0 else None
    if unpacked is None or len(unpacked)!=raw or zlib.crc32(unpacked)!=crc: raise ValueError('corrupt: '+name)
    target=(root / name).resolve()
    if not target.is_relative_to(root): raise ValueError('unsafe path')
    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(unpacked)
print('Extracted',len(selected),'files; compressed bytes',sum(x[3] for x in selected))
print('Character:',root / prefix / 'uniform-m-0001.usd')
print('Motion:',root / prefix / 'Motion/mobile_stand_m.usd')

