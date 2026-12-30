# 3T Sahur and LARP scene analysis

The branch contains the Logitech C270 STEP model and DWG, the headless robot API, LARP firmware and YOLO26n inference code with its tests. The analysis process only reads camera frames. It has no control actions, custom dashboard, personal profiles or tracking.

## Raspberry Pi 5

Use 64-bit Raspberry Pi OS with the existing robot wiring, network and GPIO configuration. The C270 uses V4L2. The controller imports RPi.GPIO via the Pi 5 compatible system package. Use a separate checkout from any running dashboard. Only one process should own the camera and motor hardware. The original robot API expects an isolated robot network and has no authentication.

```sh
sudo apt install python3-venv python3-rpi-lgpio
python3 -m venv --system-site-packages .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python threat_analysis.py --export
```

Export downloads the official COCO checkpoint and produces a 320 px NCNN model. Alternatively, extract an existing export as `yolo26n_ncnn_model/` here. To verify detection without starting the robot API, run `python threat_analysis.py --image path/to/frame.jpg`.

Run `python run.py` on the Pi for the camera, drive, actuator, watchdog and registration APIs. The supplied scout and camera firmware expect the hub at 10.42.0.1 on port 8080. Set their existing A/B identities and network settings before flashing. In a second terminal in the same checkout run one analyzer at a time.

```sh
. .venv/bin/activate
python threat_analysis.py --source 3tsahur --show
python threat_analysis.py --source larp-a --report blocked-exit
python threat_analysis.py --source larp-b --zone 0.2 0.5 0.8 1 --once
```

Use `--hub http://10.42.0.1:8080` from a separate operator computer. The optional `--show` window uses the default Ultralytics person boxes, class names and confidence scores. Omit it on a headless Pi. Use Ctrl+C to end a session. The first C270 request may return unavailable during startup. Continuous mode retries. A paused or unavailable one-shot request exits with status 2.

## Reading the JSON lines

- Each line contains one source, a UTC processing timestamp and a scene summary. Frames are processed in memory. Nothing is written to disk by default.
- A review cue means the model detected a possible sharp object (knife or scissors), people and vehicles within the same frame, or an occupied watch zone. These observations do not establish intent, ownership, proximity, motion or a safe route. Empty results can include missed detections.
- `--zone` specifies left, top, right and bottom as fractions of the image dimensions. A person or vehicle counts when the bottom center of its box falls inside. Recheck the zone after the camera moves.
- Repeated cues appeared in consecutive processed samples. They reset on a missing frame or motion pause. There is no individual risk score. Demographics, names and criminal records are not inputs.
- Repeat `--report` for current operator observations of smoke, fire, a blocked exit, exposed wiring, a spill or falling debris. These are manual inputs for the duration of the process. Restart without the option to clear a report. They remain separate from visual detections. Run `python threat_analysis.py --help` for the accepted spellings.
- The camera endpoint declines frames during recent drive commands. No inference runs on missing frames. Check `state` before using the observations.

Run `python -m unittest discover -s tests` on a development machine without connected motors. Physical Pi, C270 and LARP operation requires separate bench verification.
