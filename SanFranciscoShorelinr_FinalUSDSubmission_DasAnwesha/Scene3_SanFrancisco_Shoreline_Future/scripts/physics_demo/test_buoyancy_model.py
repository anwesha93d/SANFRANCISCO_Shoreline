"""Check the isolated buoyancy math; this is not a PhysX integration test."""
import math
import unittest
from buoyancy_model import displaced_volume_cm3, vertical_force_kg_cm_s2


class SphericalBuoyancyTests(unittest.TestCase):
    def test_displacement_at_three_water_levels(self):
        r = 40.0
        full = 4 * math.pi * r**3 / 3
        self.assertEqual(displaced_volume_cm3(r, r, 0), 0)
        self.assertAlmostEqual(displaced_volume_cm3(r, 0, 0), full / 2)
        self.assertAlmostEqual(displaced_volume_cm3(r, -r, 0), full)

    def test_force_balances_half_density_body_at_half_immersion(self):
        r = 40.0
        full_cm3 = 4 * math.pi * r**3 / 3
        mass_kg = full_cm3 * 0.0005  # 500 kg/m^3
        self.assertAlmostEqual(vertical_force_kg_cm_s2(r, 0, 0, 0, 0), mass_kg * 981)

    def test_drag_depends_on_relative_velocity_and_only_when_wet(self):
        stationary = vertical_force_kg_cm_s2(40, 0, 0, 0, 0, damping_kg_s=1000)
        self.assertLess(vertical_force_kg_cm_s2(40, 0, 0, 10, 0, damping_kg_s=1000), stationary)
        self.assertGreater(vertical_force_kg_cm_s2(40, 0, 0, 0, 10, damping_kg_s=1000), stationary)
        self.assertEqual(vertical_force_kg_cm_s2(40, 50, 0, -10, 0, damping_kg_s=1000), 0)

    def test_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            displaced_volume_cm3(0, 0, 0)
        with self.assertRaises(ValueError):
            vertical_force_kg_cm_s2(1, 0, 0, 0, 0, density_kg_m3=-1)


if __name__ == '__main__':
    unittest.main()
