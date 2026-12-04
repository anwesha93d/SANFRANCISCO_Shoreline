"""Generate a soft, seamless-edged translucent fog texture as a PNG.

Run with Blender's bundled Python (NumPy required). No external assets.
"""
from pathlib import Path
import struct,zlib
import numpy as np

FOLDER=Path(__file__).resolve().parent
OUT=FOLDER/'shoreline_fog_20261124.png'
W,H=1024,256
rng=np.random.default_rng(20261124)

def layer(ny,nx):
    data=rng.random((ny,nx))
    yy=np.linspace(0,ny-1,H);xx=np.linspace(0,nx-1,W)
    rows=np.array([np.interp(xx,np.arange(nx),row) for row in data])
    return np.array([np.interp(yy,np.arange(ny),rows[:,i]) for i in range(W)]).T

cloud=.56*layer(5,18)+.28*layer(10,38)+.12*layer(20,76)+.04*layer(35,140)
x=np.linspace(-1,1,W);y=np.linspace(0,1,H)
edge=np.clip((1-np.abs(x))/.12,0,1)**1.4
vertical=np.sin(np.pi*y)**1.4
body=np.clip((cloud-.23)*1.35,0,1)
alpha=np.clip(body*vertical[:,None]*edge[None,:]*.45,0,1)
rgba=np.empty((H,W,4),dtype=np.uint8)
rgba[:,:,:3]=(210,221,228)
rgba[:,:,3]=(alpha*255).astype(np.uint8)
def chunk(kind,data):return struct.pack('!I',len(data))+kind+data+struct.pack('!I',zlib.crc32(kind+data)&0xffffffff)
raw=b''.join(b'\x00'+rgba[y].tobytes() for y in range(H))
OUT.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',W,H,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b''))
print('Generated',OUT,'max alpha',round(float(alpha.max()),3))
