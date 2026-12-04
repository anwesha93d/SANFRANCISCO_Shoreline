"""Create a lightly roughened derivative of the existing NVIDIA ocean MDL."""
from pathlib import Path
src=Path('water_ocean_material_reference.mdl')
dst=Path('Water_Subtle_Reflection_20261126.mdl')
original=src.read_text(encoding='utf8')
old='::df::specular_bsdf(color(1.f, 1.f, 1.f), ::df::scatter_reflect_transmit, "")'
new='::df::microfacet_ggx_smith_bsdf(roughness_u: 0.10f, roughness_v: 0.10f, tint: color(1.f), mode: ::df::scatter_reflect_transmit)'
if original.count(old)!=1 or 'Copyright 2024 NVIDIA Corporation' not in original:raise RuntimeError('Unexpected ocean material.')
if dst.exists():raise RuntimeError('Refusing to overwrite existing material.')
dst.write_text(original.replace(old,new),encoding='utf8')
print('Prepared',dst)
