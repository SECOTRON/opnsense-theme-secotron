# SECOTRON theme for OPNsense

A dark navy theme for the OPNsense web interface, with glass panels, rounded
corners, the Inter font and a matching login page. It also gives the Zenarmor
pages dark colours.

![Firewall rules with sample data](docs/rules.png)

| Dashboard | Login page |
|---|---|
| ![Dashboard widgets with sample data](docs/dashboard.png) | ![Login page](docs/login.png) |

The theme is built on your firewall from `opnsense-dark`, which comes with OPNsense:
the script recolours it and adds `secotron.css`. No plugin is needed, and this
repository holds no OPNsense theme files.

Made for OPNsense 26.7 (`opnsense-dark` exists since 25.1) and viewed in Microsoft Edge. Safari gets simpler chart
colours. Firefox is untested.

## Install

1. Download the source code of the [latest release](https://github.com/thomasgeens/opnsense-theme-secotron/releases/latest)
   and copy the folder to the firewall, for example to `/root/opnsense-theme-secotron`.
2. Run as root:

   ```sh
   sh /root/opnsense-theme-secotron/install.sh
   ```

3. Select `secotron` in System > Settings > General > Theme.

Run the installer again after an OPNsense upgrade, then reload the page
without cache. If something looks wrong, select
`opnsense-dark` for the time being.

The installer only replaces `/usr/local/opnsense/www/themes/secotron`. It does not
change any OPNsense file.

## Choose a logo

The theme shows the original OPNsense logo from your firewall. For the SECOTRON lion,
add its name:

```sh
sh /root/opnsense-theme-secotron/install.sh secotron
```

Use the same command after an upgrade, otherwise you get the OPNsense logo again.

## Use your own logo

Create a folder `branding/` next to `install.sh` with one or more of these files
and run the installer again. Git ignores the folder.

| File | Used for |
|---|---|
| `default-logo.png` | Logo in the menu bar and on the login page |
| `icon-logo.svg` | Square logo for the collapsed menu |
| `favicon.png` | Browser tab, 64 x 64 px |
| `branding.css` | Extra style rules, added at the end |

## Good to know

- Green and red are unchanged, because they carry a meaning.
- Some dashboard widgets draw in a hard-coded orange. Filters in
  `images/charts.svg` turn it blue. Only use filters there that work pixel by pixel:
  the browser runs them again for every frame, so blur or glow is costly.
- Zenarmor uses its light mode for themes it does not know, so `secotron.css` gives
  that mode dark colours. A Zenarmor update can undo this. Filtering is not affected.

## Remove

Select another theme first, then run as root:

```sh
rm -rf /usr/local/opnsense/www/themes/secotron
```

## Development

`make check` runs the linters and tests the build with the real `opnsense-dark` theme. See
[CONTRIBUTING.md](CONTRIBUTING.md). Report security problems as described in [SECURITY.md](SECURITY.md).

## Licence

- Code and stylesheet: BSD 2-Clause, see `LICENSE`.
- Inter font: SIL Open Font License 1.1, see `fonts/OFL.txt`.
- [opnsense-dark](https://github.com/opnsense/core/tree/master/src/opnsense/www/themes/opnsense-dark),
  the base for this theme: BSD 2-Clause, part of OPNsense. Not included.
- The SECOTRON name and lion logo are not covered by these licences, see
  `logos/secotron/LICENSE`.

OPNsense is a registered trademark of Deciso B.V. Its logo is not changed and
only appears in the screenshots here. This is not an official OPNsense or Zenarmor project.
