# Pi extensions and plugins

This project does **not** yet have a host-side add-on manager or a launcher toggle
list. What exists is Pi's own package system, working inside the disposable guest.
CommandCode is bundled and enabled by default; everything else is optional.

## Bundled by default

The pinned CommandCode provider is installed in the image and declared as a guest
default package, so it loads for:

- bare `pi` inside the guest
- the normal launcher entrypoint
- Paseo's Pi sessions and its provider catalog probe

```json
{"transport":"sse","packages":["/opt/pi-commandcode"]}
```

You should not need `pi install` for CommandCode. Its commands
(`/commandcode-status`, `/commandcode-refresh`, `/commandcode-quota`) load without
extra setup.

**Models require a credential.** The extension registers its models only when
`COMMAND_CODE_API_KEY` is present (or a saved Pi/OAuth login exists). Without it,
the catalog is fetched and cached but `pi --list-models` says "No models
available." That is authentication, not a missing or wrong extension. Store the
key on the host with `pisb auth`; the guest entrypoint also prints a warning when
the variable is absent.

Package provenance is `patlux/pi-commandcode-provider`. The image pins **0.7.3**
(the audited version); npm's current release is 0.8.0, which requires Provider API
entitlement and drops the old fallback transport. Upgrading is a deliberate,
separate change requiring a new audit, lock update, image build, and live test.

## Where packages can live

| Scope | Location | Lifetime | Needs trust? |
| --- | --- | --- | --- |
| Bundled | `/opt/pi-commandcode` in the image | Every guest | No |
| Project | `<project>/.pi/settings.json` | Persists with the project | Yes |
| User (guest) | `~/.pi/agent/settings.json` in the guest | Lost with the guest | No |

A project package declaration is a normal project file. It is not copied to the
host automatically, but it already lives on the host because the project is
shared.

## Add a plugin to one project

Inside a running Pi session, in the project directory:

```text
/login                     # only if the provider needs host credentials; usually not needed
```

Then from the guest shell (or ask Pi to run it):

```sh
pi install --local --approve npm:@scope/pi-package@1.2.3
pi install --local --approve git:github.com/user/repo@v1
pi install --local --approve ./vendor/local-package
pi list
```

`--local` writes `<project>/.pi/settings.json`; `--approve` is required because
modifying project config is trust-gated. Pin npm versions and git refs. To
remove:

```sh
pi remove --local --approve npm:@scope/pi-package
```

Use `--global`/no `--local` only for a throwaway guest-scope install; it
disappears when the disposable guest is removed.

## Try one for a single invocation

```sh
pi -e npm:@scope/pi-package@1.2.3
```

Nothing is saved. Useful for evaluating a package before declaring it.

## Trust and review

Extensions and packages execute arbitrary code with the guest's permissions.
Review the source and pin versions. Project packages load only after project
trust; in terminal mode Pi asks, and Paseo mode passes `--approve` only when you
chose **allow** for project `.pi` at setup. Otherwise Paseo runs `--no-approve`
and project packages are skipped.

This trust choice is per launch; it is not persisted over your defaults.

## Current limits

- Declared npm/git packages are fetched by Pi when a **new** guest starts, so a
  fresh launch may download them again. The image cache does not cache Pi
  packages.
- There is no host-side `pisb addons add/list/remove` yet, no checkbox list in
  `pisbl`, and no pinned package layer baked into the tier images. Those remain
  planned work; nothing installs silently.
- Do not install into host `~/.pi`. Never mount host agent configuration.
- Plugin state, npm caches, and guest user settings are disposable by design.

## Verify what loaded

```sh
pi list                     # declared packages
pi --mode rpc --no-session  # send {"type":"get_commands"} to list /commands
```

A local probe in the current BASE image confirmed the bundled CommandCode
commands and a project-local test command appear, and that the test command is
gone after `pi remove --local --approve`. No real provider request was made.
