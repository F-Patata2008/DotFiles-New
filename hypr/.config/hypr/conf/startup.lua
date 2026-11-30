-- ==============================================================================
-- AUTOSTART
-- ==============================================================================
hl.on("hyprland.start", function()

    -- --------------------------------------------------------------------------
    -- CORE SERVICES (order matters — sequential to avoid race conditions)
    -- --------------------------------------------------------------------------
    hl.exec_cmd("dbus-update-activation-environment --systemd WAYLAND_DISPLAY XDG_CURRENT_DESKTOP HYPRLAND_INSTANCE_SIGNATURE && systemctl --user import-environment WAYLAND_DISPLAY XDG_CURRENT_DESKTOP HYPRLAND_INSTANCE_SIGNATURE && systemctl --user start hyprland-session.target")

    -- --------------------------------------------------------------------------
    -- SHELL
    -- --------------------------------------------------------------------------
    hl.exec_cmd("wal -R")              -- Restore Pywal colors
    hl.exec_cmd("noctalia")

    -- --------------------------------------------------------------------------
    -- HARDWARE & SYNC
    -- --------------------------------------------------------------------------
    hl.exec_cmd("udiskie")                                                       -- USB automount
    hl.exec_cmd("solaar --window=hide --battery-icons=symbolic > /dev/null 2>&1")-- Logitech devices
    hl.exec_cmd("kdeconnectd")                                                   -- Backend only (Noctalia has a widget)
    hl.exec_cmd("Telegram -startintray > /dev/null 2>&1")                        -- Telegram background tray
    hl.exec_cmd("flatpak run org.localsend.localsend_app --hidden > /dev/null 2>&1") -- LocalSend background tray

    -- --------------------------------------------------------------------------
    -- UTILS
    -- --------------------------------------------------------------------------
    hl.exec_cmd("clipse -listen")                                                -- Clipboard manager
    hl.exec_cmd("gnome-keyring-daemon --start --components=pkcs11,secrets,ssh")

    -- --------------------------------------------------------------------------
    -- USER APPS
    -- --------------------------------------------------------------------------
    hl.exec_cmd("[workspace 3 silent] kitty --directory ~/Dotfiles")
    hl.exec_cmd("[workspace 3 silent] kitty --directory ~/Dotfiles")

end)
