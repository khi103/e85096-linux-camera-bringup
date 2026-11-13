#!/usr/bin/env bash
# UART console only. Does not transmit any U-Boot command automatically.
set -euo pipefail

if ! command -v minicom >/dev/null 2>&1; then
  echo '[ERROR] Minicom is not installed in WSL Ubuntu.'
  echo 'Run once in Ubuntu: sudo apt update && sudo apt install minicom'
  exit 10
fi

shopt -s nullglob
ports=()
for ((attempt=1;attempt<=30;attempt++)); do
  ports=(/dev/ttyUSB*)
  ((${#ports[@]} > 0)) && break
  sleep 0.5
done
if ((${#ports[@]} == 0)); then
  echo '[ERROR] No /dev/ttyUSB* exists in Ubuntu.'
  echo 'Check USBIPD connection and the WSL ftdi_sio driver.'
  exit 11
fi

port=''
if ((${#ports[@]} == 1)); then
  port="${ports[0]}"
else
  echo '[INFO] More than one ttyUSB port. Select the E850 UART adapter:'
  for i in "${!ports[@]}"; do
    printf '  [%d] %s\n' "$((i + 1))" "${ports[$i]}"
  done
  read -r -p 'UART port number (Enter to cancel): ' number
  if ! [[ "$number" =~ ^[0-9]+$ ]] || ((number < 1 || number > ${#ports[@]})); then
    echo '[ERROR] UART port selection cancelled.'
    exit 12
  fi
  port="${ports[$((number - 1))]}"
fi

logdir="$HOME/soc-project/logs/uart"
mkdir -p "$logdir"
log="$logdir/e850-uart-$(date +%Y%m%d_%H%M%S).log"
: > "$log"

# Dedicated Minicom profile: 115200 8N1, RTS/CTS OFF, XON/XOFF OFF.
config="$HOME/.minirc.e85096"
cat > "$config" <<EOF
pu port             $port
pu baudrate         115200
pu bits             8
pu parity           N
pu stopbits         1
pu rtscts           No
pu xonxoff          No
pu localecho         No
EOF

echo "[OK] UART: $port"
echo '[OK] Settings: 115200 8N1, hardware and software flow control OFF'
echo "[OK] UART capture: $log"
echo '[INFO] Turn on the E850-96 board only after the Minicom screen opens.'
echo '[INFO] Minicom quit: Ctrl+A, then X. No board commands are sent automatically.'

if [[ -r "$port" && -w "$port" ]]; then
  exec minicom -o -8 -D "$port" -b 115200 -C "$log" e85096
fi

if command -v sudo >/dev/null 2>&1; then
  echo '[INFO] UART port needs sudo. An Ubuntu password may be required.'
  exec sudo env HOME="$HOME" minicom -o -8 -D "$port" -b 115200 -C "$log" e85096
fi

echo '[ERROR] Permission denied for UART and sudo is unavailable.'
exit 13
