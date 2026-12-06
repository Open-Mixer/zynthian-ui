#!/usr/bin/python3
# index.html for a capture.sh run: one section per run (wiring, size, look, RTA mode, signal), one figure per picture,
# captioned with the page's title and its controls as tools/panel_screens.py printed them. Usage: index.py <out dir>
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later
import html
import os
import re
import sys


def pictures(log):
    """[(plugin, picture file, caption)] in the order panel_screens.py took them."""
    out, stem = [], "?"
    for line in open(log, errors="replace"):
        m = re.match(r"(\S+): \d+ pages", line)
        if m:
            stem = re.sub(r"\.(clap|lv2)$", "", m.group(1).split("#")[0].rstrip("/").rpartition("/")[2])
            continue
        m = re.match(r"  page (\d+) '(.*)': (\[.*\]) -> (\S+)", line)
        if m:
            out.append((stem, m.group(4), f"{m.group(2)} — {m.group(3)}"))
            continue
        m = re.match(r"  home \(page list\) -> (\S+)", line)
        if m:
            out.append((stem, m.group(1), "home: the plugin's page list (select mode)"))
    return out


def main(top):
    logs = os.path.join(top, "logs")
    runs = sorted(f[:-4] for f in os.listdir(logs) if f.endswith(".log") and f != "image.log")
    body, n = [], 0
    for run in runs:
        pics = pictures(os.path.join(logs, run + ".log"))
        status = next((ln.split()[1] for ln in open(os.path.join(logs, run + ".log"), errors="replace")
                       if ln.startswith("PYTEST ")), "did not run")
        body.append(f"<h2 id='{html.escape(run)}'>{html.escape(run)} <small>(pytest {html.escape(status)}, "
                    f"<a href='logs/{html.escape(run)}.log'>log</a>)</small></h2>")
        last = None
        for stem, f, cap in pics:
            if stem != last:
                body.append(f"<h3>{html.escape(stem)}</h3>")
                last = stem
            body.append(f"<figure><img src='{html.escape(run)}/{html.escape(f)}'>"
                        f"<figcaption>{html.escape(cap)}</figcaption></figure>")
            n += 1
    head = ["<!doctype html><meta charset=utf-8><title>Zynthian control screens</title>",
            "<style>body{font-family:sans-serif;background:#111;color:#ddd}figure{display:inline-block;margin:6px;"
            "vertical-align:top}figcaption{font-size:12px;max-width:480px}img{border:1px solid #444}"
            "a{color:#8cf}</style>",
            "<h1>Zynthian control screens (tools/shots/capture.sh)</h1>",
            "<p>" + " · ".join(f"<a href='#{html.escape(r)}'>{html.escape(r)}</a>" for r in runs) + "</p>"]
    with open(os.path.join(top, "index.html"), "w") as f:
        f.write("\n".join(head + body) + "\n")
    print(f"index.py: {n} pictures in {len(runs)} runs")


if __name__ == "__main__":
    main(sys.argv[1])
