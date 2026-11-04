# pi-tools flavour

This is Pi with the basic command-line toolset, based on Docker's official Pi image. The image does not add document conversion, OCR, semantic search, custom Pi extensions or CommandCode integration.

## Expected tools

- Source control and search: `git`, `rg`, `fd` / `fdfind`, `tree`.
- Data and archives: `jq`, `sqlite3`, `unzip`.
- Network clients: `curl`, `wget`, trusted CA certificates.
- Shell and editors: `bash`, `less`, `nano`, `vim` (vim-tiny). Prefer non-interactive editing even though editors are available.
- Python: `python3`, virtual-environment support, and inherited `uv`.
- Inherited development/runtime tools: Node.js, npm, Pi, Docker and Docker Compose.

Use these tools rather than rebuilding their basic functionality in ad-hoc scripts. Use `python3` explicitly; this flavour does not introduce a `pip` wrapper or promise a `python` alias.

## Pi behaviour

- Use the selected model normally. OpenRouter is supported through the host-managed `openrouter` service and `OPENROUTER_API_KEY` placeholder; no real key belongs inside Pi settings.
- Choose another model through Pi's model picker or CLI arguments when requested. This flavour does not force a model, thinking level or extensions.
- Default sessions and settings are guest-local under `/home/agent/.pi/agent`; they do not survive sandbox removal. Do not silently relocate them into the shared project.
- Follow both the shared environment guidance and the project's own instructions. This file describes the flavour, not the user's project.
