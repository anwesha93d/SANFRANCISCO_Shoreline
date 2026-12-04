"""Small analytic spherical-buoy model in centimeter/kilogram/second units.

This module only computes forces; it does not start PhysX, create a stage, or
change the user's scene.  The surface is an idealized horizontal plane, not a
fluid solver or the visible procedural wave geometry.
"""
import math


def displaced_volume_cm3(radius_cm, center_y_cm, water_y_cm):
    """Return the volume of a sphere below a horizontal water plane."""
    if not all(math.isfinite(float(v)) for v in (radius_cm, center_y_cm, water_y_cm)):
        raise ValueError("All buoy and surface coordinates must be finite.")
    if radius_cm <= 0:
        raise ValueError("The buoy radius must be positive.")
    depth_cm = max(0.0, min(2.0 * radius_cm, water_y_cm - center_y_cm + radius_cm))
    return math.pi * depth_cm * depth_cm * (radius_cm - depth_cm / 3.0)


def vertical_force_kg_cm_s2(radius_cm, center_y_cm, water_y_cm, body_v_y_cm_s,
                          water_v_y_cm_s, *, density_kg_m3=1000.0,
                          gravity_cm_s2=981.0, damping_kg_s=0.0):
    """Return hydrostatic buoyancy and vertical drag in stage force units.

    The signed drag depends on velocity relative to the water and is applied
    only while submerged. The returned force may be negative for a rapidly
    rising body. Gravity must be applied separately by PhysX.
    """
    args = (body_v_y_cm_s, water_v_y_cm_s, density_kg_m3, gravity_cm_s2, damping_kg_s)
    if not all(math.isfinite(float(v)) for v in args):
        raise ValueError("Force inputs must be finite.")
    if density_kg_m3 <= 0 or gravity_cm_s2 <= 0 or damping_kg_s < 0:
        raise ValueError("Density/gravity must be positive; damping cannot be negative.")
    v = displaced_volume_cm3(radius_cm, center_y_cm, water_y_cm)
    if v == 0:
        return 0.0
    full = 4.0 * math.pi * radius_cm ** 3 / 3.0
    # 1 m^3 = 1e6 cm^3; kg*cm/s^2 is the stage's force unit.
    buoyancy = density_kg_m3 / 1_000_000.0 * v * gravity_cm_s2
    drag = -damping_kg_s * min(1.0, v / full) * (body_v_y_cm_s - water_v_y_cm_s)
    return buoyancy + drag

