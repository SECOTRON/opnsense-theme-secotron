# Security policy

The installer runs as root on a firewall, so security reports are taken seriously.

## Supported versions

Only the current `main` branch is supported.

## Reporting a vulnerability

Please **do not open a public issue**. Email [support@secotron.eu](mailto:support@secotron.eu) with the OPNsense version
and the impact you expect. Do not include your firewall configuration or real credentials.

**Response targets**: acknowledgement within 3 business days, an assessment within 10 business days, and a fix or
mitigation plan for confirmed issues as soon as possible. Please allow time for a fix before you disclose the problem. We
credit you unless you prefer otherwise.

## What matters most

- The installer changes or removes anything outside `/usr/local/opnsense/www/themes/secotron`.
- The theme loads something from another server, or runs a script.
