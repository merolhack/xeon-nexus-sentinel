#!/usr/bin/env bash
set -Eeuo pipefail

APPLY=0
PHONE_IP=''
SSH_USER=''
CONFIRM_FIREWALL_LOCKDOWN=0

usage() {
    cat <<'EOF'
Uso:
  setup-remote-admin-almalinux.sh [--check-only]
  setup-remote-admin-almalinux.sh --apply --phone-ip 100.x.x.x --ssh-user CUENTA --confirm-firewall-lockdown

Sin --apply solo audita y crea un log. No instala paquetes ni ejecuta tailscale up.
EOF
}

while (($#)); do
    case "$1" in
        --apply)
            APPLY=1
            shift
            ;;
        --check-only)
            APPLY=0
            shift
            ;;
        --phone-ip)
            (($# >= 2)) || { usage >&2; exit 2; }
            PHONE_IP=$2
            shift 2
            ;;
        --phone-ip=*)
            PHONE_IP=${1#*=}
            shift
            ;;
        --ssh-user)
            (($# >= 2)) || { usage >&2; exit 2; }
            SSH_USER=$2
            shift 2
            ;;
        --ssh-user=*)
            SSH_USER=${1#*=}
            shift
            ;;
        --confirm-firewall-lockdown)
            CONFIRM_FIREWALL_LOCKDOWN=1
            shift
            ;;
        --help|-h)
            usage
            exit 0
            ;;
        *)
            printf 'Opción desconocida: %s\n' "$1" >&2
            usage >&2
            exit 2
            ;;
    esac
done

umask 077
if [[ ${EUID:-$(id -u)} -eq 0 ]]; then
    LOG_DIR='/var/log/xeon-sentinel'
else
    LOG_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/xeon-sentinel/logs"
fi
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/remote-admin-almalinux-$(date '+%Y%m%d-%H%M%S').log"
: > "$LOG_FILE"

COUNT_PASS=0
COUNT_WARN=0
COUNT_FAIL=0
EXIT_CODE=0
SUPPORTED_OS=0

log() {
    local level=$1
    shift
    local line
    line="[$(date '+%Y-%m-%d %H:%M:%S')] [$level] $*"
    printf '%s\n' "$line" | tee -a "$LOG_FILE"
}

record() {
    local status=$1
    shift
    case "$status" in
        PASS) COUNT_PASS=$((COUNT_PASS + 1)) ;;
        WARN) COUNT_WARN=$((COUNT_WARN + 1)) ;;
        FAIL) COUNT_FAIL=$((COUNT_FAIL + 1)); EXIT_CODE=1 ;;
        INFO) ;;
    esac
    log "$status" "$*"
}

finish() {
    local command_status=$1
    trap - EXIT
    if ((command_status != 0)); then
        EXIT_CODE=1
    fi
    log INFO "Resumen: PASS=$COUNT_PASS WARN=$COUNT_WARN FAIL=$COUNT_FAIL; código de salida=$EXIT_CODE."
    log INFO "Log guardado en $LOG_FILE"
    exit "$EXIT_CODE"
}
trap 'finish $?' EXIT

valid_tailscale_ipv4() {
    local address=$1
    local a b c d octet value
    [[ $address =~ ^[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}$ ]] || return 1
    IFS='.' read -r a b c d <<< "$address"
    for octet in "$a" "$b" "$c" "$d"; do
        value=$((10#$octet))
        ((value <= 255)) || return 1
    done
    ((10#$a == 100 && 10#$b >= 64 && 10#$b <= 127))
}

run_bounded() {
    local seconds=$1
    shift
    timeout "${seconds}s" "$@"
}

log INFO 'Inicio de auditoría de acceso remoto AlmaLinux.'
if ((APPLY)); then
    log INFO 'Modo APPLY: se configurarán servicios y firewall en el servidor.'
else
    log INFO 'Modo CHECK-ONLY: no se modificarán servicios ni firewall.'
fi

if [[ -r /etc/os-release ]]; then
    . /etc/os-release
    if [[ ${ID:-} == 'almalinux' && ${VERSION_ID:-} == 9* ]]; then
        SUPPORTED_OS=1
        record PASS 'Sistema operativo: AlmaLinux 9.'
    else
        record WARN "Sistema operativo distinto de AlmaLinux 9: ${PRETTY_NAME:-desconocido}."
        if ((APPLY)); then
            record FAIL 'APPLY solo está permitido en AlmaLinux 9.'
            exit 1
        fi
    fi
else
    record WARN 'No se pudo leer /etc/os-release.'
fi

if command -v tailscale >/dev/null 2>&1; then
    record PASS 'Cliente Tailscale instalado.'
    if systemctl is-active --quiet tailscaled; then
        tail_ip=$(run_bounded 5 tailscale ip -4 2>/dev/null | head -n 1 || true)
        if [[ -n $tail_ip ]]; then
            record PASS "tailscaled activo; IP local: $tail_ip."
        else
            record WARN 'tailscaled está activo, pero no se obtuvo una IP Tailscale; autentica el nodo desde su consola.'
        fi
    else
        record WARN 'El servicio tailscaled no está activo.'
    fi
else
    record WARN 'Tailscale no está instalado. Instálalo desde la fuente oficial y autentica el nodo antes de aplicar cambios.'
fi

if command -v sshd >/dev/null 2>&1; then
    if run_bounded 5 sshd -t >/dev/null 2>&1; then
        record PASS 'OpenSSH instalado; sshd -t validó la configuración.'
    elif ((SUPPORTED_OS)); then
        record FAIL 'sshd -t falló o excedió 5 segundos.'
    else
        record WARN 'sshd -t no puede validar esta distribución no compatible.'
    fi
else
    record WARN 'OpenSSH Server no está instalado; este script no descarga paquetes.'
fi

if systemctl is-active --quiet sshd; then
    record PASS 'Servicio sshd activo.'
else
    record WARN 'Servicio sshd inactivo.'
fi

if command -v ss >/dev/null 2>&1 && run_bounded 5 ss -lntH '( sport = :22 )' | grep -q .; then
    record PASS 'El puerto TCP/22 está escuchando localmente.'
else
    record WARN 'No se detectó un socket TCP/22 escuchando.'
fi

if command -v sshd >/dev/null 2>&1; then
    ssh_security=$(run_bounded 5 sshd -T 2>/dev/null | awk '$1 == "permitrootlogin" || $1 == "passwordauthentication" {print $1 "=" $2}' || true)
    if [[ -z $ssh_security ]]; then
        record WARN 'No se pudieron leer los parámetros efectivos de autenticación SSH.'
    elif grep -q 'permitrootlogin yes' <<< "$ssh_security" || grep -q 'passwordauthentication yes' <<< "$ssh_security"; then
        record WARN 'La configuración efectiva permite root o contraseñas; usa una cuenta no-root y revisa autenticación por clave antes del viaje.'
    else
        record PASS 'La configuración efectiva no reporta acceso root o contraseñas habilitado.'
    fi
fi

if command -v firewall-cmd >/dev/null 2>&1 && firewall-cmd --state >/dev/null 2>&1; then
    record PASS 'firewalld está activo.'
    tailscale_interface=''
    if command -v ip >/dev/null 2>&1; then
        tailscale_interface=$(ip -o link show | awk -F': ' '$2 ~ /^tailscale[0-9]*$/ {print $2; exit}')
    fi
    firewall_zone=''
    if [[ -n $tailscale_interface ]]; then
        firewall_zone=$(firewall-cmd --get-zone-of-interface="$tailscale_interface" 2>/dev/null || true)
    fi
    if [[ -z $firewall_zone || $firewall_zone == 'no zone' ]]; then
        firewall_zone=$(firewall-cmd --get-default-zone 2>/dev/null || true)
    fi
    if [[ -n $firewall_zone ]]; then
        record INFO "Zona firewalld prevista: $firewall_zone${tailscale_interface:+ (interfaz $tailscale_interface)}."
        if firewall-cmd --zone="$firewall_zone" --query-service=ssh >/dev/null 2>&1 ||
            firewall-cmd --zone="$firewall_zone" --query-port=22/tcp >/dev/null 2>&1; then
            record WARN 'La zona permite SSH de forma amplia; APPLY la retirará de esa zona antes de añadir la regla /32.'
        else
            record PASS 'No se encontró el servicio ssh ni el puerto 22/tcp abierto de forma amplia en la zona seleccionada.'
        fi
    else
        record WARN 'No se pudo determinar una zona firewalld.'
    fi
else
    record WARN 'firewalld no está instalado o no está activo.'
    firewall_zone=''
fi

if ((APPLY)); then
    if ((EUID != 0)); then
        record FAIL 'Ejecuta APPLY desde una consola local con sudo.'
        exit 1
    fi
    if [[ ! -r /etc/os-release ]] || [[ ${ID:-} != 'almalinux' || ${VERSION_ID:-} != 9* ]]; then
        record FAIL 'El host no coincide con AlmaLinux 9.'
        exit 1
    fi
    if ! valid_tailscale_ipv4 "$PHONE_IP"; then
        record FAIL 'Se requiere --phone-ip con una IPv4 válida del rango Tailscale 100.64.0.0/10.'
        exit 1
    fi
    if [[ ! $SSH_USER =~ ^[a-z_][a-z0-9_-]{0,31}$ ]] || ! id "$SSH_USER" >/dev/null 2>&1; then
        record FAIL 'Se requiere --ssh-user con una cuenta local existente y no-root.'
        exit 1
    fi
    if [[ $(id -u "$SSH_USER") -eq 0 ]]; then
        record FAIL 'No se permite usar root como cuenta SSH.'
        exit 1
    fi
    if ((CONFIRM_FIREWALL_LOCKDOWN == 0)); then
        record FAIL 'Confirma el cambio de alcance del firewall con --confirm-firewall-lockdown.'
        exit 1
    fi
    if ! command -v tailscale >/dev/null 2>&1 || ! systemctl is-active --quiet tailscaled ||
        ! command -v sshd >/dev/null 2>&1 || ! command -v firewall-cmd >/dev/null 2>&1 ||
        ! firewall-cmd --state >/dev/null 2>&1 || [[ -z $firewall_zone ]]; then
        record FAIL 'Falta Tailscale activo, OpenSSH, firewalld activo o una zona válida; no se aplicaron cambios.'
        exit 1
    fi

    if ! run_bounded 5 sshd -t; then
        record FAIL 'sshd -t no pasó; se aborta antes de tocar el firewall.'
        exit 1
    fi

    rule="rule family=ipv4 source address=${PHONE_IP}/32 port port=22 protocol=tcp accept"
    if firewall-cmd --permanent --zone="$firewall_zone" --query-service=ssh >/dev/null 2>&1; then
        run_bounded 10 firewall-cmd --permanent --zone="$firewall_zone" --remove-service=ssh
    fi
    if firewall-cmd --permanent --zone="$firewall_zone" --query-port=22/tcp >/dev/null 2>&1; then
        run_bounded 10 firewall-cmd --permanent --zone="$firewall_zone" --remove-port=22/tcp
    fi
    if firewall-cmd --zone="$firewall_zone" --query-service=ssh >/dev/null 2>&1; then
        run_bounded 10 firewall-cmd --zone="$firewall_zone" --remove-service=ssh
    fi
    if firewall-cmd --zone="$firewall_zone" --query-port=22/tcp >/dev/null 2>&1; then
        run_bounded 10 firewall-cmd --zone="$firewall_zone" --remove-port=22/tcp
    fi
    if ! firewall-cmd --permanent --zone="$firewall_zone" --query-rich-rule="$rule" >/dev/null 2>&1; then
        run_bounded 10 firewall-cmd --permanent --zone="$firewall_zone" --add-rich-rule="$rule"
    fi
    run_bounded 10 firewall-cmd --reload
    if firewall-cmd --zone="$firewall_zone" --query-rich-rule="$rule" >/dev/null 2>&1; then
        record PASS "Firewall actualizado: SSH solo desde $PHONE_IP/32 en zona $firewall_zone."
    else
        record FAIL 'No se pudo verificar la regla SSH limitada.'
        exit 1
    fi

    if run_bounded 10 systemctl enable --now tailscaled; then
        record PASS 'tailscaled habilitado y activo.'
    else
        record FAIL 'No se pudo habilitar tailscaled en 10 segundos.'
        exit 1
    fi
    if run_bounded 10 systemctl enable --now sshd; then
        record PASS 'sshd habilitado y activo.'
    else
        record FAIL 'No se pudo habilitar sshd en 10 segundos.'
        exit 1
    fi
    if run_bounded 5 sshd -t && run_bounded 5 ss -lntH '( sport = :22 )' | grep -q .; then
        record PASS 'Pruebas locales posteriores: configuración válida y TCP/22 escuchando.'
    else
        record FAIL 'Falló la validación local posterior de SSH.'
        exit 1
    fi
    record INFO 'Prueba pendiente desde Android: con Wi-Fi apagado, usa Telcel 5G y ejecuta ssh CUENTA@IP-TAILSCALE-DEL-SERVIDOR; confirma whoami y hostname.'
    record WARN 'La regla restringe SSH en la zona seleccionada; otros clientes LAN de esa zona pueden perder acceso. Revisa reglas rich/direct adicionales.'
fi

record INFO "Log: $LOG_FILE"
