"""List the rigged characters in the NVIDIA asset pack without downloading it."""
import struct
import urllib.request

url = 'https://d4i3qtqj3r0z5.cloudfront.net/Characters_NVD%4010012.zip'
size = int(urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=30).headers['Content-Length'])
def fetch(start, end):
    req = urllib.request.Request(url, headers={'Range': f'bytes={start}-{end}'})
    with urllib.request.urlopen(req, timeout=30) as response:
        if response.status != 206:
            raise RuntimeError('Server did not honor the range request')
        return response.read()
tail = fetch(size-65536, size-1)
pos = tail.rfind(b'PK\x05\x06')
if pos < 0: raise RuntimeError('Archive directory not found')
_, _, _, _, _, length, offset, _ = struct.unpack_from('<4s4H2IH', tail, pos)
data = fetch(offset, offset+length-1)
i = 0
groups = {}
totals = {}
while i < len(data):
    entry = struct.unpack_from('<4s6H3I5H2I', data, i)
    if entry[0] != b'PK\x01\x02': raise RuntimeError('Bad archive entry')
    n, extra, comment = entry[10:13]
    name = data[i+46:i+46+n].decode('utf-8', 'replace')
    prefix = 'Assets/Characters/Reallusion/'
    if name.startswith(prefix):
        suffix = name[len(prefix):].split('/')
        if len(suffix) >= 2:
            key = '/'.join(suffix[:2])
            groups.setdefault(key, []).append(name)
            totals[key] = totals.get(key, 0) + entry[8]
    i += 46+n+extra+comment
for key, names in sorted(groups.items()):
    print(key, len(names), round(totals[key]/1024/1024, 2), 'MiB compressed')
