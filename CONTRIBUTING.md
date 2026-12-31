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

## Commits

Every commit follows [Conventional Commits](https://www.conventionalcommits.org/): `type(scope): description`. Pull
requests are rebased or squashed, so each commit must make sense by itself.
