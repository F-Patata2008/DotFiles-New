#!/usr/bin/env python3
"""
iPhone Auto-Hotspot & Gigabit LAN Tether Daemon (Saviour Gundam)
Listens for Apple iPhone USB tethering (driver: ipheth).
- iPhone tethered + Ethernet (enp2s0) plugged in:
    -> Activates 'LAN-Tether-Doxiado' (10.42.1.1/24 -> Huawei EchoLife).
    -> Keeps laptop Wi-Fi radio ('wlo1') ON in normal client mode (stops
       'Hotspot-Doxiado' AP) so the laptop can join 'Doxiado' LAN (loop-proofed
       via ipv4/ipv6.never-default & ignore-auto-dns) for native KDE Connect,
       LocalSend, and mDNS auto-discovery!
- iPhone tethered + NO Ethernet cable:
    -> Turns Wi-Fi radio on and activates 'Hotspot-Doxiado' (5 GHz).
- iPhone disconnected:
    -> Tears down tethering profiles and restores normal Wi-Fi radio.
"""

import os
import glob
import subprocess
import signal
import logging
import dbus
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

HOTSPOT_CON_NAME = "Hotspot-Doxiado"
LAN_TETHER_CON_NAME = "LAN-Tether-Doxiado"
LAN_IFACE = "enp2s0"

LOG_FORMAT = "%(asctime)s [%(levelname)s] %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)

state = {
    "transitioning": False,
}


def notify(summary, body, icon="network-wired"):
    try:
        subprocess.run(
            ["notify-send", "-a", "Miku Network", "-i", icon, summary, body],
            check=False,
            timeout=3,
        )
    except Exception as e:
        logging.warning("Failed to send notification: %s", e)


def get_ipheth_interface():
    """Returns the interface name if an ipheth (iPhone) device is active, else None."""
    for iface in glob.glob("/sys/class/net/*"):
        driver_path = os.path.join(iface, "device", "driver")
        if os.path.exists(driver_path):
            try:
                real_driver = os.path.basename(os.path.realpath(driver_path))
                if real_driver == "ipheth":
                    oper_file = os.path.join(iface, "operstate")
                    if os.path.exists(oper_file):
                        with open(oper_file) as f:
                            st = f.read().strip()
                        if st in ("up", "unknown"):
                            return os.path.basename(iface)
                    return os.path.basename(iface)
            except Exception:
                continue
    return None


def has_ethernet_carrier(iface=LAN_IFACE):
    """Returns True if physical Ethernet link carrier is detected on enp2s0."""
    carrier_file = f"/sys/class/net/{iface}/carrier"
    try:
        if os.path.exists(carrier_file):
            with open(carrier_file) as f:
                return f.read().strip() == "1"
    except OSError:
        pass
    return False


def is_wifi_radio_enabled():
    try:
        res = subprocess.run(
            ["nmcli", "radio", "wifi"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return res.stdout.strip().lower() == "enabled"
    except Exception:
        return True


def set_wifi_radio(enable: bool):
    target = "on" if enable else "off"
    try:
        res = subprocess.run(
            ["nmcli", "radio", "wifi", target],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if res.returncode == 0:
            logging.info("Wi-Fi radio switched %s.", target)
            return True
    except Exception as e:
        logging.error("Failed to switch Wi-Fi radio %s: %s", target, e)
    return False


def get_active_connections():
    active = set()
    try:
        res = subprocess.run(
            ["nmcli", "-t", "-f", "NAME", "connection", "show", "--active"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        for line in res.stdout.splitlines():
            name = line.strip()
            if name:
                active.add(name)
    except Exception as e:
        logging.error("Failed to query active connections: %s", e)
    return active


def nm_con_action(action, con_name):
    try:
        res = subprocess.run(
            ["nmcli", "connection", action, con_name],
            capture_output=True,
            text=True,
            timeout=20,
        )
        if res.returncode == 0:
            logging.info("Connection '%s' %s succeeded.", con_name, action)
            return True
        logging.error("Failed 'nmcli connection %s %s': %s", action, con_name, res.stderr.strip())
    except subprocess.TimeoutExpired:
        logging.warning("nmcli connection %s %s timed out after 20s", action, con_name)
    return False


def sync_state():
    """Synchronizes LAN vs Wi-Fi tethering based on iPhone USB & enp2s0 carrier."""
    if state["transitioning"]:
        return True

    iphone_iface = get_ipheth_interface()
    iphone_present = iphone_iface is not None
    lan_carrier = has_ethernet_carrier(LAN_IFACE)
    wifi_enabled = is_wifi_radio_enabled()
    active_cons = get_active_connections()

    hotspot_up = HOTSPOT_CON_NAME in active_cons
    lan_tether_up = LAN_TETHER_CON_NAME in active_cons

    state["transitioning"] = True
    try:
        if iphone_present:
            if lan_carrier:
                # Home Ethernet Mode: feed EchoLife via enp2s0, keep wlo1 ON as normal Wi-Fi client
                changed = False
                if hotspot_up:
                    nm_con_action("down", HOTSPOT_CON_NAME)
                    changed = True
                if not wifi_enabled:
                    set_wifi_radio(True)
                    changed = True
                if not lan_tether_up:
                    if nm_con_action("up", LAN_TETHER_CON_NAME):
                        changed = True
                if changed:
                    notify(
                        "🖧 Gigabit LAN Tether + Wi-Fi LAN Active",
                        f"iPhone ({iphone_iface}) -> {LAN_IFACE} (10.42.1.1/24). Normal Wi-Fi (wlo1) active for LAN tools!",
                        icon="network-wired",
                    )
            else:
                # Mobile Mode (no Ethernet plugged in): fall back to Wi-Fi Hotspot
                if lan_tether_up:
                    nm_con_action("down", LAN_TETHER_CON_NAME)
                if not wifi_enabled:
                    set_wifi_radio(True)
                if not hotspot_up:
                    if nm_con_action("up", HOTSPOT_CON_NAME):
                        notify(
                            "📱 Wi-Fi Hotspot Active",
                            f"iPhone ({iphone_iface}) -> '{HOTSPOT_CON_NAME}' (5 GHz).",
                            icon="network-wireless-hotspot",
                        )
        else:
            # iPhone unplugged: tear down tethers and restore normal client Wi-Fi
            stopped = []
            if hotspot_up:
                if nm_con_action("down", HOTSPOT_CON_NAME):
                    stopped.append(HOTSPOT_CON_NAME)
            if lan_tether_up:
                if nm_con_action("down", LAN_TETHER_CON_NAME):
                    stopped.append(LAN_TETHER_CON_NAME)
                if not is_wifi_radio_enabled():
                    set_wifi_radio(True)
            if stopped:
                notify(
                    "📱 iPhone Disconnected",
                    "Stopped: " + ", ".join(stopped) + ". Normal Wi-Fi restored.",
                    icon="network-wireless-disconnected",
                )
    finally:
        state["transitioning"] = False

    return True


def on_signal(*args, **kwargs):
    sync_state()


def main():
    logging.info("Starting iPhone Auto-Tether Daemon (LAN-priority) for Saviour Gundam...")

    loop = GLib.MainLoop()

    def sig_handler(sig, frame):
        logging.info("Shutting down daemon...")
        loop.quit()

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    DBusGMainLoop(set_as_default=True)
    try:
        bus = dbus.SystemBus()
        for sig_name in ("DeviceAdded", "DeviceRemoved"):
            bus.add_signal_receiver(
                on_signal,
                signal_name=sig_name,
                dbus_interface="org.freedesktop.NetworkManager",
                bus_name="org.freedesktop.NetworkManager",
            )
        bus.add_signal_receiver(
            on_signal,
            signal_name="PropertiesChanged",
            dbus_interface="org.freedesktop.DBus.Properties",
            path="/org/freedesktop/NetworkManager",
        )
    except Exception as e:
        logging.warning("Could not register D-Bus signals: %s", e)

    sync_state()
    GLib.timeout_add_seconds(4, sync_state)

    try:
        loop.run()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
