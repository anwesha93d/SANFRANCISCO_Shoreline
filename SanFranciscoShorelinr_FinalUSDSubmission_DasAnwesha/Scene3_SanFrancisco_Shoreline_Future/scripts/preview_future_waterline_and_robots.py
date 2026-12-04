"""Run both future-scene updates in the currently open USD Composer stage."""
import runpy
from pathlib import Path
folder=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\scripts')
runpy.run_path(str(folder/'future_side_glass_waterline_correction.py'),run_name='__main__')
runpy.run_path(str(folder/'future_aerial_drone_and_manta.py'),run_name='__main__')
