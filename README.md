# Keyboard Layouts for Omarchy

![Keyboard Layouts for Omarchy](assets/hero.png)

An Omarchy Quattro bar plugin for switching and managing Hyprland keyboard
layouts. Left-click the language indicator to switch; right-click it to add or
remove layouts through a searchable panel.

## Install

The plugin uses Omarchy's system Python, `hyprctl`, and `xkbcli`; no additional
packages are required on Omarchy.

```bash
omarchy plugin add https://github.com/NitzanSelwyn/omarchy-keyboard-layouts.git --enable --yes
omarchy bar move io.github.nitzanselwyn.keyboard-layouts --section right
```

To update later, run
`omarchy plugin update io.github.nitzanselwyn.keyboard-layouts --yes`.

Applying a change updates `~/.config/hypr/input.lua` on current Omarchy systems
or `~/.config/hypr/input.conf` on legacy systems, then validates the Hyprland
configuration. The previous file is saved beside it with the suffix
`.bak.keyboard-layouts`; a failed reload is rolled back automatically.

## Remove

```bash
omarchy plugin remove io.github.nitzanselwyn.keyboard-layouts --yes
```

Removing the plugin leaves the layouts you selected in Hyprland's input
configuration.

## Check

```bash
node tests/model.test.js
/usr/bin/python3 layoutctl.py --self-test
omarchy plugin validate .
qmllint -I "$OMARCHY_PATH/shell" BarWidget.qml Panel.qml
```

The bar indicator is derived from Omarchy's MIT-licensed built-in keyboard
layout widget. This plugin is unofficial.
