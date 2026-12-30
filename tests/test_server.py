import os
import time
import unittest
from unittest.mock import patch

import robot_server.app as app_module
from robot_server.app import _env_first, app, drive, drive_sequences, scout_registry, scout_sequences


class ServerTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def tearDown(self):
        drive.stop()
        app_module.last_drive_at = 0.0
        app_module.last_scout_motion_at.update(a=0.0, b=0.0)
        drive_sequences.clear()
        scout_sequences.clear()

    @staticmethod
    def current_command(**values):
        values["expires_at_ms"] = round(time.time() * 1000) + 1000
        return values

    def test_health(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["ok"])

    def test_partner_environment_names_remain_compatible(self):
        with patch.dict(os.environ, {"SCOUT_A_HOST": "partner-a.local"}, clear=True):
            self.assertEqual(_env_first("LARP_A_HOST", "SCOUT_A_HOST", default="larp-a.local"), "partner-a.local")
        with patch.dict(os.environ, {"LARP_A_HOST": "larp-a.local", "SCOUT_A_HOST": "partner-a.local"}, clear=True):
            self.assertEqual(_env_first("LARP_A_HOST", "SCOUT_A_HOST"), "larp-a.local")

    def test_status_exposes_optional_feature_health_without_blocking_control(self):
        response = self.client.get("/api/status")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn(data["camera_profile"], {"control", "balanced", "detail"})
        self.assertIn("camera_available", data)

    def test_drive_command(self):
        response = self.client.post(
            "/api/drive",
            json=self.current_command(forward=1, strafe=0, rotate=0, speed=0.5),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(drive.last_command["forward"], 1)
        self.assertEqual(drive.last_command["speed"], 0.5)

    def test_invalid_drive_command(self):
        response = self.client.post("/api/drive", json=self.current_command(forward="fast"))
        self.assertEqual(response.status_code, 400)

    def test_stale_big_robot_command_is_ignored(self):
        self.client.post(
            "/api/drive",
            json=self.current_command(forward=0, session="test", sequence=2),
        )
        response = self.client.post(
            "/api/drive",
            json=self.current_command(forward=1, session="test", sequence=1),
        )
        self.assertTrue(response.get_json()["stale"])
        self.assertEqual(drive.last_command["forward"], 0)

    def test_non_finite_drive_command(self):
        response = self.client.post("/api/drive", json=self.current_command(forward="NaN"))
        self.assertEqual(response.status_code, 400)

    def test_expired_big_robot_command_cannot_replay(self):
        drive.drive(1, 0, 0, 0.5)
        response = self.client.post(
            "/api/drive", json={"forward": 1, "expires_at_ms": 1}
        )
        self.assertEqual(response.status_code, 409)
        self.assertTrue(response.get_json()["expired"])
        self.assertEqual(drive.last_command["forward"], 0)

    def test_implausible_future_command_is_rejected(self):
        response = self.client.post(
            "/api/drive",
            json={"forward": 1, "expires_at_ms": round(time.time() * 1000) + 60_000},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(drive.last_command["forward"], 0)

    def test_headless_api(self):
        for path in ["/", "/api/vision/3tsahur", "/api/events", "/static/dashboard.js"]:
            self.assertEqual(self.client.get(path).status_code, 404)

    @patch("robot_server.app._snapshot_bytes", return_value=b"jpeg")
    def test_analysis_frames_are_read_only(self, capture):
        for source in ("3tsahur", "larp-a", "larp-b"):
            response = self.client.get("/api/frames/" + source)
            self.assertEqual(response.mimetype, "image/jpeg")
            self.assertEqual(response.data, b"jpeg")
            self.assertIn("no-store", response.headers["Cache-Control"])
            capture.assert_called_with(source)
            self.assertEqual(self.client.post("/api/frames/" + source).status_code, 405)

    @patch("robot_server.app._control_is_active", side_effect=[False, True])
    @patch("robot_server.app._snapshot_bytes", return_value=b"jpeg")
    def test_camera_result_discarded_when_motion_starts(self, capture, active):
        self.assertEqual(self.client.get("/api/frames/larp-a").status_code, 409)

    @patch.dict("robot_server.app.os.environ", {"LARP_A_CAMERA_URL": "http://10.42.0.77/stream"}, clear=False)
    def test_explicit_camera_url_overrides_dynamic_registration(self):
        from robot_server.app import _scout_camera_url

        self.assertEqual(_scout_camera_url("a"), "http://10.42.0.77/stream")

    def test_staged_actuators_accept_targets_without_hardware_or_drive_changes(self):
        gimbal = self.client.post("/api/actuators/gimbal", json={"pan": 30, "tilt": -20})
        self.assertEqual(gimbal.status_code, 200)
        self.assertFalse(gimbal.get_json()["configured"])
        self.assertEqual(gimbal.get_json()["gimbal"]["pan"], 30)
        self.assertEqual(gimbal.get_json()["gimbal"]["tilt"], -20)
        ramp = self.client.post("/api/actuators/ramp", json={"state": "up"})
        self.assertEqual(ramp.status_code, 200)
        self.assertEqual(ramp.get_json()["ramp"]["state"], "up")
        self.assertEqual(drive.last_command["forward"], 0)

    def test_staged_actuator_rejects_invalid_values(self):
        response = self.client.post("/api/actuators/gimbal", json={"pan": "bad", "tilt": 0})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.post("/api/actuators/ramp", json={"state": "sideways"}).status_code, 400)

    def test_unknown_vision_source_is_rejected_without_affecting_drive(self):
        response = self.client.get("/api/frames/unknown")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(drive.last_command["forward"], 0)

    @patch("robot_server.app.camera.configure")
    def test_camera_profile_isolated_from_drive(self, configure):
        response = self.client.post("/api/camera/profile", json={"profile": "control"})
        self.assertEqual(response.status_code, 200)
        configure.assert_called_once_with(320, 240, 6)
        drive_response = self.client.post("/api/drive", json=self.current_command(forward=1))
        self.assertEqual(drive_response.status_code, 200)
        self.assertEqual(drive.last_command["forward"], 1)

    def test_invalid_camera_profile_is_rejected(self):
        self.assertEqual(self.client.post("/api/camera/profile", json={"profile": "unsafe"}).status_code, 400)

    @patch("robot_server.app.camera.configure")
    @patch("robot_server.app._snapshot_bytes")
    def test_optional_camera_work_is_deferred_while_a_larp_is_moving(self, snapshot, configure):
        app_module.last_scout_motion_at["a"] = time.monotonic()
        profile = self.client.post("/api/camera/profile", json={"profile": "control"})
        captured = self.client.get("/api/frames/larp-a")
        self.assertEqual(profile.status_code, 409)
        self.assertTrue(profile.get_json()["control_active"])
        self.assertEqual(captured.status_code, 409)
        self.assertTrue(captured.get_json()["control_active"])
        configure.assert_not_called()
        snapshot.assert_not_called()

    @patch("robot_server.app._snapshot_bytes", return_value=None)
    def test_unavailable_snapshot_does_not_affect_drive(self, snapshot):
        response = self.client.get("/api/frames/3tsahur")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(drive.last_command["forward"], 0)

    @patch("robot_server.app.scout_registry.record", return_value={
        "id": "a", "ip": "10.42.0.31", "last_seen": 1.0,
        "rssi": -51, "uptime_ms": 1200, "transport": "http",
    })
    def test_scout_can_register_its_dhcp_address(self, record):
        response = self.client.get(
            "/api/scouts/register?id=A&rssi=-51&uptime_ms=1200",
            environ_base={"REMOTE_ADDR": "10.42.0.31"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["registered"])
        record.assert_called_once_with("a", "10.42.0.31", -51, 1200, "http")

    @patch("robot_server.app.camera_registry.record", return_value={
        "id": "b", "ip": "10.42.0.42", "last_seen": 1.0,
        "rssi": -47, "uptime_ms": 2400, "transport": "http",
    })
    def test_camera_can_register_its_dhcp_address(self, record):
        response = self.client.get(
            "/api/cameras/register?id=B&rssi=-47&uptime_ms=2400",
            environ_base={"REMOTE_ADDR": "10.42.0.42"},
        )
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertTrue(body["registered"])
        self.assertEqual(body["stream"], "/api/scouts/b/camera.mjpg")
        record.assert_called_once_with("b", "10.42.0.42", -47, 2400)

    def test_scout_registration_rejects_unknown_id(self):
        response = self.client.get("/api/scouts/register?id=Z")
        self.assertEqual(response.status_code, 400)

    @patch("robot_server.app._scout_request", return_value={"id": "A", "motion": True, "motion_level": 42.5})
    def test_scout_status_proxy(self, scout_request):
        with patch("robot_server.app.scout_registry.snapshot", return_value={"ip": "10.42.0.20"}):
            response = self.client.get("/api/scouts/a/status")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["online"])
        self.assertTrue(response.get_json()["motion"])
        self.assertEqual(response.get_json()["motion_level"], 42.5)
        scout_request.assert_called_once_with("a", "/status")

    @patch("robot_server.app._scout_request", return_value={"ok": True})
    def test_scout_drive_proxy_clamps_values(self, scout_request):
        with patch("robot_server.app.scout_registry.snapshot", return_value={"ip": "10.42.0.21"}):
            response = self.client.post(
                "/api/scouts/b/drive",
                json=self.current_command(x=500, y=-500, speed=35),
            )
        self.assertEqual(response.status_code, 200)
        scout_request.assert_called_once_with(
            "b", "/drive", {"x": 100, "y": -100, "speed": 35}
        )

    @patch("robot_server.app._scout_request", return_value={"ok": True})
    def test_stale_scout_command_is_not_forwarded(self, scout_request):
        with patch("robot_server.app.scout_registry.snapshot", return_value={"ip": "10.42.0.20"}):
            self.client.post(
                "/api/scouts/a/drive",
                json=self.current_command(x=0, y=0, session="test", sequence=2),
            )
            response = self.client.post(
                "/api/scouts/a/drive",
                json=self.current_command(x=0, y=100, session="test", sequence=1),
            )
        self.assertTrue(response.get_json()["stale"])
        self.assertEqual(scout_request.call_count, 1)

    @patch("robot_server.app._scout_request", side_effect=OSError("must not be called"))
    def test_offline_scout_status_is_safe(self, scout_request):
        response = self.client.get("/api/scouts/a/status")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["online"])
        scout_request.assert_not_called()

    @patch("robot_server.app._scout_request", side_effect=OSError("must not be called"))
    def test_offline_scout_drive_fails_fast(self, scout_request):
        response = self.client.post(
            "/api/scouts/a/drive", json=self.current_command(x=0, y=100)
        )
        self.assertEqual(response.status_code, 409)
        scout_request.assert_not_called()


if __name__ == "__main__":
    unittest.main()
