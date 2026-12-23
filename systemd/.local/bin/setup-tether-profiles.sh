#!/usr/bin/env bash
# ==============================================================================
# setup-tether-profiles.sh — Saviour Gundam NetworkManager & Firewall Bootstrap
# Recreates 'LAN-Tether-Doxiado' (Gigabit Ethernet NAT 10.42.1.1/24),
# 'Hotspot-Doxiado' (5 GHz Ch 149 Wi-Fi AP), loop-proofs client 'Doxiado' Wi-Fi,
# and opens KDE Connect + LocalSend ports in firewalld's 'nm-shared' zone.
# Zero secrets hardcoded — prompts securely if Hotspot-Doxiado needs creation.
# ==============================================================================

set -euo pipefail

LAN_IFACE="${1:-enp2s0}"
WIFI_IFACE="${2:-wlo1}"

echo "[1/4] Configuring LAN-Tether-Doxiado on ${LAN_IFACE} (10.42.1.1/24)..."
if ! nmcli -t -f NAME connection show | grep -Fxq "LAN-Tether-Doxiado"; then
  nmcli connection add \
    type ethernet \
    ifname "$LAN_IFACE" \
    con-name "LAN-Tether-Doxiado" \
    autoconnect no \
    connection.zone nm-shared \
    ipv4.method shared \
    ipv4.addresses 10.42.1.1/24 \
    ipv6.method ignore
else
  nmcli connection modify "LAN-Tether-Doxiado" \
    connection.interface-name "$LAN_IFACE" \
    connection.autoconnect no \
    connection.zone nm-shared \
    ipv4.method shared \
    ipv4.addresses 10.42.1.1/24 \
    ipv6.method ignore
fi

echo "[2/4] Configuring Hotspot-Doxiado on ${WIFI_IFACE} (5 GHz Channel 149)..."
if ! nmcli -t -f NAME connection show | grep -Fxq "Hotspot-Doxiado"; then
  read -r -s -p "Enter WPA2 password for Hotspot-Doxiado ( SSID: Doxiado ): " HS_PSK
  echo ""
  nmcli connection add \
    type wifi \
    ifname "$WIFI_IFACE" \
    con-name "Hotspot-Doxiado" \
    autoconnect no \
    ssid "Doxiado" \
    802-11-wireless.mode ap \
    802-11-wireless.band a \
    802-11-wireless.channel 149 \
    wifi-sec.key-mgmt wpa-psk \
    wifi-sec.psk "$HS_PSK" \
    ipv4.method shared \
    ipv6.method ignore
else
  nmcli connection modify "Hotspot-Doxiado" \
    connection.autoconnect no \
    802-11-wireless.band a \
    802-11-wireless.channel 149
fi

echo "[3/4] Loop-proofing saved client 'Doxiado' Wi-Fi profiles..."
for CON in "Doxiado" "Doxiado 1" "Doxiado House"; do
  if nmcli -t -f NAME connection show | grep -Fxq "$CON"; then
    nmcli connection modify "$CON" \
      ipv4.never-default yes \
      ipv4.ignore-auto-dns yes \
      ipv6.never-default yes \
      ipv6.ignore-auto-dns yes
    echo "  -> Loop-proofed '$CON'"
  fi
done

echo "[4/4] Opening KDE Connect & LocalSend (53317) in firewalld nm-shared zone..."
if command -v firewall-cmd >/dev/null 2>&1; then
  sudo firewall-cmd --zone=nm-shared --add-service=kdeconnect
  sudo firewall-cmd --zone=nm-shared --add-port=53317/tcp
  sudo firewall-cmd --zone=nm-shared --add-port=53317/udp
  sudo firewall-cmd --runtime-to-permanent
fi

systemctl --user daemon-reload
systemctl --user enable --now iphone-auto-hotspot.service
echo "Done! Saviour Gundam tethering & LAN integration stack ready."
