# 3T Sahur and LARP scene analysis

The branch contains the Logitech C270 STEP model and DWG, the headless robot API, LARP firmware and local scene analysis. The analysis process only reads camera frames. It has no control actions, custom dashboard, personal profiles or tracking.

YOLO26n handles people, vehicles and scissors. The COCO checkpoint has no firearm class. A second detector, [TinyLens weapon-detector-small](https://huggingface.co/tinylens/weapon-detector-small), supplies firearm and knife boxes. This Apache-2.0 D-FINE nano model runs as a 7.1 MB INT8 ONNX file. The downloader pins the upstream revision and checks SHA-256 before installation and loading. Both models process the same frame sequentially on CPU.

## Raspberry Pi 5

Use 64-bit Raspberry Pi OS with the existing robot wiring, network and GPIO configuration. The C270 uses V4L2. The controller imports RPi.GPIO via the Pi 5 compatible system package. Use a separate checkout from any running dashboard. Only one process should own the camera and motor hardware. The original robot API expects an isolated robot network and has no authentication.

```sh
sudo apt install python3-venv python3-rpi-lgpio
python3 -m venv --system-site-packages .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python threat_analysis.py --export
python threat_analysis.py --check
```

Export installs the weapon detector and converts the official COCO checkpoint to a 320 px NCNN model. If you already have `yolo26n_ncnn_model/` in this directory, update the requirements and run `python threat_analysis.py --download-weapons` instead of exporting again. The analyzer stops if either model is missing or the weapon model fails verification.

### Verify both models on the Pi

`--check` downloads a [public-domain U.S. Army reference photo](https://commons.wikimedia.org/wiki/File:M9-pistolet.jpg) into memory. It warms up both models and tests the photo, a bus scene and a blank frame at 640×480 with JPEG quality 65. It reports the host architecture, object flags and elapsed CPU inference time per sample. Check that all three lines show `passed: true`. These are functional tests. They do not measure field accuracy or camera latency. Export and this test need internet access. Normal inference can run offline.

To test local images without starting the robot API, run `python threat_analysis.py --image path/to/frame.jpg --show`. Use the actual C270 feed to check timing, lighting, distance, occlusion and false alerts before relying on any output.

Run `python run.py` on the Pi for the camera, drive, actuator, watchdog and registration APIs. The supplied scout and camera firmware expect the hub at 10.42.0.1 on port 8080. Set their existing A/B identities and network settings before flashing. In a second terminal in the same checkout run one analyzer at a time.

```sh
. .venv/bin/activate
python threat_analysis.py --source 3tsahur --show
python threat_analysis.py --source larp-a --report blocked-exit
python threat_analysis.py --source larp-b --zone 0.2 0.5 0.8 1 --once
```

Use `--hub http://10.42.0.1:8080` from a separate operator computer. The optional `--show` window uses the default Ultralytics renderer for person, firearm, knife and scissors boxes with confidence scores. Vehicles are counted in JSON. Omit `--show` on a headless Pi. Use Ctrl+C to end a session. The first C270 request may return unavailable during startup. Continuous mode retries. A paused or unavailable one-shot request exits with status 2.

## Reading the JSON lines

- Each line contains one source, a UTC processing timestamp and a scene summary. Frames are processed in memory. Nothing is written to disk by default.
- A possible firearm triggers `possible_firearm` and requests review immediately, even when nobody is visible. Other cues cover knives or scissors, people and vehicles in the same frame, or an occupied watch zone. Objects are never assigned to individuals.
- `observations.object_flags` lists each flagged object's label, confidence and normalized left, top, right and bottom coordinates (`xyxyn`). The default firearm and knife threshold is 0.4. Set `--weapon-conf 0.6` to require a higher score. Scissors use the COCO model's 0.35 threshold. Confidence measures a visual match. Toys, tools, replicas and images of weapons can trigger flags. Real firearms can be missed. Verify against the source video. A flag does not establish possession or intent, and an empty result cannot establish safety.
- `inference_ms` measures processing time for both models, including initialization on the first live sample. Live mode waits another half second after each sample. The analysis is advisory and does not control the robots.
- `--zone` specifies left, top, right and bottom as fractions of the image dimensions. A person or vehicle counts when the bottom center of its box falls inside. Recheck the zone after the camera moves.
- Repeated cues appeared in consecutive processed samples. They reset on a missing frame or motion pause. There is no individual risk score. Demographics, names and criminal records are not inputs.
- Repeat `--report` for current operator observations of smoke, fire, a blocked exit, exposed wiring, a spill or falling debris. These are manual inputs for the duration of the process. Restart without the option to clear a report. They remain separate from visual detections. Run `python threat_analysis.py --help` for the accepted spellings.
- The camera endpoint declines frames during recent drive commands. No inference runs on missing frames. Check `state` before using the observations.

Run `python -m unittest discover -s tests` on a development machine without connected motors. Physical Pi, C270 and LARP operation requires separate bench verification.
