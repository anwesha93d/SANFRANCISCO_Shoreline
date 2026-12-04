from pathlib import Path
root=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display')
source=(root/'render_graph_preview.py').read_text(encoding='utf-8')
source=source.replace('Sea_Level_2030_2100_Display_Graph.usdc','enlarged_display_preview.usdc')
source=source.replace('Sea_Level_Graph_Preview.png','Meter_Enlarged_Preview.png')
source=source.replace("name in ('DecimalPoint','HeaderAccent','LeftAccent','RightAccent')", "name in ('DecimalPoint','HeaderAccent','LeftAccent','RightAccent','Subtitle','YearLabel','RiseLabel')")
exec(compile(source, str(root/'render_graph_preview.py'), 'exec'))
