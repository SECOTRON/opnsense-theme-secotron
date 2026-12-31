# Contributing

Thank you for helping. For a larger change, open an issue first, so that we can agree on the approach.

## Working on the theme

You need Python 3, Git, [shellcheck](https://www.shellcheck.net/) and [uv](https://docs.astral.sh/uv/). A firewall is
only needed to look at the result.

| Command | What it does |
| --- | --- |
| `make check` | Linters and tests |
| `make build` | Builds the theme into `out/` |

The tests download `opnsense-dark` from OPNsense and run the real build and installer with it.
`make test OPNSENSE_REF=master` tests against the next OPNsense version.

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

The release workflow uses short-lived tokens of a GitHub App that is installed on this repository only, with read and
write access to contents, issues and pull requests. The app trusts the workflow itself (workload federation, a GitHub
public preview), so no private key is stored. The repository variable `RELEASE_APP_CLIENT_ID` holds its client ID. The
federation policy of the app names `.github/workflows/release.yml`, the event `push`, branch `main` and the environment
`release-app`. Change the policy together with any of these, because a run that matches no policy fails.
