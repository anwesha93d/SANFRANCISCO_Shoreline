"""Retrieve one licensed NVIDIA character subset without the full asset pack."""
import pathlib, struct, urllib.request, zlib
url = 'https://d4i3qtqj3r0z5.cloudfront.net/Characters_NVD%4010012.zip'
root = pathlib.Path(__file__).resolve().parent / 'nvidia_characters'
root = root.resolve()
length = int(urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=30).headers['Content-Length'])
def fetch(a,b):
    req = urllib.request.Request(url, headers={'Range':f'bytes={a}-{b}'})
    with urllib.request.urlopen(req, timeout=90) as r:
        if r.status != 206: raise ValueError('Range request unavailable')
        return r.read()
tail = fetch(length-65536, length-1)
end = tail.rfind(b'PK\x05\x06')
if end < 0: raise ValueError('missing zip directory')
_, _, _, _, _, size, offset, _ = struct.unpack_from('<4s4H2IH', tail, end)
directory = fetch(offset, offset+size-1)
prefix = 'Assets/Characters/Reallusion/ActorCore/Business_F_0002/'
selected=[]; i=0
while i < len(directory):
    f=struct.unpack_from('<4s6H3I5H2I', directory, i)
    if f[0] != b'PK\x01\x02': raise ValueError('bad zip directory')
    n,x,c=f[10:13]; name=directory[i+46:i+46+n].decode('utf8')
    if name.startswith(prefix) and not name.endswith('/'):
        selected.append((name,f[4],f[7],f[8],f[9],f[-1]))
    i += 46+n+x+c
if not selected: raise ValueError('asset absent')
first=min(e[5] for e in selected); last=max(e[5]+e[3]+1024 for e in selected)
block=fetch(first,last)
for name,method,crc,compressed,raw,off in selected:
    data=block[off-first:]
    if data[:4] != b'PK\x03\x04': raise ValueError('bad local header: '+name)
    header=struct.unpack_from('<4s5H3I2H',data,0); start=30+header[-2]+header[-1]
    packed=data[start:start+compressed]
    unpacked=zlib.decompress(packed,-15) if method==8 else packed if method==0 else None
    if unpacked is None or len(unpacked)!=raw or zlib.crc32(unpacked)!=crc: raise ValueError('corrupt: '+name)
    target=(root / name).resolve()
    if not target.is_relative_to(root): raise ValueError('unsafe path')
    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(unpacked)
print('EXTRACTED',len(selected),'files; compressed bytes',sum(x[3] for x in selected))
print('Character:', root / prefix / 'business-f-0002.usd')
