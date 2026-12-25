#!/usr/bin/env python3
import argparse
import fcntl
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

APP_DIR = Path("/opt/linux-monitor-system-updates")
CONFIG_PATH = Path("/etc/linux-monitor-system-updates/config.json")
BIN_PATH = Path("/usr/local/bin/linux-monitor-system-updates")
SERVICE_PATH = Path("/etc/systemd/system/linux-monitor-system-updates.service")
TIMER_PATH = Path("/etc/systemd/system/linux-monitor-system-updates.timer")
LOCK_PATH = Path("/run/lock/linux-monitor-system-updates.lock")
REBOOT_REQUIRED = Path("/var/run/reboot-required")
DEFAULT_CONFIG = {
    "enabled": True,
    "schedule": "daily",
    "time": "03:00",
    "rebootIfRequired": True,
}


def validate_config(config):
    if not isinstance(config.get("enabled"), bool):
        raise ValueError("enabled doit être un booléen.")
    if config.get("schedule") not in ("daily", "weekly"):
        raise ValueError("La fréquence doit être daily ou weekly.")
    if not isinstance(config.get("time"), str) or not re.fullmatch(
        r"(?:[01]\d|2[0-3]):[0-5]\d", config["time"]
    ):
        raise ValueError("L'heure doit être au format HH:MM.")
    if not isinstance(config.get("rebootIfRequired"), bool):
        raise ValueError("rebootIfRequired doit être un booléen.")
    return {
        "enabled": config["enabled"],
        "schedule": config["schedule"],
        "time": config["time"],
        "rebootIfRequired": config["rebootIfRequired"],
    }


def load_config(path=CONFIG_PATH):
    if not path.exists():
        return DEFAULT_CONFIG.copy()
    with path.open(encoding="utf-8") as config_file:
        return validate_config(json.load(config_file))


def save_config(config, path=CONFIG_PATH):
    config = validate_config(config)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as temporary:
        json.dump(config, temporary, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    temporary_path.chmod(0o600)
    temporary_path.replace(path)
    return config


def timer_calendar(config):
    hour, minute = config["time"].split(":")
    day = "Mon " if config["schedule"] == "weekly" else ""
    return f"{day}*-*-* {hour}:{minute}:00"


def write_systemd_files(config):
    SERVICE_PATH.write_text(
        "[Unit]\n"
        "Description=Linux-Monitor scheduled system updates\n"
        "After=network-online.target\n"
        "Wants=network-online.target\n\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"ExecStart={BIN_PATH} run --scheduled\n"
        "User=root\n"
        "Group=root\n"
        "UMask=0077\n",
        encoding="utf-8",
    )
    TIMER_PATH.write_text(
        "[Unit]\n"
        "Description=Schedule Linux-Monitor system updates\n\n"
        "[Timer]\n"
        f"OnCalendar={timer_calendar(config)}\n"
        "Persistent=true\n"
        "RandomizedDelaySec=15m\n"
        "Unit=linux-monitor-system-updates.service\n\n"
        "[Install]\n"
        "WantedBy=timers.target\n",
        encoding="utf-8",
    )


def run_systemctl(*args, check=False):
    result = subprocess.run(
        ["systemctl", *args], text=True, capture_output=True, check=False
    )
    if check and result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(message or f"systemctl {' '.join(args)} a échoué.")
    return result


def configure_systemd(config):
    save_config(config)
    write_systemd_files(config)
    run_systemctl("daemon-reload", check=True)
    if config["enabled"]:
        run_systemctl("enable", "--now", "linux-monitor-system-updates.timer", check=True)
    else:
        run_systemctl("disable", "--now", "linux-monitor-system-updates.timer", check=True)


def run_updates(scheduled):
    if os.geteuid() != 0:
        raise RuntimeError("Cette opération doit être exécutée en root.")

    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOCK_PATH.open("w", encoding="utf-8") as lock_file:
        try:
            fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError("Une mise à jour système est déjà en cours.") from error

        environment = os.environ.copy()
        environment["DEBIAN_FRONTEND"] = "noninteractive"
        commands = [
            ["apt-get", "update"],
            [
                "apt-get",
                "upgrade",
                "--with-new-pkgs",
                "-y",
                "-o",
                "Dpkg::Options::=--force-confold",
            ],
        ]
        for command in commands:
            result = subprocess.run(command, env=environment, check=False)
            if result.returncode != 0:
                raise RuntimeError(
                    f"{command[0]} a échoué avec le code {result.returncode}."
                )

        config = load_config()
        if scheduled and config["rebootIfRequired"] and REBOOT_REQUIRED.exists():
            print("Le système demande un redémarrage ; redémarrage planifié.", flush=True)
            run_systemctl("reboot", check=True)
        elif scheduled and REBOOT_REQUIRED.exists():
            print("Redémarrage requis, mais désactivé dans la configuration.", flush=True)
        else:
            print("Mises à jour terminées ; aucun redémarrage requis.", flush=True)


def build_parser():
    parser = argparse.ArgumentParser(description="Gestionnaire Linux-Monitor des mises à jour système.")
    subparsers = parser.add_subparsers(dest="action", required=True)

    subparsers.add_parser("install", help="Initialiser le module et son minuteur.")
    subparsers.add_parser("status", help="Afficher la configuration et l'état du minuteur.")
    subparsers.add_parser("reload", help="Recharger les unités systemd.")

    configure = subparsers.add_parser("configure", help="Configurer la planification.")
    configure.add_argument("--enabled", choices=("true", "false"), required=True)
    configure.add_argument("--schedule", choices=("daily", "weekly"), required=True)
    configure.add_argument("--time", required=True)
    configure.add_argument("--reboot-if-required", choices=("true", "false"), required=True)

    run = subparsers.add_parser("run", help="Lancer les mises à jour APT.")
    run.add_argument("--scheduled", action="store_true")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.action == "install":
            config = load_config()
            configure_systemd(config)
            return 0
        if args.action == "status":
            config = load_config()
            version_file = APP_DIR / "version.txt"
            result = run_systemctl("is-active", "linux-monitor-system-updates.timer")
            print(
                json.dumps(
                    {
                        "config": config,
                        "timerStatus": result.stdout.strip() or "unavailable",
                        "installedVersion": version_file.read_text(encoding="utf-8").strip()
                        if version_file.exists()
                        else None,
                    }
                )
            )
            return 0
        if args.action == "reload":
            configure_systemd(load_config())
            return 0
        if args.action == "configure":
            config = {
                "enabled": args.enabled == "true",
                "schedule": args.schedule,
                "time": args.time,
                "rebootIfRequired": args.reboot_if_required == "true",
            }
            configure_systemd(validate_config(config))
            print(json.dumps(config))
            return 0
        if args.action == "run":
            run_updates(args.scheduled)
            return 0
    except (OSError, json.JSONDecodeError, ValueError, RuntimeError) as error:
        print(f"Erreur : {error}", file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
