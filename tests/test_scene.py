import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from scene import Scene
from threat_analysis import read_frame


PERSON = ("person", (0.1, 0.2, 0.5, 0.9), .9)
BUS = ("bus", (0.5, 0.2, 0.9, 0.9), .75)
KNIFE = ("knife", (0.2, 0.3, 0.3, 0.35), .81)


class SceneTests(unittest.TestCase):
    def test_no_person_scoring(self):
        result = Scene().update([PERSON, PERSON, ("handbag", PERSON[1], .95)])
        self.assertEqual(result["observations"]["counts"], {"person": 2})
        self.assertEqual(result["observations"]["cues"], [])
        self.assertFalse(result["review_requested"])
        for key in ("ethnicity", "gender", "repeat-offender", "name"):
            with self.assertRaises(ValueError):
                Scene([key])

    def test_operator_input_stays_separate_even_with_a_camera_outage(self):
        scene = Scene(["smoke", "smoke"])
        result = scene.update([])
        self.assertTrue(result["review_requested"])
        self.assertEqual(result["observations"]["cues"], [])
        self.assertEqual(scene.update(state="unavailable"), {
            "state": "unavailable", "operator_reports": ["smoke"], "observations": None,
        })

    def test_repeat_cues_are_scene_level_and_reset(self):
        scene = Scene()
        first = scene.update([PERSON, BUS, KNIFE])["observations"]
        self.assertEqual(first["repeated_cues"], [])
        self.assertEqual(first["cues"], ["people_and_vehicles_in_frame", "possible_sharp_object"])
        again = scene.update([KNIFE])["observations"]
        self.assertEqual(again["repeated_cues"], ["possible_sharp_object"])
        self.assertNotIn("person", again["counts"])
        for state in ["paused", "unavailable"]:
            self.assertIsNone(scene.update(state=state)["observations"])
            self.assertEqual(scene.update([KNIFE])["observations"]["repeated_cues"], [])

    def test_watch_zone_uses_box_bottom_center(self):
        scene = Scene(zone=(0, .7, .5, 1))
        data = scene.update([PERSON, BUS, ("person", (-2, -3, 1, 1), .9)])["observations"]
        self.assertEqual(data["watch_zone_counts"], {"person": 1})
        self.assertIn("watch_zone_occupied", data["cues"])
        for zone in [(0, 0, 0, 1), (0, 1, 1, 0), (0, 0, 2, 1), (0, 0, float("nan"), 1)]:
            with self.assertRaises(ValueError):
                Scene(zone=zone)

    @patch("threat_analysis.urlopen")
    def test_unavailable_paused_or_corrupt_frame(self, request):
        url = "http://127.0.0.1:8080"
        for code, state in [(409, "paused"), (503, "unavailable")]:
            request.side_effect = HTTPError(url, code, "test", {}, None)
            self.assertEqual(read_frame(url, "larp-a"), (state, None))
        request.side_effect = None
        response = MagicMock()
        request.return_value.__enter__.return_value = response
        response.headers.get_content_type.return_value = "image/jpeg"
        response.read.return_value = b"invalid"
        self.assertEqual(read_frame(url, "3tsahur"), ("unavailable", None))
        request.assert_called_with(url + "/api/frames/3tsahur", timeout=2)

    @patch("threat_analysis.urlopen")
    def test_camera_jpeg_decode(self, request):
        import cv2
        import numpy as np
        response = request.return_value.__enter__.return_value
        response.headers.get_content_type.return_value = "image/jpeg"
        response.read.return_value = cv2.imencode(".jpg", np.zeros((480, 640, 3), np.uint8))[1].tobytes()
        state, frame = read_frame("http://127.0.0.1:8080", "larp-b")
        self.assertEqual(state, "available")
        self.assertEqual(frame.shape, (480, 640, 3))
