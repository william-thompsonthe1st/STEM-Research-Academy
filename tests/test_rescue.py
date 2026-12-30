import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from robot_server.rescue import describe
from robot_server.vision import VisionManager
from tools.filter_coco_people import people_only
from tools.check_sahur import check_stream

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None


class LabelTests(unittest.TestCase):
    def test_bench_check_counts_unique_updates_and_rejects_frozen_feed(self):
        def sample(stamp):
            state = dict(enabled=True, available=True, error=None, updated_at_ms=stamp,
                         detections=[dict(label="person", upper_color="red")])
            return dict(camera_available=True, camera_device="/dev/video0", vision={"3tsahur": state})

        updates = iter([100, 100, 600, 1100, 1600, 2100])
        self.assertEqual(check_stream(lambda: sample(next(updates)), Mock()), ("/dev/video0", 5, 500))
        with self.assertRaisesRegex(RuntimeError, "Fewer than five"):
            check_stream(lambda: sample(100), Mock())

    def test_multiclass_and_background_labels(self):
        person = "0 0.4 0.5 0.1 0.7\n"
        other = "10 0.2 0.2 0.1 0.1\n"
        self.assertEqual(people_only(other + person + person), person * 2)
        self.assertEqual(people_only(other), "")
        with self.assertRaises(ValueError):
            people_only("0 nan 0 0 0")


def box(cls, *bounds):
    return SimpleNamespace(cls=[cls], conf=[0.91], xyxy=np.array([bounds]))


@unittest.skipUnless(cv2, "OpenCV is optional on the base dashboard")
class RescueTests(unittest.TestCase):
    def setUp(self):
        self.frame = np.zeros((240, 320, 3), dtype=np.uint8)
        self.frame[:120] = (0, 0, 255)
        self.frame[120:] = (255, 0, 0)
        self.person = box(0, 10, 10, 90, 210)

    def test_positions_colors_and_edge(self):
        people = describe(self.frame, [box(0, 300, 210, 330, 250), self.person, box(2, 0, 0, 50, 50)])
        self.assertEqual([p["number"] for p in people], [1, 2])
        first, second = people
        self.assertEqual((first["position"], first["upper_color"], first["lower_color"]), ("left", "red", "blue"))
        self.assertEqual((second["position"], second["frame_edge"], second["lower_color"]), ("right", True, "unknown"))
        self.assertEqual(second["x2"], 320)
        self.assertNotIn("gender", first)
        self.assertNotIn("ethnicity", first)

    def test_bag_context_is_optional_and_ambiguous_matches_are_ignored(self):
        boxes = [self.person, box(24, 30, 50, 60, 90)]
        self.assertEqual(describe(self.frame, boxes)[0]["nearby_bags"], [])
        result = describe(self.frame, boxes, True)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["nearby_bags"], ["backpack"])
        self.assertFalse(any(p["nearby_bags"] for p in describe(self.frame, boxes + [self.person], True)))

    def test_jpeg_worker_filters_and_clears_on_error(self):
        source = Mock(return_value=cv2.imencode(".jpg", self.frame)[1].tobytes())
        with patch.dict(os.environ, {"VISION_BAG_CONTEXT": "0"}):
            manager = VisionManager({"3tsahur": source})
        manager._model = Mock(return_value=[SimpleNamespace(
            names={0: "person"}, boxes=[self.person, box(5, 20, 0, 170, 130)])])
        manager._enabled["3tsahur"] = True
        manager._run_one("3tsahur")
        self.assertEqual(manager._model.call_args.kwargs["classes"], [0])
        state = manager.snapshot("3tsahur")
        self.assertEqual([p["label"] for p in state["detections"]], ["person"])
        self.assertEqual(state["frame_width"], 320)
        source.return_value = None
        manager._run_one("3tsahur")
        self.assertEqual(manager.snapshot("3tsahur")["detections"], [])
        self.assertFalse(manager.snapshot("3tsahur")["available"])

    def test_disable_during_inference_discards_results(self):
        manager = VisionManager({"camera": lambda: self.frame})
        manager._enabled["camera"] = True

        def disable(*args, **kwargs):
            manager._enabled["camera"] = False
            return [SimpleNamespace(names={0: "person"}, boxes=[self.person])]

        manager._model = disable
        manager._run_one("camera")
        self.assertEqual(manager.snapshot("camera")["detections"], [])
