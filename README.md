# Linux-Monitor System Updates

> 🇫🇷 **Français** : [Lire la documentation en français (README.fr.md)](README.fr.md)

Official **Linux-Monitor** module to schedule system updates and reboot only when Debian/Ubuntu signals that a reboot is required.

## Features

- Daily or weekly APT updates at a configurable time.
- Persistent `systemd` timer with randomized delay to avoid simultaneous runs across servers.
- Automatic reboot enabled by default only if `/var/run/reboot-required` exists after the update.
- Manual update trigger from the Dashboard without automatic reboot.
- **Discord webhook alerts**: notifications after an APT run (success, failure, or reboot required), with an optional dedicated webhook URL.
- Installed and available versions in the Dashboard match the latest published GitHub Release tag.

## Installation

From Linux-Monitor: **Modules → Linux-Monitor System Updates → Install**.

Standalone installation on Debian/Ubuntu:

```bash
curl -fsSL https://raw.githubusercontent.com/Tools-Linux/Linux-Monitor-System-Updates/main/install.sh | sudo bash
```

Initial installation enables daily scheduling at 03:00. Updates use `apt-get upgrade --with-new-pkgs`; they do not perform distribution upgrades.

## Commands

```bash
sudo linux-monitor-system-updates status
sudo linux-monitor-system-updates run
sudo linux-monitor-system-updates configure \
  --enabled true --schedule weekly --time 03:00 --reboot-if-required true
```

Timer logs can be viewed with:

```bash
journalctl -u linux-monitor-system-updates.service
```

This module is designed for Debian and Ubuntu with `systemd` and `APT`. Uninstalling removes its configuration and `systemd` units.

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), and [SECURITY.md](SECURITY.md).
---

## License

Copyright © 2026 **Tools-Linux**. Licensed under the [MIT License](LICENSE).
