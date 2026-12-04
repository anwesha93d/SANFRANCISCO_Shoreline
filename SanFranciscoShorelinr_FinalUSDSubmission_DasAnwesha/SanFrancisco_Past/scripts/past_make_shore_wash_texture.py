"""Generate a soft, broken alpha texture for the past-scene shoreline wash."""
from pathlib import Path
import os
import numpy as np
from PIL import Image,ImageFilter

ROOT=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past')
OUT=Path(os.environ.get('PAST_SHORE_TEXTURE_OUTPUT',str(ROOT/'assets'/'past_shore_wash_soft.png')))
W,H=512,128
rng=np.random.default_rng(20261130)
small=Image.fromarray(rng.integers(0,256,size=(24,80),dtype=np.uint8),'L')
noise=np.asarray(small.resize((W,H),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(2)),dtype=np.float32)/255.
x=np.arange(W,dtype=np.float32)[None,:]/W;y=np.arange(H,dtype=np.float32)[:,None]/(H-1)
rhythm=.68+.18*np.sin(2*np.pi*(8*x+.06))+.10*np.sin(2*np.pi*(17*x+.21))
fade=np.maximum(np.sin(np.pi*y),0.)**1.7
fizz=np.clip((noise-.24)*2.0,0,1)
alpha=np.clip(88.*fade*rhythm*fizz,0,100).astype(np.uint8)
image=np.empty((H,W,4),dtype=np.uint8);image[:,:,:3]=(210,226,224);image[:,:,3]=alpha
Image.fromarray(image,'RGBA').save(OUT)
print('Saved soft shoreline wash texture:',OUT)
