# STEM Research Academy scene-analysis branch handoff

`threat-analysis` is a separate Raspberry Pi 5 experiment. The [branch README](README.md) documents its headless API, LARP firmware and C270 scene-analysis process. The analyzer reads frames independently from the robot's control API.

The README identifies the current bench checks. Confirm camera behavior, response time and false alerts on the intended hardware before relying on results. The experimental API is intended for an isolated robot network. Keep development tests separate from hardware bench checks.

See the [branch changelog](CHANGELOG.md) for scope and the [main handoff](https://github.com/william-thompsonthe1st/STEM-Research-Academy/blob/main/handoff.md) for the separate [v0.1.0](https://github.com/william-thompsonthe1st/STEM-Research-Academy/releases/tag/v0.1.0) source release.
