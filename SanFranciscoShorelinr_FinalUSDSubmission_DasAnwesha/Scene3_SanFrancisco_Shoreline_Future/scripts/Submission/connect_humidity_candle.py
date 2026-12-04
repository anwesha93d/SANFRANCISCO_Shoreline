import csv
import omni.usd
from pxr import Gf, UsdGeom, UsdLux

# SETTINGS
DATA_FILE = r"C:\omniverse\data_world\data\humidity_phoenix.csv"
CANDLE_LIGHT = "/World/WallCandleSmall/SphereLight"

MIN_HUMIDITY = 14.0
MAX_HUMIDITY = 53.0
MIN_INTENSITY = 0.3
MAX_INTENSITY = 8.0
FRAMES_PER_HOUR = 24

LOW_COLOR = Gf.Vec3f(0.1, 0.35, 1.0)
HIGH_COLOR = Gf.Vec3f(1.0, 0.35, 0.03)

stage = omni.usd.get_context().get_stage()
prim = stage.GetPrimAtPath(CANDLE_LIGHT)

if not prim.IsValid():
    raise ValueError("Candle light not found. Check CANDLE_LIGHT.")

with open(DATA_FILE, newline="", encoding="utf-8-sig") as file:
    rows = list(csv.DictReader(file))

# Stop movement added by the earlier experiment.
for op in UsdGeom.Xformable(prim).GetOrderedXformOps():
    if op.GetOpName() == "xformOp:translate:humidityMovement":
        attr = op.GetAttr()
        for time in attr.GetTimeSamples():
            attr.ClearAtTime(time)
        op.Set(Gf.Vec3d(0, 0, 0))

light = UsdLux.LightAPI(prim)
intensity = light.GetIntensityAttr()
color = light.GetColorAttr()
light.GetEnableColorTemperatureAttr().Set(False)

for attr in (intensity, color):
    for time in attr.GetTimeSamples():
        attr.ClearAtTime(time)

for row in rows:
    hour = int(row["hour"])
    humidity = float(row["humidity"])
    amount = (humidity - MIN_HUMIDITY) / (MAX_HUMIDITY - MIN_HUMIDITY)
    amount = max(0.0, min(1.0, amount))

    brightness = MIN_INTENSITY + amount * (MAX_INTENSITY - MIN_INTENSITY)
    light_color = LOW_COLOR * (1 - amount) + HIGH_COLOR * amount
    frame = hour * FRAMES_PER_HOUR

    intensity.Set(brightness, frame)
    color.Set(light_color, frame)

print(f"Connected {len(rows)} humidity readings to the candle light.")