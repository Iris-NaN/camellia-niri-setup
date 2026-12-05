# Camellia Niri Setup

[English](README.md) | [简体中文](README_zh.md)

Reproduce this Arch Linux Niri desktop on another computer with a self-contained,
auditable installer. The project is inspired by `niriconf`, but avoids cached
state, destructive uninstall steps, and machine-specific output names.

## Included software

- Graphical core: Niri, Kanshi, Dux Modular Shell (DMS), Fuzzel/Rofi, Kitty,
  portals and Polkit
- Login: SDDM with the bundled SilentSDDM theme
- Appearance: Layan Dark, Papirus Dark, Bibata cursor, Pywal dynamic colors
- Files: Nautilus, GVfs and Ark
- Browser: Firefox Developer Edition with Simplified Chinese language pack
- Input: Fcitx5 with Chinese addons
- Basics: NetworkManager, PipeWire, Bluetooth, clipboard, brightness, media,
  screenshots, power profiles, monitoring and common CLI utilities

Exact package lists live in `packages/official.txt` and `packages/aur.txt`.

## Install

This currently targets Arch Linux. Install `yay` or `paru` first because five
packages, including Pywal, come from the AUR. The installer installs the
`base-devel` prerequisite automatically.

```bash
git clone https://github.com/Iris-NaN/camellia-niri-setup.git
cd camellia-niri-setup
./scripts/verify.sh
./install.sh --dry-run
./install.sh
```

The installer backs up replaced user configuration under:

```text
~/Backups/camellia-niri-setup/<timestamp>/
```

It also backs up the SDDM and locale files before system deployment.

Useful partial modes:

```bash
./install.sh --packages-only
./install.sh --configs-only
./install.sh --no-system
./install.sh --no-sddm-theme
./install.sh --locale zh_CN.UTF-8
./install.sh --replace-configs
```

The default is deliberately conservative:

- The existing system locale is preserved unless `--locale` is provided.
- Existing managed config directories are merged after backup. Use
  `--replace-configs` for an exact replacement.
- Use `--no-sddm-theme` to keep the current login theme.
- Niri-specific user services are linked to `niri.service`; they do not start
  inside Plasma or a text login.
- AUR package failures are reported but do not prevent user configs, SDDM, or
  system services from being deployed. Features that depend on those packages,
  such as dynamic colors, screen locking, or the power menu, may be unavailable.

If GitHub downloads used by AUR packages are blocked, pass a trusted HTTPS
proxy to the installer. Both spellings are set because Git and curl may consult
different environment variables:

```bash
https_proxy=http://127.0.0.1:7890 \
HTTPS_PROXY=http://127.0.0.1:7890 \
./install.sh
```

Inside a VM, `127.0.0.1` is the guest itself. If the proxy runs on the libvirt
host, use the host-side bridge address instead (commonly `192.168.122.1`) and
make sure the proxy listens on that interface. Restrict it to the VM network;
do not expose an unauthenticated proxy on other interfaces.

Do not disable TLS verification or replace PKGBUILD source URLs with an
untrusted download proxy. AUR source hashes and signatures should still be
verified normally.

## QEMU/KVM virtual machines

Niri requires a working hardware EGL/GBM renderer and deliberately rejects
llvmpipe/softpipe software EGL renderers. For a libvirt VM, use a Virtio video
device with 3D acceleration and enable OpenGL on the SPICE display. With the VM
shut down, the equivalent commands are:

```bash
virt-xml VM_NAME --edit --video model.acceleration.accel3d=yes
virt-xml VM_NAME --edit --graphics gl.enable=yes,listen=none
```

Fully power the guest off and start it again; rebooting only the guest kernel
does not recreate the virtual GPU. Recent libvirt versions record the selected
Virtio frontend in a `device` attribute. For an existing VM, inspect the
inactive XML:

```bash
virsh dumpxml --inactive VM_NAME
```

If the accelerated video model is still recorded as `device='virtio-vga'`,
change that attribute to `device='virtio-vga-gl'` with `virsh edit VM_NAME`,
while keeping `<acceleration accel3d='yes'/>`. After starting the VM, verify the
guest kernel rather than trusting the checkbox alone:

```bash
journalctl -b -k | grep -E 'features:|cap sets'
```

A working VirGL device reports `features: +virgl` and at least one capability
set. `features: -virgl` means QEMU still created a 2D-only Virtio GPU.

The host needs QEMU, Mesa and `virglrenderer`. If the Niri journal contains
`software EGL renderers are skipped` or `no allocator available for device`,
the VM is still using software rendering. Some framebuffer screenshot tools
show a black image with SPICE GL even when virt-manager displays the desktop
correctly.

## Display layout and hotplug

Kanshi starts with the Niri session and reads `~/.config/kanshi/config`. Its
portable fallback enables every connected output while leaving mode, position,
scale, transform, VRR, and HDR to Niri. No output names or machine-specific
values are baked into the default configuration.

Useful commands:

```bash
niri msg outputs         # connector names and monitor descriptions
kanshictl status         # active Kanshi profile
kanshictl reload         # reload after editing ~/.config/kanshi/config
```

For a fixed desk, add a specific profile above the `fallback` profile in
`~/.config/kanshi/config`. Kanshi chooses the first profile that covers every
currently connected output, so docked and undocked setups can coexist.
Prefer stable manufacturer/model/serial descriptions when connector names
change.

`profiles/outputs-external-top-internal-bottom.kdl` is still available as a
static Niri-only alternative for a permanently wired external display above
the internal panel. Use either a Kanshi profile or static Niri output blocks
for the same output properties, not both.

The power-saver configuration is generated from the main Niri configuration
automatically.

## Input method

`config`, `profile` and `conf/*.conf` under `~/.config/fcitx5` are deployed with
this repository. Rime is the primary input method and `Super+Space` toggles
Chinese/English. `ShareInputState=All` and
`resetStateWhenFocusIn=No` keep one activation/IM state across windows. On
Wayland, do **not** force `GTK_IM_MODULE=fcitx` or `QT_IM_MODULE=fcitx`:
those modules create a separate fcitx input context per application, so Ark,
Kasts and Firefox can each keep a different current IM. Both variables are
therefore removed from the niri environment and `/etc/environment`; GTK/Qt use
text-input-v3, while `XMODIFIERS=@im=fcitx` still covers XWayland. Log out and
back in once after changing this, because running applications keep their old
environment.
The bare `Shift_L` alt trigger is disabled (`AltTriggerKeys=`) because a stray
Shift tap otherwise activates the default input method; `Super+Space` still
switches deliberately.
The candidate window uses the `plasma` theme and the `Maple Mono NF CN` font
(`ttf-maplemono-nf-cn-unhinted` from archlinuxcn; it falls back to the default
font when missing). Rime's user dictionary and install data (~237M) are not
included and live in `~/.local/share/fcitx5`.

## Hardware adaptation

- The low-battery service is installed only when a battery is detected, and it
  discovers the UPower battery path instead of assuming `BAT0` or `BAT1`.
- Laptop backlights use `brightnessctl`; external monitors use `ddcutil`.
- For multiple DDC/CI monitors, set `DDCUTIL_DISPLAY` to the desired ddcutil
  display number before invoking the brightness helper.
- Battery and backlight indicators hide themselves when the corresponding
  hardware is unavailable.

For the machine these dotfiles were tuned on, `docs/hardware.en.md` records the
drivers in use, the kernel command line, the wireless regulatory domain setup and
the hardware limitations that cannot be fixed from the configuration side.

## Lock screen and idle behaviour

`Mod+L` runs the `dms-lock.sh` helper, which asks DMS to lock the session and
power the monitors off (falling back to `swaylock` when the shell is not running),
so the desktop is never visible without the lock screen. Niri powers the monitors
back on as soon as the session receives input or is unlocked.

The `swayidle` service mirrors that behaviour:

- `timeout 600` runs the same `dms-lock.sh`, `timeout 900` turns the monitors off.
- `before-sleep` turns the monitors off before suspending.

## Wallpapers and dynamic colors

Put wallpapers in `~/Pictures/Wallpapers`. One default image is bundled. Static
JPG/JPEG/PNG wallpapers are supported; animated GIF wallpapers are intentionally
omitted along with the `mpvpaper` dependency. The existing Pywal workflow
remains the color source. The installer recreates its Kitty and Rofi
links for the target user's home, and `pywal.sh` also regenerates the DMS
custom theme so the shell and applications share one palette. It refreshes
the complete btop theme whenever the wallpaper palette changes.

`pywal.sh` also runs `sddm_theme.sh`: it copies the current wallpaper into
SilentSDDM's `backgrounds/` directory and rewrites the theme config with
Pywal's background, foreground and accent colours. The login screen therefore
matches the desktop palette and opens straight on the password field instead of
the greeter's "Press any key" screen. The installed theme has to be owned by the
target user; `deploy-system-config.sh` chowns it after copying.
Preview SilentSDDM in the current session with the Qt6 greeter:
`QT_QPA_PLATFORM=xcb sddm-greeter-qt6 --test-mode --theme /usr/share/sddm/themes/SilentSDDM`.

Application themes are owned by **DMS**, not written directly by Pywal:

- DMS's built-in GTK, Qt5ct, Qt6ct, Kcolorscheme and kitty templates generate
  the files from the active DMS theme;
- `qt5ct/qt6ct` use
  `color_scheme_path=~/.local/share/color-schemes/DankMatugen.colors` with
  `style=Fusion`;
- GTK reads `dank-colors.css` through an import, and kitty includes
  `dank-theme.conf`;
- the **Apply GTK colors / Apply Qt colors** buttons work: they point the
  applications at those files, while Matugen generates the contents.
- Qt6 needs the official `qt6ct` package (`qt6ct-kde` 0.11-8 does not apply
  palettes with Qt 6.12); Qt5/Qt6 both use the palette-only Breeze style
  (`breeze` + `breeze5`) so colours still come from the DMS scheme;
- `dms-qt-scheme.path` watches `DankMatugen.colors` and prepends the
  `[ColorScheme]` block from the qt5ct palette. qt5ct/qt6ct need that block to
  apply the palette, while KDE applications read the inline `[Colors:*]`
  sections in `kdeglobals`; the same helper refreshes those inline sections
  from the DMS scheme, so Ark, KDE Connect and Kasts follow theme changes.
- GTK3 uses adw-gtk3: install `adw-gtk-theme` and press **Apply GTK colors**
  once so DMS copies and patches the theme; `dms-gtk-adw.path` re-patches those
  copies whenever the DMS theme changes. GTK4 reads the `dank-colors.css`
  import in `gtk-4.0/gtk.css`.
- DeepSeek Harness Desktop follows DMS through Omarchy's palette bridge:
  `dms-qt-scheme.sh` writes `~/.local/state/omarchy/current/theme/colors.toml`,
  and DSH's Appearance preference is `system`. Restart DSH once after the first
  setup so its Electron host starts watching the palette.

`pywal.sh` exports `DMS_APP_THEMES=1`, which skips Pywal's own GTK/Qt/Kvantum
writers. The chain is `wallpaper → Pywal → DMS custom theme → DMS app
templates`, so switching to another DMS theme later also retints GTK, Qt and
kitty. Qt applications need a restart to pick up a new palette; DMS sends
`SIGUSR1` to running kitty instances.
niri's focus-ring/border colours come from the DMS-generated
`~/.config/niri/dms/colors.kdl`; `dms-niri-colors.path` reloads niri when that
file changes, so focus colours follow wallpaper and DMS theme changes. When
`.current_mode` is empty or unknown, `pywal.sh` regenerates the palette as dark
instead of silently keeping the old `colors.json` and DMS theme.
DMS renders the wallpaper itself (swaybg is no longer started). `set-wallpaper.sh`
hands the file to DMS with `dms ipc call wallpaper set`, and `dms-wallpaper.path`
watches DMS's `session.json` so changing the wallpaper in DMS settings or from
the desktop context menu updates the pywal palette and DMS theme as well.

Note: kitty's ANSI colours come from DMS's derived `dank16` palette, not from
Pywal's raw ANSI values. Palette-inject (`{{pywal.*}}`) is still configured but
user templates are disabled; using it requires the DMS patch that runs injection
for custom themes.

## What is intentionally excluded

- Generated Pywal and thumbnail caches
- Git history and old configuration backups
- Browser profiles, cookies, passwords and personal data
- Current battery state and hardware identifiers
- Hard-coded monitor names and positions

## Verification

Run `./scripts/verify.sh`. It checks every shell script, verifies that referenced
Niri helper scripts exist, regenerates the power-saver config, validates both KDL
files when `niri` is installed, and validates the Kanshi profile when `kanshi` is
installed.

Run `./scripts/verify-drivers.sh` to check the machine itself. It is read-only:
nothing is loaded, unloaded or reconfigured, and a section is skipped when the
matching hardware or tool is missing. It reports the driver behind the GPU,
wireless and backlight devices, plus the regulatory domain, bluetooth, audio,
camera, touchpad, sensors and CPU frequency scaling, and it fails when a driver
is missing or the kernel reports a firmware load failure.
