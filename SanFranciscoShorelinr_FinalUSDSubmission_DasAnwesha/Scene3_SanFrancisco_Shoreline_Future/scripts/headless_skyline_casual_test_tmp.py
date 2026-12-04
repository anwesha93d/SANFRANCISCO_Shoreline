import runpy, traceback
from pathlib import Path
import omni.kit.app
out=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\skyline_casual_headless_result.log')
try:
    runpy.run_path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\test_skyline_casual_preview_tmp.py',run_name='__main__')
    out.write_text('PASS',encoding='utf8')
except Exception:
    out.write_text('FAIL\n'+traceback.format_exc(),encoding='utf8')
finally:
    omni.kit.app.get_app().post_quit()
