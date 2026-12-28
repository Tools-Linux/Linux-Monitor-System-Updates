# Linux-Monitor System Updates

> 🇬🇧 **English**: [Read the English documentation (README.md)](README.md)

Module Linux-Monitor pour planifier les mises à jour système et redémarrer uniquement quand Debian/Ubuntu signale qu'un redémarrage est requis.

## Fonctionnalités

- Mises à jour APT quotidiennes ou hebdomadaires, à une heure configurable.
- Minuteur systemd persistant et décalage aléatoire pour éviter les démarrages simultanés.
- Redémarrage automatique activé par défaut uniquement si `/var/run/reboot-required` existe après la mise à jour.
- Lancement manuel des mises à jour depuis le Dashboard, sans redémarrage automatique.
- **Alertes Discord (Webhook)** : notifications après une mise à jour APT (succès, échec ou redémarrage requis), avec webhook dédié optionnel.
- La version installée et proposée par le Dashboard correspond au tag de la dernière Release GitHub publiée.

## Installation

Depuis Linux-Monitor : **Modules → Linux-Monitor System Updates → Installer**.

Installation autonome sur Debian/Ubuntu :

```bash
curl -fsSL https://raw.githubusercontent.com/Tools-Linux/Linux-Monitor-System-Updates/main/install.sh | sudo bash
```

La première installation active la planification quotidienne à 03:00. Les mises à jour utilisent `apt-get upgrade --with-new-pkgs` ; elles n'effectuent pas de mise à niveau de distribution.

## Commandes

```bash
sudo linux-monitor-system-updates status
sudo linux-monitor-system-updates run
sudo linux-monitor-system-updates configure \
  --enabled true --schedule weekly --time 03:00 --reboot-if-required true
```

Les journaux du minuteur sont consultables avec :

```bash
journalctl -u linux-monitor-system-updates.service
```

Le module est prévu pour Debian et Ubuntu avec systemd et APT. La désinstallation supprime sa configuration et ses unités systemd.

## Contribuer

Les contributions sont les bienvenues ! Consultez [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) et [SECURITY.md](SECURITY.md).
---

## Licence

Copyright © 2026 **Tools-Linux**. Distribué sous licence [MIT](LICENSE).
