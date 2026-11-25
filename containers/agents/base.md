# BASE image tools

Debian slim with Node.js 26, npm 12.2.2, Pi 1.5.2 and native Claude Code 2.1.325.

- bash, coreutils, find, grep, sed, awk: standard shell and file operations.
- git: version control; gh: GitHub CLI with read-only token support; jq: JSON; rg/fd: search; file: type inspection.
- curl and CA certificates: HTTPS; zip/unzip/tar: archives.
- python3 and python3-venv: project-local Python environments.
- ps: process inspection.

No Docker access, document/OCR/browser stack, cloud SDKs or speech models are included.
