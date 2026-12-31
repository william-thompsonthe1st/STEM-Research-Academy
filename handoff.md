# STEM Research Academy handoff

## Main branch and release

`main` is the reference for the 3TSAHUR Raspberry Pi dashboard, two LARP scouts and their cameras. Start with the [README](README.md) and [setup guide](docs/SETUP.md). Use the [vision guide](docs/VISION_SETUP.md) for optional local vision and the [wiring guide](docs/WIRING.md) for hardware setup.

The [v0.1.0 release draft](https://github.com/william-thompsonthe1st/STEM-Research-Academy/releases/edit/untagged-52de573ec74eb1165d2f) describes the initial source snapshot. Publication is pending. See [the changelog](CHANGELOG.md) for the release scope.

## Other branches

| Branch | Purpose |
| --- | --- |
| [`concepts`](https://github.com/william-thompsonthe1st/STEM-Research-Academy/tree/concepts) | Mechanical design archive with alternate 3T Sahur and Zippy concepts, drawings, and bills of materials. |
| [`merge`](https://github.com/william-thompsonthe1st/STEM-Research-Academy/tree/merge) | Integration branch with legacy vision launcher compatibility and its own CAD snapshots. |
| [`threat-analysis`](https://github.com/william-thompsonthe1st/STEM-Research-Academy/tree/threat-analysis) | Separate Raspberry Pi 5 headless API and local scene-analysis experiment. |

## Verification

Run `python -m unittest discover -s tests -v` for software changes. The [simulation record](docs/SIMULATION_RESULTS.md) documents an earlier Python test run and Arduino compile checks. Use the README's first-boot checklist to validate the hub, each scout, and each camera with the intended hardware.
