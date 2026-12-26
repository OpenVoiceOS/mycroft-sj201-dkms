#!/usr/bin/env python3
"""Compare the tables and blocks of README.md and docs/ with the source files."""
import ast
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
failures = []


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def same(what, documented, source):
    if documented == source:
        print(f"ok: {what}")
    else:
        failures.append(f"{what}\n  docs:   {documented}\n  source: {source}")


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []


def table(page, *header):
    """Rows of the table of `page` whose header starts with `header`, without backticks."""
    lines = read(page).splitlines()
    for i, line in enumerate(lines):
        if cells(line)[:len(header)] == list(header):
            rows = []
            for row in lines[i + 2:]:
                if not row.startswith("|"):
                    break
                rows.append([c.replace("`", "") for c in cells(row)])
            return rows
    failures.append(f"{page}: no table with the header {header}")
    return []


driver = read("driver/leds-sj201.c")
defines = dict(re.findall(r"^#define (\w+)\s+(\d+)\b", driver, re.M))

# patterns
descs = re.findall(r'\[PAT_\w+\] = \{ "([a-z-]+)", (render_\w+), (true|false) \}', driver)
bodies = dict(re.findall(r"^static void (render_\w+)\([^)]*\)\n\{\n(.*?)^\}", driver, re.M | re.S))


def colours(body):
    if "render_level(" in body:
        return "color, color2"
    first = "sj201_set_led(" in body or re.search(r"ring->color\b", body)
    second = re.search(r"ring->color2\b", body)
    return "color, color2" if first and second else "color" if first else "-"


names = [name for name, _, _ in descs]
same("pattern table", [r[:3] for r in table("docs/patterns.md", "Pattern", "Animated", "Colors")],
     [[name, "yes" if animated == "true" else "no", colours(bodies.get(fn, ""))]
      for name, fn, animated in descs])
same("pattern list in docs/index.md", re.search(r"```text\nready\n(.*)\n```", read("docs/index.md"))[1],
     " ".join(names))
for page in ("README.md", "docs/index.md", "docs/patterns.md"):
    same(f"pattern count in {page}", set(re.findall(r"(\d+) patterns", read(page))), {str(len(names))})

# sysfs files and module options
attrs = dict((name, "read, write" if kind == "RW" else "read")
             for kind, name in re.findall(r"^static DEVICE_ATTR_(RW|RO)\((\w+)\);", driver, re.M))
files = table("docs/patterns.md", "File", "Access")
same("sysfs files and access", {r[0]: r[1] for r in files}, attrs)
boot_color = re.search(r"boot_color = 0x([0-9a-f]{6});", driver)[1]
value_max = re.search(r"if \(value > (\d+)\)", driver)[1]
brightness_max = re.search(r"if \(brightness > (\d+)\)", driver)[1]
rows = {r[0]: r[2:4] for r in files}
same("period range and default", rows.get("pattern_period_ms"),
     [f"{defines['PERIOD_MIN_MS']} to {defines['PERIOD_MAX_MS']}", defines["PERIOD_DEFAULT_MS"]])
same("brightness range and default", rows.get("pattern_brightness"),
     [f"0 to {brightness_max}", re.search(r"ring->brightness = (\d+);", driver)[1]])
same("value range and default", rows.get("pattern_value"), [f"0 to {value_max}", "0"])
same("color default", rows.get("pattern_color", ["", ""])[1], boot_color)
same("module options", [r[:2] for r in table("docs/patterns.md", "Option", "Default")],
     [["boot_animation", re.search(r"bool boot_animation = (\w+);", driver)[1]],
      ["boot_color", f"0x{boot_color}"]])

# boot stages
block = re.search(r"\} stages\[\] = \{\n(.*?)^\};", driver, re.M | re.S)[1]
stages = re.findall(r'\{ "([a-z-]+)", PAT_(\w+), 0x([0-9a-f]+), 0x([0-9a-f]+), (\d+), (\d+) \}', block)
same("stage table", table("docs/boot.md", "Stage", "Pattern"),
     [[n, p.lower(), c, c2, v, f"{t} ms"] for n, p, c, c2, v, t in stages])
same("stage percentages in the diagram",
     re.findall(r'([a-z-]+)<br/>(\d+) %', read("docs/boot.md")),
     [(n, v) for n, p, c, c2, v, t in stages if n != "shutdown"])

# driver constants
constants = table("docs/driver.md", "Constant", "Value")
same("driver constants", constants, [[name, defines.get(name)] for name, _ in constants])
symbols = re.search(r"\? 0b(\d+) : 0b(\d+);", driver)
same("WS2812 symbols", [r[:2] for r in table("docs/driver.md", "WS2812 bit", "Serializer bits")],
     [["1", symbols[1]], ["0", symbols[2]]])

# rev 6 fan and buttons
rev6 = read("driver/sj201-rev6-overlay.dts")
levels = re.search(r"fan_levels\[\] = \{ ([\d, ]+) \};", driver)[1].split(", ")
temps = [str(int(t) // 1000) for t in re.findall(r"temperature = <(\d+)>;", rev6)]
same("fan table", table("docs/rev6-board.md", "CPU temperature", "State"),
     [[f"below {temps[0]} °C", "0", levels[0]]]
     + [[f"{t} °C", str(i), levels[i]] for i, t in enumerate(temps, 1)])
buttons = table("docs/rev6-board.md", "GPIO", "Event")
for overlay in ("driver/sj201-rev6-overlay.dts", "driver/sj201-rev10-overlay.dts"):
    same(f"buttons of {overlay}", buttons, [list(m) for m in re.findall(
        r"gpios = <&gpio (\d+) \d>;\n(?:\s*linux,input-type[^\n]*\n)?\s*linux,code = <\w+>;\s*/\* (\w+) \*/",
        read(overlay))])

# PHAL plugin
plugin = ast.parse(read("ovos_phal_plugin_sj201_leds/__init__.py"))
values = {}
for node in plugin.body:
    if isinstance(node, ast.Assign) and not isinstance(node.value, ast.BinOp):
        try:
            values[node.targets[0].id] = ast.literal_eval(node.value)
        except ValueError:
            pass
states = values["DEFAULT_STATES"]
same("state table", table("docs/plugin.md", "State", "Pattern"),
     [[name, p, c, str(t)] for name, (p, c, t) in states.items()])
events = dict(values["EVENTS"], **{"mycroft.mic.mute": "muted", "mycroft.mic.unmute": "idle"})
same("bus message table",
     {m.strip(): r[1] for r in table("docs/plugin.md", "Bus message", "State") for m in r[0].split(",")},
     events)
documented = table("docs/plugin.md", "Constant", "Value")
same("plugin constants", [r[:2] for r in documented], [[r[0], str(values.get(r[0]))] for r in documented])
same("volume requests in docs/plugin.md",
     [m for m in re.findall(r"`(mycroft\.volume\.[a-z]+)`", read("docs/plugin.md")) if not m.endswith(".get")],
     list(values["VOLUME_REQUESTS"]))

# configuration example and PyPI name
project = tomllib.loads(read("pyproject.toml"))["project"]
entry = list(project["entry-points"]["opm.phal"])
config = json.loads(re.search(r"```json\n(.*?)\n```", read("docs/plugin.md"), re.S)[1])
same("entry point in the configuration", list(config["PHAL"]), entry)
for name, (pattern, _, _) in config["PHAL"][entry[0]]["states"].items():
    same(f"configured state {name} is a state with a known pattern", (name in states, pattern in names),
         (True, True))
for page in ("README.md", "docs/plugin.md"):
    same(f"install name in {page}", f"--prerelease=allow {project['name']}\n" in read(page), True)

# repository files named in the install reference
for row in table("docs/install.md", "File", "Installed to"):
    for path in re.findall(r"(?:driver|systemd)/[\w@.-]+", row[0]):
        same(f"file {path}", (ROOT / path).is_file(), True)

# every page is in the index
pages = sorted(p.name for p in (ROOT / "docs").glob("*.md") if p.name != "index.md")
same("index pages", sorted(r[0].split("](")[1].rstrip(")") for r in table("docs/index.md", "Page")), pages)

for failure in failures:
    print(f"FAIL: {failure}")
print(f"failures: {len(failures)}")
sys.exit(1 if failures else 0)
