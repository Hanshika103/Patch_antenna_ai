import unittest
from utils.inspection import VIEWS, inspect_design, reference


class InspectionTests(unittest.TestCase):
    def test_contacts(self):
        ground, board, patch, feed = inspect_design(
            (38, 29, 48, 39), 1.6, 0.035, measures=False
        ).data
        self.assertEqual(max(ground.z), min(board.z))
        self.assertEqual(max(board.z), min(patch.z))
        self.assertAlmostEqual(max(patch.z) - min(patch.z), 0.035)
        self.assertEqual(max(feed.y), min(patch.y))
        self.assertEqual(feed.z, patch.z)
        self.assertEqual(len(board.i), 12)

    def test_modes(self):
        for view in VIEWS:
            fig = inspect_design((38, 29, 48, 39), 1.6, 0.035, view, 100, 10)
            self.assertGreater(min(fig.data[2].z), max(fig.data[1].z))
            self.assertIn("0.035 mm", fig.data[2].hovertemplate)
            self.assertTrue(fig.layout.scene.annotations)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            inspect_design((48, 29, 38, 39), 1.6, 0.035)

    def test_reference(self):
        w, length, gw, gl = reference(2.4, 4.4, 1.6)
        self.assertAlmostEqual(w, 38.036, 2)
        self.assertAlmostEqual(length, 29.44, 2)
        self.assertAlmostEqual(gw - w, 9.6)
        self.assertAlmostEqual(gl - length, 9.6)
