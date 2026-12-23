# Fast Dual-Boot Shrink & Windows 11 IoT LTSC Deployment Checklist

Complete step-by-step operational runbook for:
1. **Tonight's Fast Dual-Boot Plan (No 500GB SSD Wipe Needed!):** Shrinking `nvme0n1p3` (Fedora 45 LUKS + Btrfs) from `236 GiB` $\to$ `140 GiB` to carve out **`~96 GiB` (`103 GB` decimal) of Unallocated Space** on the internal Samsung SSD while keeping Fedora 45 + Celeste + Minecraft 100% intact & encrypted behind LUKS!
2. Deploying a zero-bloat **`Windows 11 IoT Enterprise LTSC 2024`** workstation into that `103 GB` partition for Dad (Office 2024, OneDrive, Google Drive, Microsoft Teams, Google Chrome, full `Type 82FJ` drivers, 80% battery cap).
3. *(Appendix at bottom: Optional full 256GB $\to$ 500GB WD Black SN750 clone if ever needed later).*

> **Tip:** Open this file on your **Samsung Galaxy Tab S10 FE** while the Lenovo E41-55 is booted into Ventoy / GParted Live / Windows Setup!

---

## Backups Already Completed (Verified on Compaq Homelab `10.42.1.147`)
- [x] `backup/saviour_games_2026_12_22/saves_prefixes_opence.tar.zst` (`949 MB`: Steam `userdata` & `compatdata`, Heroic `Prefixes`, KSP `saves` & `Ships`, `Celeste` saves, `OpenCE`)
- [x] `backup/saviour_games_2026_12_22/minecraft_worlds_backup.tar.zst` (`1.96 GB`: all TLauncher Minecraft worlds & backups)
- [x] `~/Dotfiles` + networking scripts stowed & pushed to `origin/main`
- [x] `120 GiB` freed on `/` (`112 GiB` used; **Celeste** & **Minecraft** preserved intact on Fedora!)

---

## Phase 1 — Flash Ventoy USB & Copy ISOs

### Files Needed on Your 8 GB / 16 GB+ USB Stick
1. **Ventoy** (Linux installer tarball): `https://github.com/ventoy/Ventoy/releases`
2. **`Windows 11 IoT Enterprise LTSC 2024` (`24H2`, x64 Official ISO, ~4.8 GB)**:
   - Direct link: `https://massgrave.dev/windows_ltsc_links`
3. **`GParted Live` (`amd64` ISO, ~550 MB)** *(or any Fedora Live ISO)*:
   - Direct link: `https://gparted.org/download.php`
4. *(Optional)* **`OfficeSetup.exe`** (Office LTSC 2024 C2R): `https://gravesoft.dev/office_c2r_links`

```bash
# 1. Plug in USB stick and verify its device name (e.g. /dev/sda — NEVER nvme0n1!)
lsblk -d -o NAME,SIZE,MODEL,TRAN

# 2. Flash Ventoy with GPT support (-g) so UEFI Secure Boot / UEFI boot works cleanly:
sudo ./Ventoy2Disk.sh -i -g /dev/sdX

# 3. Copy the Windows 11 IoT LTSC ISO + GParted Live ISO onto the mounted "Ventoy" USB drive
#    and run 'sync' before rebooting!
sync
```

---

## Phase 2 — Carve Out `100 GiB` (`103 GB`) for Windows (From GParted Live USB)

1. Reboot the E41-55, tap **`F12`** at the Lenovo logo, select your **Ventoy USB**, and boot **`GParted Live`** (pick default boot options / Enter through keymap & English).
2. **Method A — Visual GParted GUI (Easiest):**
   - In GParted, select `/dev/nvme0n1` (`238.47 GiB`) in the top-right dropdown.
   - Right-click `/dev/nvme0n1p3` (`[Encrypted] lvm2 / luks`) $\to$ **Open Encryption** $\to$ enter your Fedora LUKS password.
   - Once it shows `btrfs` (`112 GiB` used, `120 GiB` unused), right-click `/dev/nvme0n1p3` $\to$ **Resize/Move**.
   - Set **Free space following (MiB)** to **`98000`** (`~95.7 GiB` / `102.8 GB` for Windows; leaves `~140 GiB` for Fedora!).
   - Click **Resize/Move**, then click the green **Apply (`✓`)** checkmark and wait ~30–60 seconds for it to finish cleanly.
3. **Method B — Exact Sector-Safe Terminal Commands (If GParted GUI greys out LUKS2 shrink):**
   Close GParted GUI first, open the **Terminal** icon on the GParted Live desktop, and run these exact verified commands for this `SAMSUNG MZVLW256HEHP` (`nvme0n1p3` starts at sector `5425152`):
   ```bash
   # 1. Unlock LUKS2 and shrink inner Btrfs first to 128 GiB (well below 140 GiB target!)
   sudo cryptsetup open /dev/nvme0n1p3 fedora_crypt
   sudo mkdir -p /mnt/fed
   sudo mount /dev/mapper/fedora_crypt /mnt/fed
   sudo btrfs filesystem resize 128G /mnt/fed
   sudo umount /mnt/fed

   # 2. Shrink LUKS payload to 134 GiB (281,018,368 sectors), then close LUKS
   sudo cryptsetup resize --size 281018368 fedora_crypt
   sudo cryptsetup close fedora_crypt

   # 3. Shrink GPT Partition 3 to exact 140 GiB boundary (end sector 299026431 -> leaves 95.89 GiB / 103 GB free!)
   sudo parted /dev/nvme0n1 ---pretend-input-tty << 'EOF'
   unit s
   resizepart 3 299026431s
   Yes
   quit
   EOF
   sudo partprobe /dev/nvme0n1

   # 4. Expand LUKS & Btrfs back up snugly to fill the full 140 GiB partition
   sudo cryptsetup open /dev/nvme0n1p3 fedora_crypt
   sudo cryptsetup resize fedora_crypt
   sudo mount /dev/mapper/fedora_crypt /mnt/fed
   sudo btrfs filesystem resize max /mnt/fed
   df -h /mnt/fed
   sudo umount /mnt/fed
   sudo cryptsetup close fedora_crypt
   ```

---

## Phase 3 — Install `Windows 11 IoT Enterprise LTSC 2024` Into the `~96 GiB` Unallocated Space

- [ ] Reboot (`F12` $\to$ **Ventoy USB**) and launch **`Windows 11 IoT Enterprise LTSC 2024`**.
- [ ] At *"Where do you want to install Windows?"*, you will see 4 entries on `Drive 0`:
  - `Partition 1: 600 MB` *(EFI — **DO NOT DELETE!** Windows will automatically add its boot files here alongside Fedora!)*
  - `Partition 2: 2.0 GB` *(Fedora `/boot` — **DO NOT DELETE!**)*
  - `Partition 3: 140.0 GB` *(Your encrypted Fedora 45 Saviour Gundam — **DO NOT DELETE!**)*
  - **`Drive 0 Unallocated Space: ~95.9 GB`** $\leftarrow$ **CLICK THIS ONE ONLY** and click **Next**!
- [ ] Windows automatically sets itself as the #1 UEFI boot entry—so when Dad turns on the laptop tomorrow, it boots **straight into Windows** without ever showing GRUB! *(Whenever you want Fedora, tap **`F12` $\to$ `Fedora`** at boot!).*
- [ ] During first-boot OOBE wizard:
  - Create a clean **Local Account** for Dad (no Microsoft Account forced on IoT LTSC; if Wi-Fi is connected and it asks for sign-in, click **Sign-in options $\to$ Domain join instead**).
  - Toggle **OFF** all telemetry, location tracking, ad ID, and diagnostic switches.

---

## Appendix — Optional Full Clone (`256GB` $\to$ `500GB WD Black SN750`) For Later
*(Saved below in case you ever migrate Fedora off this drive onto the 500GB WD Black SN750 in the future).*

---

## Phase 4 — Fingerprint Firmware Protection, Drivers, Apps & Debloat

### 4.1 FIRST ACTION: Protect the Goodix `27c6:55b4` Linux TLS Key!
Before running Windows Update (so Windows Hello never overwrites the fingerprint sensor's Linux `libfprint-goodixtls` Pre-Shared Key):
- [ ] Press **`Win + X` $\to$ Device Manager**.
- [ ] Locate **Goodix Fingerprint** (under *Biometric devices* or *Other devices*).
- [ ] **Right-click $\to$ Disable device** and confirm.
  - *(Leave it disabled—Dad logs in via password or 4-digit PIN, and when the E41-55 returns to Fedora, your fingerprint sensor works immediately without re-flashing!).*

### 4.2 Complete Hardware Driver Checklist (`Lenovo E41-55 — Type 82FJ`)

Exact silicon audited from `lspci` / `lsusb` on this motherboard so zero yellow `!` devices remain in Device Manager:

| Component | Exact Hardware ID on This E41-55 (`82FJ`) | Where to Get Driver | Critical Note |
| :--- | :--- | :--- | :--- |
| **APU / Vega 3 GPU** | `AMD Picasso/Raven2 Vega 3 [1002:15d8]` | **AMD Auto-Detect** (*Adrenalin Minimal*) | Fixes Teams hardware video acceleration & TN screen contrast |
| **Chipset / PSP / SMBus** | `AMD FCH SMBus [1022:790b]` + `PSP [1022:15df]` | **AMD Auto-Detect** (*AMD Chipset*) | Unlocks proper Zen+ idle sleep states & battery life |
| **Speakers & Teams Mic** | `Realtek ALC257 [10ec:0257]` + `AMD Audio CoProcessor [1022:15e2]` | **Commercial Vantage** / *Win Update Optional* | **Mandatory for internal mic!** Generic MS HD Audio often leaves the Raven2 internal mic muted/quiet in Teams |
| **Touchpad** | `ETPS/2 Elantech (ELAN) Touchpad` | **Commercial Vantage** / *Win Update Optional* | Unlocks smooth Windows Precision 2-finger scrolling & gestures |
| **Wi-Fi 5 + Bluetooth** | `Intel Wireless-AC 9260 [8086:2526]` + `BT [8087:0025]` | Inbox Win11 + *Win Update Optional* | Works out-of-the-box during setup; update BT driver for stable headset calls |
| **Fn Keys & Battery Cap** | `Ideapad Extra Buttons` / Lenovo ACPI | **Commercial Vantage** (*Lenovo Fn & Energy Mgmt*) | Enables Fn OSD + **80% Battery Conservation Mode** |
| **Webcam & Gigabit LAN** | `Chicony [04f2:b6d9]` + `Realtek RTL8168 [10ec:8168]` | Native Win11 Inbox (`uvcvideo` / `rtcx21`) | Works automatically out of the box |
| **Fingerprint Sensor** | `Goodix [27c6:55b4]` | **DO NOT INSTALL — KEEP DISABLED!** | Protects your Linux `goodixtls` PSK in sensor flash |

#### Execution Order for All Drivers (Takes ~10 mins total):
- [ ] **1. Windows Update + Optional Drivers:** Go to **Settings $\to$ Windows Update $\to$ Check for updates**, then check **Advanced options $\to$ Optional updates $\to$ Driver updates** (select all **EXCEPT** any Goodix/Biometric item!).
- [ ] **2. Official AMD Chipset + Adrenalin Edition:**
  - Download **AMD Auto-Detect and Install** from `https://www.amd.com/en/support/download/drivers.html`
  - Install **AMD Chipset Drivers** + **Adrenalin Edition** (*choose **Minimal Install** to skip the 400 MB gaming recording overlay while keeping Vega 3 hardware decode + Display Color/Contrast tuning*).
- [ ] **3. Lenovo Commercial Vantage (`Type 82FJ` OEM Drivers + 80% Battery Cap):**
  - Enable Microsoft Store on `IoT LTSC` and install ad-free **Lenovo Commercial Vantage** via **Admin PowerShell**:
    ```powershell
    wsreset -i
    # Wait ~30s for Store to register, then run:
    winget install --id 9NR5B8GVVM13 -e --accept-source-agreements --accept-package-agreements
    ```
  - Open **Commercial Vantage** $\to$ **System Update** $\to$ install **Realtek/AMD Audio, ELAN Touchpad, and Lenovo Energy/Fn Keys** (**uncheck** Goodix Fingerprint if offered; fallback direct download page: `pcsupport.lenovo.com` $\to$ search **`82FJ`**).
  - Inside **Commercial Vantage $\to$ Power**, turn **ON `Conservation Mode / Battery Charge Threshold (80%)`**.
- [ ] **4. Device Manager Verification:** Press `Win + X` $\to$ **Device Manager** $\to$ confirm zero yellow `!` warnings under *System devices / Sound, video and game controllers*, and confirm **Goodix Fingerprint** still shows the downward disabled arrow.
- [ ] *(Optional)* Add **`Español (Chile)`** language pack under **Settings $\to$ Time & language $\to$ Language & region** if installed from the `en-us` ISO.

### 4.3 Permanent Activation (`Massgrave`)
Open **PowerShell (Admin)** (`Win + X` $\to$ *Terminal (Admin)*):
```powershell
irm https://get.activated.win | iex
```
- [ ] Press **`[1] HWID`** to permanently activate `Windows 11 IoT Enterprise LTSC 2024` on the motherboard hardware ID.

### 4.4 Install Dad's Core Software Stack (`winget`)
In the same **Admin PowerShell**:
```powershell
winget install --id Google.Chrome -e --accept-source-agreements --accept-package-agreements
winget install --id Microsoft.OneDrive -e
winget install --id Google.Drive -e
winget install --id Microsoft.Teams -e
winget install --id 7zip.7zip -e
winget install --id VideoLAN.VLC -e
```

### 4.5 Install & Activate Native Microsoft Office 2024 (Excel, Word, PowerPoint)
- [ ] Run the **`OfficeSetup.exe`** (Office LTSC 2024) saved on your Ventoy USB (or from `https://gravesoft.dev/office_c2r_links`) and wait for Excel/Word/PowerPoint to finish installing.
- [ ] Back in **Admin PowerShell**, run:
  ```powershell
  irm https://get.activated.win | iex
  ```
- [ ] Press **`[2] Ohook`** $\to$ **`[1] Install Ohook Office Activation`** for permanent native offline activation.

### 4.6 Surgical Debloat (`Chris Titus Tech WinUtil`)
In **Admin PowerShell**:
```powershell
irm https://christitus.com/win | iex
```
- [ ] Go to the **Tweaks** tab $\to$ click **`Standard`** at the top (disables remaining background telemetry, Bing web results in Start Menu, and scheduled junk tasks safely).
- [ ] **CRITICAL CHECKS BEFORE CLICKING RUN:**
  - Make sure **"Remove OneDrive" is UNTICKED** (Dad explicitly needs OneDrive!).
  - Do **NOT** remove **Microsoft Edge / Edge WebView2** (Microsoft Teams, OneDrive sign-in, and Office authentication popups depend on `WebView2`!).
- [ ] Click **Run Tweaks** and **Reboot**.

---

## Phase 5 — Final Handover QA (Zero-Support-Call Verification)

- [ ] **Webcam + Mic + Speakers:** Open **Microsoft Teams** $\to$ *Settings $\to$ Devices* $\to$ verify live video feed from the Chicony camera and run a test call / audio check.
- [ ] **Cloud Drives:** Verify **both `OneDrive` and `Google Drive`** appear in the File Explorer left sidebar and launch automatically at login in the system tray.
- [ ] **Office Suite:** Launch **Excel** and **Word** once, dismiss first-run popups, and verify *Account $\to$ Product Activated*.
- [ ] **Browser & Taskbar:** Set **Google Chrome** as default browser in *Settings $\to$ Apps $\to$ Default apps*, and pin **Chrome, Teams, Excel, Word, and File Explorer** to the taskbar. *(Leave aggressive adblockers off or minimal so corporate/banking/SII popups never break).*
- [ ] **Device Manager Check:** Re-verify **Goodix Fingerprint** is still marked **Disabled** after Windows Updates finished.
