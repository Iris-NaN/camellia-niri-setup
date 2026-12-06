# Niri `is-maximized-to-edges` matcher

This is a local niri patch used by the DMS setup to draw a 2px border only
around windows maximized with `maximize-window-to-edges` (Mod+M). Ordinary
windows have no border.

The patch adds a window-rule matcher:

```kdl
window-rule {
    match is-maximized-to-edges=true
    border {
        width 2
    }
}
```

## Build

```bash
git clone --depth 1 --branch v26.04 https://github.com/niri-wm/niri.git
cd niri
git am /path/to/camellia-niri-setup/patches/niri-is-maximized-to-edges.patch
cargo build --release --bin niri
```

## Test before replacing the system binary

```bash
./target/release/niri validate -c /path/to/maximized-border.kdl
```

The unpatched `/usr/bin/niri` rejects `is-maximized-to-edges`; the patched
binary should accept it.

## Install for a session test

Back up the package-owned binary first:

```bash
sudo cp -a /usr/bin/niri /usr/bin/niri.pkg-backup
sudo install -m755 target/release/niri /usr/bin/niri
```

Then log out and back in. To revert:

```bash
sudo cp -a /usr/bin/niri.pkg-backup /usr/bin/niri
```

A package update will overwrite `/usr/bin/niri`, so either keep a local
package, an `IgnorePkg` entry, or rebuild after updates.

## DMS include order

The rule must come after DMS's color/layout includes:

```kdl
include "dms/layout.kdl"
include "dms/colors.kdl"
include "dms/binds.kdl"
include "conf.d/maximized-border.kdl"
```

Remove the old global 2px workaround (`conf.d/window-border.kdl`) after
switching to this matcher.

## Verify

- Normal window: no border.
- `Mod+M`: 2px border appears.
- `Mod+F` (`maximize-column`): no border.
- fullscreen: no border (verify).
- In overview: border hidden/does not interfere.
