# Verified base utility layer

BASE includes every RAW capability plus the following installed tools. FULL inherits this section too. Do not confuse higher-tier additions with what is available in a raw guest.

- Files/archives: file, zip, zstd (in addition to raw tar/unzip/xz/bzip2). Use file --mime-type for a first content check, not a trust/security guarantee.
- Builds: pkg-config, CMake, Ninja, Python3 development headers, libffi/zlib headers; inherited gcc/g++/Make/libssl-dev remain. Don't assume every project's dependencies or language version are installed.
- Network: ip/ss from iproute2 and nc from netcat-openbsd. DNS/OpenSSL/lsof/rsync were already in RAW. Probe only authorized endpoints; proxy/TCP/namespace restrictions still apply.
- VCS: git-lfs. gh already exists; presence of either is NOT an authenticated host account and does not authorize new credential mounts/logins.
- Linters/formatters: shellcheck, shfmt3.12.0 and standalone Ruff0.17.3. Prefer project-pinned test/format versions where configured; global pytest/prettier are not assumed.
- Structured data: **Mike Farah yq4.54.1**, NOT Debian's Python jq wrapper; Miller/mlr6.16 for CSV/TSV/JSON streaming/stats. yq -o=json bridges YAML to jq. This is not a full office/PDF parser.
- Helpers: gawk (awk alternative may now point to it), envsubst, moreutils sponge/ts/chronic, tmux, /usr/bin/time and universal-ctags. The installed moreutils parallel is NOT GNU parallel; prefer bounded xargs -P/Make rather than assume GNU flags.

Safe per-image defaults: PAGER/GIT_PAGER=cat, GIT_TERMINAL_PROMPT=0, GH_PROMPT_DISABLED=1, Python unbuffered, pip noninteractive/no version check, npm no fund/update notifications, C.UTF-8. CI/TERM/NO_COLOR/editor identity are NOT forced globally; interactive Pi/Claude remain normal. Use task-specific noninteractive/limited output flags.

sponge isn't a backup/transaction: upstream failure can still destroy output; validate and use temporary output/atomic replacement with appropriate pipefail. Don't set EDITOR=true or fabricate Git authorship to force Git actions through.

Use tmux/Compose for task-owned guest-session dev services when useful; bound/capture logs and stop them when done. They DO NOT survive guest removal. Base does not include full document/media/OCR tooling; see FULL guidance only when selected. No LibreOffice/browser/cloud SDK/TeX/speech models are implied.
