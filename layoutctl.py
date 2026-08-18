#!/usr/bin/python3
"""List and update Omarchy's configured XKB layouts."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


PLUGIN_MARKER = "Managed by omarchy-keyboard-layouts"
LAYOUT_CODE = re.compile(r"[A-Za-z0-9_-]+")


def run(*command):
    return subprocess.run(command, text=True, capture_output=True, check=True)


def parse_choices(text):
    choices = []
    current = None
    in_layouts = False

    def add_current():
        if current and current.get("variant") == "" and current.get("layout"):
            choices.append({
                "value": current["layout"],
                "label": current.get("description") or current["layout"],
                "description": current["layout"],
            })

    for line in str(text or "").splitlines():
        if line == "layouts:":
            in_layouts = True
            continue
        if not in_layouts:
            continue
        match = re.match(r"^- layout: ['\"]?([^'\"]+)['\"]?$", line)
        if match:
            add_current()
            current = {"layout": match.group(1)}
            continue
        if line and not line.startswith(" "):
            break
        field = re.match(r"^  (variant|description): (.*)$", line)
        if field and current is not None:
            current[field.group(1)] = field.group(2).strip("'\"")
    add_current()

    seen = set()
    return [choice for choice in choices
            if not (choice["value"] in seen or seen.add(choice["value"]))]


def current_layouts():
    data = json.loads(run("hyprctl", "getoption", "input:kb_layout", "-j").stdout)
    return [value.strip() for value in str(data.get("str", "")).split(",") if value.strip()]


def config_path():
    config = Path.home() / ".config" / "hypr"
    try:
        lua = "configProvider: lua" in run("hyprctl", "systeminfo").stdout
    except (OSError, subprocess.CalledProcessError):
        lua = (config / "hyprland.lua").exists()
    return config / ("input.lua" if lua else "input.conf"), lua


def replace_layouts(text, value, lua):
    if lua:
        pattern = re.compile(r"^(\s*kb_layout\s*=\s*)(['\"])(.*?)(\2)(\s*,?.*)$", re.MULTILINE)
        updated, count = pattern.subn(
            lambda match: match.group(1) + match.group(2) + value + match.group(2) + match.group(5),
            text,
            count=1,
        )
        if count:
            return updated
        return text.rstrip() + (
            f'\n\n-- {PLUGIN_MARKER}\n'
            f'hl.config({{ input = {{ kb_layout = "{value}" }}, }})\n'
        )

    pattern = re.compile(r"^(\s*kb_layout\s*=\s*)[^#\n]+", re.MULTILINE)
    updated, count = pattern.subn(lambda match: match.group(1) + value, text, count=1)
    if count:
        return updated
    return text.rstrip() + f"\n\n# {PLUGIN_MARKER}\ninput {{\n  kb_layout = {value}\n}}\n"


def atomic_write(path, content, mode):
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(descriptor, "w") as output:
            output.write(content)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def set_layouts(value):
    layouts = [item.strip() for item in value.split(",") if item.strip()]
    if not layouts or len(layouts) != len(set(layouts)) or any(not LAYOUT_CODE.fullmatch(item) for item in layouts):
        raise ValueError("Choose one or more unique keyboard layouts.")

    choices = parse_choices(run("xkbcli", "list", "--load-exotic").stdout)
    available = {choice["value"] for choice in choices}
    unknown = [item for item in layouts if item not in available]
    if unknown:
        raise ValueError("Unknown keyboard layout: " + ", ".join(unknown))

    path, lua = config_path()
    original = path.read_text()
    mode = path.stat().st_mode
    updated = replace_layouts(original, ",".join(layouts), lua)
    backup = path.with_name(path.name + ".bak.keyboard-layouts")
    shutil.copy2(path, backup)
    atomic_write(path, updated, mode)

    try:
        run("hyprctl", "reload")
        errors = run("hyprctl", "configerrors").stdout.strip()
        if errors:
            raise RuntimeError(errors)
    except Exception:
        atomic_write(path, original, mode)
        subprocess.run(["hyprctl", "reload"], capture_output=True)
        raise


def self_test():
    sample = """layouts:
- layout: 'us'
  variant: ''
  brief: 'en'
  description: English (US)
- layout: 'us'
  variant: 'intl'
  brief: 'en'
  description: English (intl.)
- layout: 'il'
  variant: ''
  brief: 'he'
  description: Hebrew
options:
"""
    assert parse_choices(sample) == [
        {"value": "us", "label": "English (US)", "description": "us"},
        {"value": "il", "label": "Hebrew", "description": "il"},
    ]
    assert 'kb_layout = "us,il",' in replace_layouts('    kb_layout = "us",\n', "us,il", True)
    assert "kb_layout = us,il" in replace_layouts("  kb_layout = us\n", "us,il", False)
    print("layoutctl.py: self-check passed")


def main():
    if sys.argv[1:] == ["--self-test"]:
        self_test()
        return 0
    if sys.argv[1:] == ["list"]:
        print(json.dumps({"layouts": current_layouts()}, separators=(",", ":")))
        return 0
    if sys.argv[1:] == ["choices"]:
        print(json.dumps(parse_choices(run("xkbcli", "list", "--load-exotic").stdout), separators=(",", ":")))
        return 0
    if len(sys.argv) == 3 and sys.argv[1] == "set":
        set_layouts(sys.argv[2])
        return 0
    print("usage: layoutctl.py list | choices | set LAYOUTS", file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError, json.JSONDecodeError) as error:
        print(f"Could not update keyboard layouts: {error}", file=sys.stderr)
        raise SystemExit(1)
