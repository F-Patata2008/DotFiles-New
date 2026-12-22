# SSD Migration & Windows 11 IoT LTSC Deployment Checklist

Complete step-by-step operational runbook for:
1. Backing up the **500GB WD Black SN750** (Arch Linux) and cloning the **Saviour Gundam Fedora 45** system (`256GB Samsung SSD` $\to$ `500GB WD Black SN750`) expanded to the full 500 GB.
2. Deploying a zero-bloat, rock-solid **`Windows 11 IoT Enterprise LTSC 2024`** workstation on the **256GB Samsung SSD** inside the **Lenovo E41-55** (Ryzen 3 3250U) for Dad (Office 2024, OneDrive, Google Drive, Microsoft Teams, Google Chrome, working webcam, zero remote tech-support headaches).

> **Tip:** Open this file on your **Samsung Galaxy Tab S10 FE** (via GitHub or Termux) while the Lenovo E41-55 is booted into the Live USB / Windows Setup!

---

## Phase 0 — Hardware, Tools & Downloads

### Physical Gear
- [ ] **Lenovo E41-55** (`256GB Samsung NVMe SSD` currently installed internally as `nvme0n1`)
- [ ] **500GB WD Black SN750 NVMe SSD** + **USB 3.x M.2 NVMe Enclosure**
- [ ] **16 GB+ USB Flash Drive** (will be formatted with **Ventoy** to hold both ISOs at once)
- [ ] **Phillips `#0` screwdriver** + plastic pick/spudger (only if swapping internal M.2 sticks)

### Files to Download Before Starting
- [ ] **Ventoy** (bootable multi-ISO USB tool):
  - Releases: `https://github.com/ventoy/Ventoy/releases`
- [ ] **`Windows 11 IoT Enterprise LTSC 2024` (`24H2`, x64 Official ISO)**:
  - Download & verify SHA-256 from: `https://massgrave.dev/windows_ltsc_links`
  - *(Note: Pick the **IoT Enterprise LTSC 2024** `en-us` ISO, or download the `es-es` LTSC 2024 ISO and switch SKU to IoT LTSC via HWID—IoT LTSC has 10-year security support until 2034 and zero Copilot/Recall/Candy Crush bloat).*
- [ ] **`Fedora Workstation Live x86_64 ISO`** (any recent Fedora 44/45 Live ISO):
  - Needed so both SSDs are **unmounted** during the block-level clone (never `dd` a live mounted Btrfs root!).
- [ ] **Office LTSC 2024 Offline/C2R Installer** (Excel, Word, PowerPoint):
  - Grab `OfficeSetup.exe` (ProPlus / LTSC 2024) from: `https://gravesoft.dev/office_c2r_links`

### Flash Ventoy USB & Copy Both ISOs
```bash
# Identify the USB flash drive carefully (e.g. /dev/sdb — NOT nvme0n1!)
lsblk -d -o NAME,SIZE,MODEL,TRAN

# After extracting Ventoy tarball:
sudo ./Ventoy2Disk.sh -i -g /dev/sdX

# Copy both ISOs + OfficeSetup.exe onto the mounted "Ventoy" exFAT partition
```

---

## Phase 1 — Pre-Migration Backups

### 1.1 Local Fedora Sanity Sync
- [ ] Ensure `~/Dotfiles` changes and custom scripts (`~/.local/bin/iphone-auto-hotspot.py`, `~/.ssh`) are committed or backed up to your Homelab (`//10.42.1.147/fpatata`).

### 1.2 Back Up Important Documents Off the 500GB WD Black SN750 (Arch Linux)
Plug the **500GB WD Black SN750** into the E41-55 via the USB NVMe enclosure:

```bash
# 1. Identify the USB NVMe partition (usually /dev/sda2 for Arch LUKS)
lsblk -o NAME,SIZE,FSTYPE,MODEL

# 2. Unlock Arch LUKS & activate Patata LVM volume group
sudo cryptsetup open /dev/sdX2 arch_crypt
sudo vgchange -ay Patata

# 3. Mount Arch /home read-only and copy important files to Homelab (or ~/arch_backup)
sudo mkdir -p /mnt/arch_home
sudo mount -o ro /dev/Patata/home /mnt/arch_home

# Sync important folders to Compaq Homelab (229 GB free):
rsync -avhP /mnt/arch_home/fpatata/Documents/ fpatata@10.42.1.147:~/backup/arch_sn750/Documents/

# 4. Cleanly unmount and close before cloning
sudo umount /mnt/arch_home
sudo vgchange -an Patata
sudo cryptsetup close arch_crypt
```

---

## Phase 2 — Clone Fedora 45 (`256GB Samsung` $\to$ `500GB WD Black SN750`)

1. Reboot the Lenovo E41-55 into the **Ventoy USB** (`F12` at Lenovo boot logo) and launch the **Fedora Live ISO** (*Try Fedora*).
2. Keep the **500GB WD Black SN750** plugged into the fast USB 3.x port.
3. Open a terminal in the Live environment and **triple-check** drive names by model & size:

```bash
lsblk -d -o NAME,SIZE,MODEL,TRAN
# Verify which device is ~238.5G (Samsung internal) vs ~465.8G (WD Black SN750)
```

4. **Bit-for-bit clone** (`238.5 GiB` $\to$ `465.8 GiB`, takes ~5–7 minutes):

```bash
# REPLACE <SRC_256G> (e.g. nvme0n1) and <DST_500G> (e.g. sda) CAREFULLY!
sudo dd if=/dev/<SRC_256G> of=/dev/<DST_500G> bs=64M status=progress conv=fsync
sync
```

5. **Relocate backup GPT header & expand Partition 3 (LUKS + Btrfs) to the full 500 GB:**

```bash
# Fix GPT table to recognize full 500GB capacity and stretch partition 3 to 100%
sudo sgdisk -e /dev/<DST_500G>
sudo parted -s /dev/<DST_500G> resizepart 3 100%
sudo partprobe /dev/<DST_500G>

# Note: Partition 3 is /dev/sda3 if USB (or /dev/nvme0n1p3 if internal NVMe)
sudo cryptsetup open /dev/<DST_500G_PART3> fedora_clone
sudo cryptsetup resize fedora_clone

# Mount Btrfs and expand online to fill the entire 500GB LUKS container
sudo mkdir -p /mnt/clone
sudo mount /dev/mapper/fedora_clone /mnt/clone
sudo btrfs filesystem resize max /mnt/clone
df -h /mnt/clone

# Unmount cleanly
sudo umount /mnt/clone
sudo cryptsetup close fedora_clone
```

> **CRITICAL UUID RULE:** Because `dd` clones identical LUKS & Btrfs UUIDs, **UNPLUG the 500GB WD Black SN750 right now** and store it safely before proceeding! Never boot Linux with two identical Btrfs UUID drives attached simultaneously, and never run Windows Setup while your Linux drive is plugged in!

---

## Phase 3 — Install `Windows 11 IoT Enterprise LTSC 2024` on the 256GB Samsung SSD

- [ ] **Confirm the 500GB WD Black SN750 is physically unplugged** (only the internal `238.5 GB` Samsung SSD + Ventoy USB are connected).
- [ ] Boot Ventoy USB (`F12`) $\to$ select **`Windows 11 IoT Enterprise LTSC 2024`**.
- [ ] At *"Where do you want to install Windows?"*:
  - Delete all 3 old partitions on `Drive 0` (`600 MB`, `2 GB`, `235.9 GB`) until only **one single `Drive 0 Unallocated Space (238.5 GB)`** remains.
  - Select `Unallocated Space` and click **Next**.
- [ ] During first-boot OOBE wizard:
  - Create a clean **Local Account** for Dad (no Microsoft Account forced on IoT LTSC; if Wi-Fi is connected and it asks for corporate sign-in, click **Sign-in options $\to$ Domain join instead**).
  - Toggle **OFF** all telemetry, location tracking, ad ID, and diagnostic switches.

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
