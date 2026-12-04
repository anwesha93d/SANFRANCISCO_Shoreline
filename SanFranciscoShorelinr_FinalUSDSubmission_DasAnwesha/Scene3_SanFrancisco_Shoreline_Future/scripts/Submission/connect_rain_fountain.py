import csv
import omni.usd
from pxr import UsdGeom

# SETTINGS
DATA_FILE = r"C:\omniverse\data_world\data\rain_phoenix.csv"
WATER = "/World/_Tier_Fountain/Water"
RAIN_THRESHOLD = 0.0
FRAMES_PER_HOUR = 24

stage = omni.usd.get_context().get_stage()
water = stage.GetPrimAtPath(WATER)

if not water.IsValid():
    raise ValueError("Water mesh not found. Check the WATER path.")

with open(DATA_FILE, newline="", encoding="utf-8-sig") as file:
    rows = list(csv.DictReader(file))

visibility = UsdGeom.Imageable(water).CreateVisibilityAttr()

for time in visibility.GetTimeSamples():
    visibility.ClearAtTime(time)

for row in rows:
    hour = int(row["hour"])
    rain = float(row["rain_mm"])

    state = (
        UsdGeom.Tokens.inherited
        if rain > RAIN_THRESHOLD
        else UsdGeom.Tokens.invisible
    )
    visibility.Set(state, hour * FRAMES_PER_HOUR)

print(f"Connected {len(rows)} rainfall readings to {WATER}")