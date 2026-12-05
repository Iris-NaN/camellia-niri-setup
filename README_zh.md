# Camellia Niri Setup

[English](README.md) | [简体中文](README_zh.md)

使用一个自包含、可审计的安装程序，在另一台电脑上复现这套 Arch Linux Niri
桌面环境。本项目受 `niriconf` 启发，但避免了缓存状态、破坏性的卸载步骤以及
与特定机器绑定的输出设备名称。

## 包含的软件

- 图形环境核心：Niri、Kanshi、Dux Modular Shell（DMS）、Fuzzel/Rofi、Kitty、
  门户组件和 Polkit
- 登录管理：SDDM，以及项目内附带的 SilentSDDM 主题
- 外观：Layan Dark、Papirus Dark、Bibata 光标和 Pywal 动态配色
- 文件管理：Nautilus、GVfs 和 Ark
- 浏览器：Firefox Developer Edition，以及简体中文语言包
- 输入法：Fcitx5，以及中文输入相关组件
- 基础组件：NetworkManager、PipeWire、蓝牙、剪贴板、亮度、媒体控制、截图、
  电源配置、系统监控和常用命令行工具

完整的软件包列表位于 `packages/official.txt` 和 `packages/aur.txt`。

## 安装

目前仅面向 Arch Linux。请先安装 `yay` 或 `paru`，因为有五个软件包
（包括 Pywal）来自 AUR。安装程序会自动安装 AUR 构建所需的 `base-devel`。

```bash
git clone https://github.com/Iris-NaN/camellia-niri-setup.git
cd camellia-niri-setup
./scripts/verify.sh
./install.sh --dry-run
./install.sh
```

安装程序会将被替换的用户配置备份到：

```text
~/Backups/camellia-niri-setup/<timestamp>/
```

部署系统配置之前，它也会备份 SDDM 和区域设置文件。

常用的部分安装模式：

```bash
./install.sh --packages-only
./install.sh --configs-only
./install.sh --no-system
./install.sh --no-sddm-theme
./install.sh --locale zh_CN.UTF-8
./install.sh --replace-configs
```

默认行为有意保持保守：

- 除非明确提供 `--locale`，否则保留现有系统区域设置。
- 受管理的配置目录会先备份，再与现有内容合并。如需精确替换，请使用
  `--replace-configs`。
- 使用 `--no-sddm-theme` 保留当前登录主题。
- Niri 专用的用户服务绑定到 `niri.service`，不会在 Plasma 会话或纯文本登录中
  启动。
- AUR 软件包安装失败时会给出警告，但不会阻止用户配置、SDDM 和系统服务
  继续部署；动态配色、锁屏或电源菜单等依赖这些包的功能可能不可用。

如果 AUR 软件包使用的 GitHub 下载被阻断，可以为安装程序传入可信的 HTTPS
代理。Git 和 curl 可能读取不同的环境变量，因此同时设置两种写法：

```bash
https_proxy=http://127.0.0.1:7890 \
HTTPS_PROXY=http://127.0.0.1:7890 \
./install.sh
```

在虚拟机中，`127.0.0.1` 指向客体自身。如果代理运行在 libvirt 宿主机上，应改用
宿主机的网桥地址（通常是 `192.168.122.1`），并让代理监听该接口。请将访问范围
限制在虚拟机网络内，不要在其他接口上暴露无需认证的代理。

不要关闭 TLS 验证，也不要随意把 PKGBUILD 的源码地址替换为不可信的下载代理；
AUR 源码仍应正常通过哈希值或签名验证。

## QEMU/KVM 虚拟机

Niri 需要可用的硬件 EGL/GBM 渲染器，并且会主动拒绝 llvmpipe/softpipe 软件 EGL
渲染器。使用 libvirt 虚拟机时，请选择 Virtio 显卡、开启 3D 加速，并为 SPICE
显示开启 OpenGL。虚拟机关机后，可用以下等价命令配置：

```bash
virt-xml VM_NAME --edit --video model.acceleration.accel3d=yes
virt-xml VM_NAME --edit --graphics gl.enable=yes,listen=none
```

修改后应将客体完整关机再启动；只重启客体内核不会重新创建虚拟显卡。较新的
libvirt 会在 `device` 属性中记录实际选择的 Virtio 前端。对于既有虚拟机，先检查
非活动 XML：

```bash
virsh dumpxml --inactive VM_NAME
```

如果启用加速后的显卡模型仍记录为 `device='virtio-vga'`，请用
`virsh edit VM_NAME` 将该属性改为 `device='virtio-vga-gl'`，同时保留
`<acceleration accel3d='yes'/>`。启动虚拟机后，应验证客体内核，而不是只相信
管理器里的 3D 复选框：

```bash
journalctl -b -k | grep -E 'features:|cap sets'
```

正常工作的 VirGL 设备会显示 `features: +virgl`，并且至少有一个 capability set；
`features: -virgl` 表示 QEMU 仍然创建了仅支持 2D 的 Virtio GPU。

宿主机需要安装 QEMU、Mesa 和 `virglrenderer`。如果 Niri 日志出现
`software EGL renderers are skipped` 或 `no allocator available for device`，说明
虚拟机仍在使用软件渲染。启用 SPICE GL 后，一些传统 framebuffer 截图工具会截到
黑图，即使 virt-manager 中的实际桌面显示正常。

## 显示器布局与热插拔

Kanshi 会随 Niri 会话启动，并读取 `~/.config/kanshi/config`。默认的便携配置会
启用所有已连接显示器，但把模式、位置、缩放、旋转、VRR 和 HDR 留给 Niri 自动
布局，因此没有写死任何输出设备名称或机器相关参数。

常用命令：

```bash
niri msg outputs         # 查看连接器名称和显示器描述
kanshictl status         # 查看当前生效的 Kanshi profile
kanshictl reload         # 修改 ~/.config/kanshi/config 后重新加载
```

需要固定工位时，在 `fallback` profile 之前添加具体 profile。Kanshi 会使用第一个
完整覆盖当前所有已连接输出的 profile，因此可以同时定义扩展屏和合盖等场景。
若连接器名称可能变化，优先使用稳定的“厂商 型号 序列号”描述。

`profiles/outputs-external-top-internal-bottom.kdl` 仍作为“外接屏在上、内置屏在
下”的静态 Niri 配置参考。不要同时对同一输出属性使用 Kanshi profile 和静态 Niri
输出配置块。

节能配置会自动根据主配置生成。

## 输入法

`~/.config/fcitx5` 下的 `config`、`profile` 和 `conf/*.conf` 随仓库部署：主输入法
是 Rime，`Super+Space` 切换中/英；`ShareInputState=All` 配合
`resetStateWhenFocusIn=No` 让所有窗口共用同一套激活/输入法状态。

Wayland 下**不要**强制 `GTK_IM_MODULE=fcitx` 或 `QT_IM_MODULE=fcitx`：
这两个模块会让每个应用各有一个 fcitx 输入上下文，导致 Ark、Kasts、Firefox
各自保留不同的当前输入法。现在这两个变量已从 niri 环境和 `/etc/environment`
移除，GTK/Qt 走 text-input-v3；XWayland 仍由 `XMODIFIERS=@im=fcitx` 覆盖。
修改后必须注销并重新登录一次，已运行程序仍保留旧环境。
裸 `Shift_L` alt trigger 已关闭（`AltTriggerKeys=`），避免单按 Shift 意外切到
默认输入法；`Super+Space` 仍正常切换。
候选框使用 `plasma` 主题和
`Maple Mono NF CN` 字体（来自 archlinuxcn 的 `ttf-maplemono-nf-cn-unhinted`，
未安装时会回退到系统默认字体）。Rime 的用户词库和安装数据（约 237M）不在仓库内，
保存在 `~/.local/share/fcitx5`。

## 硬件适配

- 只有检测到电池时才会安装低电量服务；它会自动发现 UPower 电池路径，而不是
  假定设备名为 `BAT0` 或 `BAT1`。
- 笔记本背光使用 `brightnessctl`；外接显示器使用 `ddcutil`。
- 使用多个 DDC/CI 显示器时，请在调用亮度辅助脚本前，将 `DDCUTIL_DISPLAY`
  设置为目标显示器的 ddcutil 编号。
- 对应硬件不可用时，电池和背光指示器会自动隐藏。

这套配置所针对的机器，其驱动、内核命令行、无线法规域设置以及无法从配置层面
解决的硬件限制，记录在 `docs/hardware.md` 中。

## 锁屏与空闲行为

`Mod+L` 会调用 `dms-lock.sh`：由 DMS 锁定会话并关闭显示器（DMS 没在运行时回退到
`swaylock`），因此未锁定的桌面不会出现在屏幕上。只要会话收到输入或解除锁定，
Niri 就会自动重新点亮显示器。

`swayidle` 服务采用同样的策略：

- `timeout 600` 调用同一个 `dms-lock.sh`，`timeout 900` 关闭显示器。
- `before-sleep` 在挂起前关闭显示器。

## 壁纸和动态配色

将壁纸放入 `~/Pictures/Wallpapers`。项目内附带一张默认图片。支持 JPG/JPEG/PNG
静态壁纸；为了去掉 `mpvpaper` 依赖，默认不再支持动态 GIF 壁纸。现有的 Pywal 工作流
仍然作为配色来源。安装程序会在目标用户的主目录中重新创建 Kitty 和 Rofi
的相关链接；`pywal.sh` 还会同步生成 DMS 的自定义主题，让壳与应用共用一套配色，
并在壁纸变化时刷新完整的 btop 主题。

`pywal.sh` 还会调用 `sddm_theme.sh`：把当前壁纸复制进 SilentSDDM 的
`backgrounds/`，并用 pywal 的底色、前景和强调色重写主题配置。登录页因此和桌面
保持同一套配色，并且开机直接进入密码输入（不再先显示 “Press any key” 假锁屏）。
主题目录需要在部署时属于当前用户，`deploy-system-config.sh` 会在复制后 chown。
SilentSDDM 可以在当前会话里用 Qt6 greeter 预览：
`QT_QPA_PLATFORM=xcb sddm-greeter-qt6 --test-mode --theme /usr/share/sddm/themes/SilentSDDM`。

应用主题由 **DMS** 负责，而不是 pywal 直接写 GTK/Qt：

- DMS 内置的 GTK、Qt5ct、Qt6ct、Kcolorscheme、kitty 模板从当前 DMS 主题生成文件；
- `qt5ct/qt6ct` 的 `color_scheme_path` 指向
  `~/.local/share/color-schemes/DankMatugen.colors`，`style=Fusion`；
- GTK 通过 `dank-colors.css` 的 import 取色，kitty include `dank-theme.conf`；
- 设置里的 **Apply GTK colors / Apply Qt colors** 现在可以正常使用——它们只负责把
  应用指到这些文件，文件本身由 Matugen 模板生成。
- Qt6 需要官方 `qt6ct` 包（`qt6ct-kde` 0.11-8 在 Qt 6.12 下无法应用调色板）；
  Qt5/Qt6 都使用只提供造型的 Breeze 风格（`breeze` + `breeze5`），颜色仍来自 DMS scheme；
- `dms-qt-scheme.path` 监听 DMS 的 `DankMatugen.colors`，把 qt5ct 的 `[ColorScheme]`
  段补进去；KDE 应用还会读 `kdeglobals` 里的内联 `[Colors:*]`，同一脚本会把这些
  段也从 DMS scheme 刷新，所以 Ark、KDE Connect、Kasts 都能跟随主题。
- GTK3 走 adw-gtk3：安装 `adw-gtk-theme`，点一次 **Apply GTK colors** 让 DMS 复制并
  补丁主题；`dms-gtk-adw.path` 会在 DMS 主题变化后自动重新补丁这些副本。GTK4 通过
  `gtk-4.0/gtk.css` 里的 `dank-colors.css` import 取色。
- DeepSeek Harness Desktop 通过 Omarchy 调色板桥跟随 DMS：
  `dms-qt-scheme.sh` 写入 `~/.local/state/omarchy/current/theme/colors.toml`，
  DSH 的 Appearance 偏好设为 `system`。首次配置后重启一次 DSH，让 Electron
  主进程开始监听这个调色板。

`pywal.sh` 会导出 `DMS_APP_THEMES=1`，跳过 pywal 自己的 GTK/Qt/Kvantum 写入。因此
换壁纸时链路是 `壁纸 → pywal → DMS 自定义主题 → DMS 应用模板`；以后在 DMS 里直接
切换主题，GTK/Qt/kitty 也会一起跟着变。Qt 应用需要重启才能拿到新配色；kitty 现有
窗口由 DMS 发送 `SIGUSR1` 重载。
niri 的焦点环/边框颜色来自 DMS 生成的 `~/.config/niri/dms/colors.kdl`；
`dms-niri-colors.path` 会在该文件更新后自动 reload niri，所以换壁纸或切换 DMS
主题时焦点颜色也会跟着变。`pywal.sh` 在 `.current_mode` 为空/未知时按暗色刷新
调色板，避免换壁纸后 `colors.json` 和 DMS 主题文件不更新。
壁纸画面由 DMS 自己渲染（不再启动 swaybg）。`set-wallpaper.sh` 通过
`dms ipc call wallpaper set` 把壁纸交给 DMS；`dms-wallpaper.path` 监听 DMS 的
`session.json`，在 DMS 设置或桌面右键菜单里换壁纸后会自动同步 pywal 调色板和
DMS 主题。

注意：kitty 的 ANSI 色使用 DMS 派生的 `dank16` 调色板，而不是 pywal 的原始 ANSI 值。
`palette-inject` 仍保留（`{{pywal.*}}` 命名空间），但默认不启用用户模板；若要使用它，
需要 DMS 在自定义主题下执行注入的补丁。

## 有意排除的内容

- 生成的 Pywal 缓存和缩略图缓存
- Git 历史和旧配置备份
- 浏览器配置文件、Cookie、密码和个人数据
- 当前电池状态和硬件标识符
- 写死的显示器名称和位置

## 验证

运行 `./scripts/verify.sh`。它会检查所有 Shell 脚本，确认引用的 Niri 辅助脚本
存在，重新生成节能配置，并在已安装 `niri` 时验证两个 KDL 文件、在已安装
`kanshi` 时验证 Kanshi profile。

运行 `./scripts/verify-drivers.sh` 可以体检本机硬件驱动。该脚本**只读**：不会加载、
卸载或修改任何配置；对应硬件或工具不存在时会跳过该小节。它会报告 GPU、无线网卡、
背光所用驱动，以及法规域、蓝牙、音频、摄像头、触摸板、传感器和 CPU 调频状态；
当驱动缺失或内核报告固件加载失败时以非零状态退出。
