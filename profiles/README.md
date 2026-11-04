# Optional instruction profiles — proposed, NOT selectable yet

The user approved profiles/<name>/AGENTS.md for selectable plain-Markdown profiles. No launcher option/menu step is implemented yet. Before wiring it, product packaging/path separation is proposed in ../PRODUCT.md: shipped examples in source/assets, personal profiles in XDG_CONFIG_HOME/pisb/profiles/<name>/AGENTS.md. The logical folder convention stays the same; don't hardcode another clone path.

Suggested future layout:

```text
profiles/
  coding/AGENTS.md
  review/AGENTS.md
  documents/AGENTS.md
  my-custom-profile/AGENTS.md
```

One plain UTF-8 AGENTS.md per profile directory, used as text for BOTH Pi and native Claude (Claude still receives a rendered CLAUDE.md). Folder name is the stable ID; first heading can supply the menu title. Only the selected file would be copied/rendered, never the whole directory or host agent config. Do not put credentials, executable hooks or dynamic secret commands here.

Proposed launch composition:

1. Mandatory short environment/credential/workspace rules.
2. Selected raw/base/full capability summaries.
3. Agent-specific facts.
4. Optional selected behaviour/style profile (or Environment only / default).
5. Existing project's own instructions remain untouched and normally discovered.

Profile text can specify workflow, tone, review depth or domain conventions. It does NOT replace environment facts or disable host launcher/proxy/filesystem checks. Markdown instructions themselves are not a security enforcement boundary; conflicts still need review.

Proposed later picker: Tier -> Agent/provider -> Instruction profile -> Cached/update image (four small steps). Existing direct shortcuts would use Environment only unless a profile is explicitly selected. Before implementing, agree whether this folder/file format and extra step feel right.

Future loader should list regular Markdown files only, validate IDs/UTF-8/size and reject escaping symlinks; never scan arbitrary host auth/config directories or execute profile content. No pre-made behavioural defaults are silently enabled in this phase.
