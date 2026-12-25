#!/usr/bin/env bash
set -euo pipefail

APP="linux-monitor-system-updates"
REPO="https://github.com/Tools-Linux/Linux-Monitor-System-Updates.git"
RELEASE_API="https://api.github.com/repos/Tools-Linux/Linux-Monitor-System-Updates/releases/latest"
SOURCE_DIR="/opt/${APP}-src"
APP_DIR="/opt/${APP}"
BIN="/usr/local/bin/${APP}"
SERVICE="/etc/systemd/system/${APP}.service"
TIMER="/etc/systemd/system/${APP}.timer"
CONFIG_DIR="/etc/${APP}"

info() { printf '[OK] %s\n' "$*"; }
fail() { printf '[ERREUR] %s\n' "$*" >&2; exit 1; }

[[ "${EUID}" -eq 0 ]] || fail "Lancez l'installation avec sudo ou en root."
ACTION="${1:-install}"
case "$ACTION" in
  install|update|uninstall) ;;
  -h|--help|help) echo "Usage: sudo bash install.sh [install|update|uninstall]"; exit 0 ;;
  *) fail "Action inconnue : ${ACTION}" ;;
esac

if [[ "$ACTION" == "uninstall" ]]; then
  systemctl disable --now "${APP}.timer" 2>/dev/null || true
  rm -f "$SERVICE" "$TIMER" "$BIN"
  systemctl daemon-reload 2>/dev/null || true
  rm -rf "$APP_DIR" "$SOURCE_DIR" "$CONFIG_DIR"
  info "Module de mises à jour désinstallé."
  exit 0
fi

command -v apt-get >/dev/null 2>&1 || fail "Cette version nécessite Debian/Ubuntu avec apt-get."
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq ca-certificates curl git python3

RELEASE_TAG="$(curl -fsSL -H 'Accept: application/vnd.github+json' "$RELEASE_API" |
  python3 -c 'import json,sys; print(json.load(sys.stdin).get("tag_name", ""))')" ||
  fail "Impossible de récupérer la dernière Release publiée sur GitHub."
[[ "$RELEASE_TAG" =~ ^v?[0-9]+\.[0-9]+\.[0-9]+([+-][0-9A-Za-z.-]+)?$ ]] ||
  fail "La dernière Release GitHub ne possède pas de tag de version valide."

if [[ ! -d "$SOURCE_DIR/.git" ]]; then
  [[ ! -e "$SOURCE_DIR" ]] || fail "Le dossier ${SOURCE_DIR} existe mais ne contient pas le dépôt Git attendu."
  git clone --branch "$RELEASE_TAG" --depth 1 "$REPO" "$SOURCE_DIR"
else
  git -C "$SOURCE_DIR" fetch --tags --force --prune origin
  git -C "$SOURCE_DIR" checkout --force "tags/${RELEASE_TAG}"
fi
[[ -f "${SOURCE_DIR}/update_manager.py" ]] || fail "Sources du module introuvables dans ${SOURCE_DIR}."

mkdir -p "$APP_DIR" "$CONFIG_DIR"
install -m 0755 "${SOURCE_DIR}/update_manager.py" "${APP_DIR}/update_manager.py"
printf '#!/usr/bin/env bash\nexec /usr/bin/python3 "%s/update_manager.py" "$@"\n' "$APP_DIR" > "$BIN"
chmod 0755 "$BIN"
printf '%s\n' "$RELEASE_TAG" > "${APP_DIR}/version.txt"
chmod 0600 "${APP_DIR}/version.txt"
"$BIN" install

info "Linux-Monitor System Updates ${RELEASE_TAG} installé."
info "Les mises à jour sont planifiées chaque jour à 03:00 ; le redémarrage n'a lieu que si le système le demande."
