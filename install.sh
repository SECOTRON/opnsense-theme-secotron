#!/bin/sh
# Build the SECOTRON theme from the opnsense-dark theme and install it.
# Idempotent. Run again after an OPNsense upgrade.
#
# Usage: install.sh [logo]
#   logo: a folder name in logos/, such as "secotron". Without it, your own logos in
#   branding/ are used if that folder exists, otherwise the OPNsense logo.
set -e
here=$(cd "$(dirname "$0")" && pwd)
themes=/usr/local/opnsense/www/themes
logos="$here/branding"

if [ $# -gt 0 ]; then
    case "$1" in
        ""|*[!a-z0-9-]*) echo "invalid logo name" >&2; exit 1 ;;
    esac
    logos="$here/logos/$1"
    [ -d "$logos" ] || { echo "unknown logo: $1. Available: $(ls "$here/logos" | tr '\n' ' ')" >&2; exit 1; }
fi

[ -f "$themes/opnsense-dark/build/css/main.css" ] || { echo "opnsense-dark theme not found, OPNsense 25.1 or newer is needed" >&2; exit 1; }

tmp=$(mktemp -d /tmp/theme_secotron.XXXXXX)
trap 'rm -rf "$tmp"' EXIT

/usr/local/bin/python3 "$here/build_theme.py" "$themes/opnsense-dark" "$tmp/secotron" "$logos"
[ -s "$tmp/secotron/build/css/main.css" ] || { echo "build failed" >&2; exit 1; }
chown -R root:wheel "$tmp/secotron"
chmod -R u=rwX,go=rX "$tmp/secotron"

rm -rf "$themes/secotron"
mv "$tmp/secotron" "$themes/secotron"

echo "OK: SECOTRON theme installed. Select it in System > Settings > General > Theme"
