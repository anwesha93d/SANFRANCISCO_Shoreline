"""Create a lightly color-graded HDR from the existing sunless sunset.

Run with Python, numpy, and OpenImageIO. Keeps the original HDR untouched.
"""
from pathlib import Path
import numpy as np
import OpenImageIO as oiio

ROOT=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past')
SOURCE=ROOT/'assets'/'past_sunset_sunless.hdr'
OUT=ROOT/'assets'/'past_sunset_layered_sunless.hdr'

reader=oiio.ImageInput.open(str(SOURCE))
if not reader: raise RuntimeError('Cannot read the existing sunless sky HDR.')
spec=reader.spec(); image=reader.read_image().astype(np.float32);reader.close()
if image.ndim!=3 or image.shape[2]!=3 or not np.isfinite(image).all():
    raise RuntimeError('Unexpected HDR image format.')
y=(np.arange(spec.height,dtype=np.float32)+.5)/spec.height
# Broad cool upper sky, soft amber near the horizon; avoid hard bands and
# preserve the existing sunless panorama rather than creating a sun disc.
cool=np.exp(-((y-.30)/.205)**2)
warm=np.exp(-((y-.47)/.073)**2)
factors=np.stack((1-.18*cool+.04*warm,1-.08*cool-.07*warm,1+.07*cool-.15*warm),axis=1)
result=np.maximum(image*factors[:,None,:],0.).astype(np.float32)
writer=oiio.ImageOutput.create(str(OUT))
if not writer or not writer.open(str(OUT),oiio.ImageSpec(spec.width,spec.height,3,oiio.FLOAT)):
    raise RuntimeError('Cannot create the layered HDR.')
if not writer.write_image(result):raise RuntimeError('Cannot write the layered HDR.')
writer.close()
check=oiio.ImageInput.open(str(OUT)); loaded=check.read_image();check.close()
if loaded.shape!=image.shape or not np.isfinite(loaded).all() or loaded.max()>image.max()*1.1:
    raise RuntimeError('The layered HDR failed validation.')
print('Saved layered HDR:',OUT,'dimensions:',loaded.shape,'maximum:',float(loaded.max()))
