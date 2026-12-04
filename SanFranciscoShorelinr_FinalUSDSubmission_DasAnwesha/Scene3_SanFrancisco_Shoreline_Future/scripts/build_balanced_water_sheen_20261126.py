"""Create a restrained reflection softening for the NVIDIA ocean sample."""
from pathlib import Path
src=Path('water_ocean_material_reference.mdl');dst=Path('Water_Balanced_Sheen_20261126.mdl')
text=src.read_text(encoding='utf8')
old='::df::specular_bsdf(color(1.f, 1.f, 1.f), ::df::scatter_reflect_transmit, "")'
new='::df::microfacet_ggx_smith_bsdf(roughness_u: 0.025f, roughness_v: 0.025f, tint: color(1.f), mode: ::df::scatter_reflect_transmit)'
if text.count(old)!=1 or 'Copyright 2024 NVIDIA Corporation' not in text:raise RuntimeError('Unexpected ocean material.')
if dst.exists():raise RuntimeError('Refusing to overwrite existing material.')
dst.write_text(text.replace(old,new),encoding='utf8');print('Prepared',dst)
