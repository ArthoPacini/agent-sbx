# Verified raw runtime capabilities

Available: bash/core utilities, `rg`, `fd`, git/gh, jq/sqlite3, curl/wget/OpenSSL, DNS/rsync/lsof, tar/unzip, Python/uv, Node/npm/corepack, Go/JDK, gcc/g++/Make. Raw inherits these upstream tools; it is not a minimal OS. CLI presence does not imply account authentication.

Docker and Compose run on a private engine. `docker run --rm hello-world` works; nested project bind/read/write as agent UID was tested. Only bind authorized project paths, avoid root-owned outputs and bound logs/workers. Containers, tmux and Compose services disappear with this guest.

Check `command -v`/`--help` rather than assume optional tools or versions (raw coreutils is uutils). Read `/home/agent/.local/share/pisb/reference/tools-raw.md` only for detailed inventory/recipes; later tier sections add capabilities.
