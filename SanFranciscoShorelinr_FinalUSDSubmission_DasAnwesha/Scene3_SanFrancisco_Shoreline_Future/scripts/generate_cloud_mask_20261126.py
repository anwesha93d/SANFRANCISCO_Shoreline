"""Create an irregular, softly feathered cloud-mask texture (RGBA PNG)."""
import math,random,struct,zlib
from pathlib import Path
random.seed(20261126)
W,H=512,256
def noise_grid(nx,ny):return [[random.random() for _ in range(nx+1)] for _ in range(ny+1)]
g1=noise_grid(16,8);g2=noise_grid(37,19)
def noise(g,nx,ny,x,y):
 x=x*nx;y=y*ny;i=min(nx-1,int(x));j=min(ny-1,int(y));a=x-i;b=y-j;a=a*a*(3-2*a);b=b*b*(3-2*b)
 return (g[j][i]*(1-a)+g[j][i+1]*a)*(1-b)+(g[j+1][i]*(1-a)+g[j+1][i+1]*a)*b
rows=[]
for j in range(H):
 row=bytearray([0]);v=j/(H-1);yy=2*v-1
 for i in range(W):
  u=i/(W-1);xx=2*u-1
  wobble=.12*(noise(g1,16,8,u,v)-.5)+.04*(noise(g2,37,19,u,v)-.5)
  radial=math.sqrt(xx*xx+yy*yy);envelope=max(0.,min(1.,(1.-radial+wobble)*3.8))
  density=max(0.,min(1.,(.25+1.2*(noise(g1,16,8,u,v)-.34)+.27*(noise(g2,37,19,u,v)-.5))))
  alpha=round(255*.32*envelope**1.6*density)
  row.extend((211,220,226,alpha))
 rows.append(bytes(row))
def chunk(k,d):return struct.pack('!I',len(d))+k+d+struct.pack('!I',zlib.crc32(k+d)&0xffffffff)
path=Path(__file__).resolve().parent/'shore_cloud_mask_20261126.png'
path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',W,H,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows),9))+chunk(b'IEND',b''))
print('Wrote irregular alpha cloud mask:',path)
