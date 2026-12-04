"""Produce a lightly roughened derivative of the local NVIDIA ocean sample."""
from pathlib import Path
folder=Path(__file__).resolve().parent
source=folder/'water_ocean_material_reference.mdl'
if not source.is_file():
    source=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\water_ocean_material_reference.mdl')
text=source.read_text(encoding='utf8')
old='::df::specular_bsdf(color(1.f, 1.f, 1.f), ::df::scatter_reflect_transmit, "")'
new='::df::microfacet_ggx_smith_bsdf(roughness_u: 0.06f, roughness_v: 0.06f, tint: color(1.f), mode: ::df::scatter_reflect_transmit)'
if text.count(old)!=1:raise RuntimeError('Unexpected original ocean material')
out=folder/'Water_Gentle_Reflection_20261124.mdl'
out.write_text(text.replace(old,new),encoding='utf8')
print('Created',out)
