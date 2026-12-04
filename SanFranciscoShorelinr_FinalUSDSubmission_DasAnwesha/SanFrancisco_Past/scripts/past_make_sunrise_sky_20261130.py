"""Grade the existing sunless panorama into a softly layered sunrise."""
from pathlib import Path
import math, os, re

ROOT = Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past')
SOURCE = ROOT / 'assets' / 'past_sunset_sunless.hdr'
OUT = Path(os.environ.get('PAST_SUNRISE_OUTPUT', str(ROOT / 'assets' / 'past_sunrise_richer_sunless.hdr')))

with SOURCE.open('rb') as source:
    header = []
    while True:
        line = source.readline()
        if not line: raise RuntimeError('Invalid HDR header')
        header.append(line)
        if line == b'\n': break
    resolution = source.readline()
    match = re.fullmatch(rb'-Y (\d+) \+X (\d+)\s*', resolution)
    if not match: raise RuntimeError('Unexpected HDR orientation')
    h, w = map(int, match.groups())
    if not 8 <= w <= 32767: raise RuntimeError('Unsupported HDR width')
    rows = []
    for row in range(h):
        prefix = source.read(4)
        if len(prefix) != 4 or prefix[:2] != b'\x02\x02' or prefix[2]*256+prefix[3] != w:
            raise RuntimeError('Unexpected HDR scanline encoding')
        channels = []
        for channel in range(4):
            result = bytearray()
            while len(result) < w:
                code = source.read(1)
                if not code: raise RuntimeError('Truncated HDR')
                n = code[0]
                if n > 128:
                    val = source.read(1)
                    if not val: raise RuntimeError('Truncated HDR')
                    result.extend(val * (n-128))
                elif n:
                    val = source.read(n)
                    if len(val) != n: raise RuntimeError('Truncated HDR')
                    result.extend(val)
                else: raise RuntimeError('Invalid HDR run')
            if len(result) != w: raise RuntimeError('Invalid HDR scanline')
            channels.append(result)
        rows.append(channels)

def rgb_to_rgbe(r,g,b):
    peak=max(r,g,b)
    if peak < 1e-32: return (0,0,0,0)
    mantissa, exponent = math.frexp(peak)
    scale=mantissa*256.0/peak
    return (min(255,int(r*scale)), min(255,int(g*scale)), min(255,int(b*scale)), exponent+128)

with OUT.open('wb') as dest:
    dest.writelines(header); dest.write(resolution)
    for iy, chans in enumerate(rows):
        y=(iy+.5)/h
        # Broad peach and rose around the horizon, cooler lavender-blue above.
        amber=math.exp(-((y-.465)/.115)**2)
        rose=math.exp(-((y-.37)/.11)**2)
        upper=math.exp(-((y-.22)/.19)**2)
        factors=(1+.28*amber+.10*rose-.04*upper,
                 1+.01*amber-.09*rose-.07*upper,
                 1-.27*amber+.03*rose+.11*upper)
        out=[bytearray(w) for _ in range(4)]
        for x in range(w):
            e=chans[3][x]
            if e:
                scale=math.ldexp(1.0,e-136)
                value=rgb_to_rgbe(chans[0][x]*scale*factors[0],chans[1][x]*scale*factors[1],chans[2][x]*scale*factors[2])
                for c in range(4):out[c][x]=value[c]
        dest.write(bytes((2,2,w>>8,w&255)))
        # Valid literal-only Radiance RLE; no extra packages required.
        for channel in out:
            for start in range(0,w,128):
                block=channel[start:start+128]
                dest.write(bytes((len(block),))); dest.write(block)
print('Created sunless layered sunrise:',OUT, 'size',w,'x',h)
