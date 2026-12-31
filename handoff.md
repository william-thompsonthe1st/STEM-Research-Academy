# STEM Research Academy merge branch handoff

`merge` retains a separate integration history for the research prototype, including compatibility with the legacy vision launcher. The [branch README](README.md) points standard installation at [`main`](https://github.com/william-thompsonthe1st/STEM-Research-Academy/tree/main). The published [v0.1.0](https://github.com/william-thompsonthe1st/STEM-Research-Academy/releases/tag/v0.1.0) source release was tagged from `main`.

Review the [comparison with `main`](https://github.com/william-thompsonthe1st/STEM-Research-Academy/compare/main...merge), the [vision installer](installer/install-vision.sh) and the [vision setup guide](docs/VISION_SETUP.md) before porting changes. Verify the core dashboard starts independently of optional vision and check the legacy launcher path on the branch that uses it. Review the relevant STEP/DWG files as a pair before replacing a CAD snapshot.

See [the branch changelog](CHANGELOG.md) for the integration history.
