# -*- coding: utf-8 -*-
#
# The tree's files, as the tests that read every file of the tree list them (tests/test_contract_dir.py,
# tests/test_panel_renderer_gone.py): one helper, so a checkout in a container and an archive are read alike.
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later

import os
import subprocess


def tracked(root):
    """The tree's files: git's tracked files in a git checkout, else every file of the tree, which is then the archive
    of a commit (actions/checkout in a container with no git yet downloads the archive, with no .git)."""
    if not os.path.exists(os.path.join(root, ".git")):
        out = []
        for here, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in ("__pycache__", ".pytest_cache"))
            out += [os.path.relpath(os.path.join(here, f), root) for f in sorted(files) if not f.endswith(".pyc")]
        return out
    # safe.directory: a checkout owned by another user (a container as root over a runner's workspace) is refused by git
    # as dubious ownership
    out = subprocess.run(["git", "-c", "safe.directory=" + root, "-C", root, "ls-files", "-z"], capture_output=True,
                         text=True, check=True).stdout
    return [p for p in out.split("\0") if p]
