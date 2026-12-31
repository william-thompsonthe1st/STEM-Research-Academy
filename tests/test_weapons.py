import unittest
from unittest.mock import Mock, patch

import numpy as np

from scene import Scene
from threat_analysis import plot
from weapons import WeaponDetector, decode, verify


class WeaponTests(unittest.TestCase):
    def setUp(self):
        self.scores = np.zeros((1, 300, 2), np.float32)
        self.boxes = np.zeros((1, 300, 4), np.float32)
        self.frame = np.zeros((480, 640, 3), np.uint8)

    def test_frame_to_tensor_and_coordinates(self):
        self.frame[:, :] = [0, 0, 255]
        detector = WeaponDetector.__new__(WeaponDetector)
        detector.threshold = .4
        detector.session = Mock()
        self.scores[0, 1] = [.95, .2]
        self.boxes[0, 1] = [.5, .25, .25, .5]
        detector.session.run.return_value = self.scores, self.boxes
        result = detector.predict(self.frame)
        tensor = detector.session.run.call_args.args[1]["pixel_values"]
        self.assertEqual(tensor.shape, (1, 3, 640, 640))
        np.testing.assert_array_equal(tensor[0, :, 0, 0], [1., 0., 0.])
        label, bounds, score = result[0]
        self.assertEqual(label, "firearm")
        self.assertEqual(bounds, (.375, 0., .625, .5))
        self.assertAlmostEqual(score, .95)

    def test_threshold_class_clipping_and_invalid_boxes(self):
        self.scores[0, :3] = [[.39, .1], [.43, .84], [.97, .02]]
        self.boxes[0, :3] = [[.5, .5, .1, .1], [1, .5, .5, .25], [.5, .5, 0, .3]]
        result = decode(self.scores, self.boxes, .4)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0][:2], ("knife", (.75, .375, 1, .625)))
        self.scores[0, 0, 0] = np.nan
        with self.assertRaises(ValueError):
            decode(self.scores, self.boxes, .4)
        with self.assertRaises(ValueError):
            decode(self.scores[:, :1], self.boxes, .4)

    def test_bad_download_cannot_load(self):
        with self.assertRaisesRegex(ValueError, "checksum"):
            verify(b"not a model")

    def test_scene_flags_are_independent_of_people_and_clear(self):
        detector = Scene(zone=(0, 0, 1, 1))
        gun = ("firearm", (.2, .1, .6, .4), .9321)
        first = detector.update([gun])
        self.assertTrue(first["review_requested"])
        self.assertEqual(first["observations"]["watch_zone_counts"], {})
        self.assertEqual(first["observations"]["cues"], ["possible_firearm"])
        self.assertEqual(first["observations"]["object_flags"],
                         [{"label": "firearm", "xyxyn": list(gun[1]), "confidence": .9321}])
        next_frame = detector.update([gun, ("person", gun[1], .8)])["observations"]
        self.assertEqual(next_frame["object_flags"], first["observations"]["object_flags"])
        self.assertEqual(next_frame["repeated_cues"], ["possible_firearm"])
        self.assertIsNone(detector.update(state="unavailable")["observations"])
        self.assertEqual(detector.update([])["observations"]["object_flags"], [])

    @patch("ultralytics.engine.results.Results")
    def test_stock_renderer_uses_pixel_coordinates_and_confidence(self, results):
        detections = [(name, (.25, .25, .5, .75), .85)
                      for name in ("person", "firearm", "knife", "scissors", "bus")]
        plot(self.frame, detections)
        fields = results.call_args.kwargs
        self.assertEqual(fields["names"], {0: "person", 1: "firearm", 2: "knife", 3: "scissors"})
        self.assertEqual(fields["boxes"].shape, (4, 6))
        np.testing.assert_allclose(fields["boxes"][1], [160, 120, 320, 360, .85, 1])
        results.return_value.plot.assert_called_once_with(conf=True)
