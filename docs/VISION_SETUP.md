# 3TSahur person detection on Raspberry Pi 5

Use the Logitech C270 through the existing dashboard. Its V4L2 capture worker supplies the latest JPEG to vision. The model never opens a second camera. Press **C** on the 3TSahur tab to start or stop detection. Vision starts off, runs on one camera at a time and pauses while driving.

## Runtime and installation

Use 64-bit Raspberry Pi OS, Python 3 with venv, the working base dashboard with OpenCV and GPIO, and at least 3 GB free for setup. The [optional requirements](../installer/requirements-vision.txt) install Ultralytics with its PyTorch dependencies and NCNN. The first installation needs internet for packages, official weights and the PNNX converter. Keep the installation for offline use.

The [Ultralytics Pi guide](https://docs.ultralytics.com/guides/raspberry-pi/) covers YOLO26n with NCNN on Pi 5. The [C270](https://www.logitech.com/en-us/shop/p/c270-hd-webcam) supports up to 720p. Start with the dashboard's balanced 640×480 profile at 10 FPS. The separate detector uses 320 px input, a 0.20 threshold, a 0.50 s delay between cycles, batch 1 and two requested CPU threads. Camera FPS and completed detections per second differ.

### Install the branch

The base installer replaces the deployed application, configures the robot services and may reboot. Back up local changes first. On a stationary robot with motor power disconnected, run the following as the normal Pi user from a separate checkout. Skip this step if the deployed application already contains this branch.

```bash
git clone --single-branch --branch vision/sahur-yolo26n-rescue https://github.com/william-thompsonthe1st/STEM-Research-Academy.git ~/sahur-vision-src
cd ~/sahur-vision-src
STEM_REPO_BRANCH=vision/sahur-yolo26n-rescue bash installer/install.sh
```

Once the dashboard is running, confirm the C270 streams, then install vision on the Pi.

```bash
cd ~/STEMResearchAcademy
bash installer/install-vision.sh
curl -fsS http://127.0.0.1:8080/healthz
```

The installer exports official `yolo26n.pt` to NCNN and tests the export before changing the service configuration. The dashboard worker must detect people on a reference JPEG and return zero people on a blank JPEG. The installer checks dashboard health after restart and restores the previous configuration on failure. The runtime, export and `deployment-manifest.txt` are under `~/.local/share/stem-research-academy/vision/yolo26n/`. The previous YOLO11 environment stays separate.

### Check the actual robot

1. Confirm the C270 in `v4l2-ctl --list-devices` and verify a live dashboard picture. Leave motor power disconnected for the camera checks.
2. Press **C** on 3TSahur. Compare boxes with a volunteer in the left, center and right thirds of the frame. Include a clear view, partial occlusion and an empty scene. Check alignment near the edges and repeat under the expected lighting.
3. With the volunteer visible after warmup, run `python3 tools/check_sahur.py` from the deployed project. It reads the board and camera names and checks five distinct dashboard results without opening another camera or commanding motion. Confirm the camera model manually if V4L2 reports a generic USB name. Inspect `curl -fsS http://127.0.0.1:8080/api/vision/3tsahur` for frame dimensions and labels. Disconnect the webcam and verify stale boxes clear. Reconnect and confirm recovery. Toggle off and confirm the overlay clears.
4. Follow the project's raised-wheel control and watchdog checks. Verify vision pauses during motion, resumes after stopping and does not interfere with stop controls. Disable vision on lag, overheating or unstable power. No bench test on another machine establishes field readiness.

## Reading the labels

**P1**, **P2** and so on are numbered left to right in each processed frame. Numbers can change between frames. Position is relative to the full camera frame. The percentage is the detector score for a person. **Edge** means the box touches the frame boundary.

The next line estimates dominant colors in the upper and lower center of the box. A small, wide, vertically cropped or mixed-color region may display **unknown**. Background, lighting, uniforms, posture and occlusion can distort these estimates. The system does not infer demographics, identity, injuries or urgency. Verify each observation against the live picture. A missed detection cannot clear an area.

By default the detector requests COCO class 0 only. To add bag context, set `VISION_BAG_CONTEXT=1` in `/etc/stem-research-academy/config.env` and restart the dashboard while stationary. This requests backpack, handbag and suitcase candidates in the same pass. A bag center inside exactly one person's box yields a **Near** label. No bag boxes are published and proximity does not establish ownership. Set the value to 0 to restore strict class filtering.

## Document a person's reported details

When a person is detected, choose **Report** on that camera. This sends stop commands to all three robots. The dialog uses a frozen set of detection results and a UTC result timestamp. Select the person by frame number, position and clothing colors. Confirm the match before entering anything. The number can refer to someone else in a later frame.

Enter gender, ethnicity, age or age range, preferred language and other details only when provided. Each entry needs its own source. Leave unavailable fields blank. They export with a null value and an unknown source. The model makes no demographic predictions.

**Download JSON** saves only the selected person to the browser's download location. The file separates reported demographics from camera estimates and contains no picture. Treat the file as sensitive. Use your organization's approved storage and retention procedures. No report data is sent to the Pi, shared timeline or browser storage.

You can switch people within the frozen result. Drafts stay separate until **Close & clear** discards them all. Download each report you need before closing. While the dialog is open, typing and gamepad motion are blocked from driving. **Esc** still sends a stop to all robots. Return the gamepad to neutral before resuming.

## Reproduce the person-only annotations

On a workstation, use the [Ultralytics COCO 2017 detection labels](https://github.com/ultralytics/assets/releases/download/v0.0.0/coco2017labels.zip). This tool expects YOLO text annotations, not native COCO JSON.

```bash
python tools/filter_coco_people.py coco2017labels.zip coco2017-person.zip
```

Extract into a fresh directory. Put the corresponding COCO images under `images/train2017` and `images/val2017` next to `labels/` and `people.yaml`. The archive keeps background examples as empty files and includes no images. The source yielded 257,252 person boxes in 64,115 training images and 10,777 in 2,693 validation images. No training is needed for this branch. The exported weights retain COCO classes and the dashboard filters the outputs.
