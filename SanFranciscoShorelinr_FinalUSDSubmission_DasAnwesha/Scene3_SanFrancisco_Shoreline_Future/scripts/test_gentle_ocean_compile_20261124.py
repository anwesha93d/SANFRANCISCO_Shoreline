"""Run in Kit headless to verify the modified ocean module compiles."""
from pathlib import Path
import traceback,omni.kit.app
result=Path(__file__).resolve().parent/'gentle_ocean_compile_20261124.txt'
try:
    import omni.mdl.neuraylib
    loader=omni.mdl.neuraylib.get_neuraylib()
    if not loader:raise RuntimeError('No MDL compiler')
    module=loader.createMdlModule((result.parent/'Water_Gentle_Reflection_20261124.mdl').resolve().as_uri())
    if not module or not module.valid():raise RuntimeError('Modified MDL did not compile')
    loader.destroyMdlModule(module)
    result.write_text('PASS gentle ocean MDL compiled in Kit',encoding='utf8')
except Exception:
    result.write_text('FAIL\n'+traceback.format_exc(),encoding='utf8')
finally:omni.kit.app.get_app().post_quit()
