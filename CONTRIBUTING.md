# Contributing

Thank you for helping improve the project. Documentation, reproducible bug reports, accessibility improvements, tests, and code changes are welcome. Please follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Report a problem

For ordinary bugs, open a GitHub issue and include the affected branch or commit, expected and actual behavior, steps to reproduce, relevant board and software versions, and sanitized logs. Do not include passwords, tokens, Wi-Fi credentials, private camera footage, or sensitive network details. Report security vulnerabilities using [SECURITY.md](SECURITY.md).

## Submit changes

1. Fork the repository and create a branch from the branch you intend to improve.
2. Keep changes focused and explain the problem, proposed behavior, and any compatibility implications.
3. Update setup documentation and tests when the behavior changes. Run the applicable checks described in the [README](README.md), including `python -m unittest discover -s tests -v` for Python changes.
4. Open a pull request identifying its target branch. Describe what was tested, including whether tests used simulated components or actual hardware. Include board profile and library versions for firmware changes.
5. Respond to review feedback and disclose third-party material and its license.

Only submit material you have the right to contribute. By submitting a contribution for inclusion, you agree that your contribution may be distributed under the repository's [MIT License](LICENSE), unless separately agreed. Third-party dependencies and assets may have their own licenses.

## Robot safety

Test changes with wheels clear of the ground and a readily accessible physical power disconnect. Preserve manual stop, command expiration, and watchdog behavior; describe any physical hardware validation and limitations in the pull request.
