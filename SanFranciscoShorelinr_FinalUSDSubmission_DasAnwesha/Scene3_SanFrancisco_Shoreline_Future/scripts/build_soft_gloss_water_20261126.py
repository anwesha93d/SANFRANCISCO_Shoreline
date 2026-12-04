"""Tone down the existing ocean reflection without blurring its wave detail."""
from pathlib import Path
source=Path('water_ocean_material_reference.mdl');dest=Path('Water_Soft_Gloss_20261126.mdl')
text=source.read_text(encoding='utf8')
old='::df::specular_bsdf(color(1.f, 1.f, 1.f), ::df::scatter_reflect_transmit, "")'
new='::df::specular_bsdf(color(0.80f, 0.80f, 0.80f), ::df::scatter_reflect_transmit, "")'
if text.count(old)!=1 or 'Copyright 2024 NVIDIA Corporation' not in text:raise RuntimeError('Unexpected original ocean material.')
if dest.exists():raise RuntimeError('The water material already exists.')
dest.write_text(text.replace(old,new),encoding='utf8');print('Prepared',dest)
