# Contributing

Thank you for helping. For a larger change, open an issue first, so that we can agree on the approach.

## Working on the theme

You need Python 3, Git, [shellcheck](https://www.shellcheck.net/) and [uv](https://docs.astral.sh/uv/). A firewall is
only needed to look at the result.

| Command | What it does |
| --- | --- |
| `make check` | Linters and tests |
| `make build` | Builds the theme into `out/` |
| `make visual` | Screenshots of the sample pages in `tests/visual/pages/`, in `out/visual/` |
| `make vm` | Runs `install.sh` in a real OPNsense (QEMU) and opens its pages, in `out/vm/` |

The tests download `opnsense-dark` from OPNsense and run the real build and installer with it.
`make test OPNSENSE_REF=master` tests against the next OPNsense version.

`make visual` needs the browsers once: `uvx playwright@1.66.1 install chromium firefox webkit`. Add `BEFORE=<theme>` to
compare with another build. Every pull request gets such a comparison with `main` in the **Screenshots** checks. WebKit
is the engine of Safari.

| File | Content |
| --- | --- |
| `build_theme.py` | Recolours the stylesheets of `opnsense-dark` |
| `secotron.css` | Our own rules, added at the end of `main.css` |
| `images/charts.svg` | Filters for charts with fixed colours |
| `install.sh` | Builds and installs on the firewall |

- Green, red and amber carry a meaning. Do not change them.
- Dashboard filters run for every frame, so they must work pixel by pixel: no blur or glow.
- Do not add OPNsense files or an altered OPNsense logo.
- Screenshots must not show real addresses, host names or user names.

If you used AI tools, say which ones in the pull request.

## New OPNsense versions

`.opnsense-version` holds the OPNsense version that the tests use. Every day the workflow `opnsense.yml` looks for a newer
one, release candidates included:

| `opnsense-dark` in the new version | Result |
| --- | --- |
| Did not change | Nothing |
| Changed, build and tests pass | A pull request with the changes, new colours that the build keeps, and screenshots |
| Changed, build or tests fail | An issue with the log |

The check **Real OPNsense** installs the theme in the official image of OPNsense 26.7, in a virtual machine on the GitHub
runner, and opens twelve pages in three browsers. The image only exists for major versions: after a new one, change
`IMAGE` and `SHA256` in `tests/vm/vm.py`.

These pages do not cover all of OPNsense. Plugins and pages with their own colours need a look on a firewall.

## Commits and releases

Every commit follows [Conventional Commits](https://www.conventionalcommits.org/): `type(scope): description`. Pull
requests are rebased or squashed, so each commit must make sense by itself.

[release-please](https://github.com/googleapis/release-please) derives the version from the commits:

| Commit | Before 1.0 | From 1.0 |
| --- | --- | --- |
| `fix`, `perf`, `revert`, `refactor`, `chore` | patch | patch |
| `feat` | minor | minor |
| `!` or `BREAKING CHANGE` | minor | major |
| `docs`, `ci`, `test`, `build` | no release | no release |

To release, merge the open release pull request. That creates the tag and the GitHub release.

The release workflow uses short-lived tokens of the GitHub App SECOTRON Release, with read and write access to contents,
issues and pull requests. The app trusts the workflow itself (workload federation, a GitHub public preview), so no
private key is stored. The repository variable `RELEASE_APP_CLIENT_ID` holds its client ID. The app has one
federation policy per workflow, for branch `main` and the environment `release-app`. Change the policies together with
the workflows, because a run that matches no policy fails:

| Workflow file | Events |
| --- | --- |
| `.github/workflows/release.yml` | `push` |
| `.github/workflows/opnsense.yml` | `schedule`, `workflow_dispatch` |
