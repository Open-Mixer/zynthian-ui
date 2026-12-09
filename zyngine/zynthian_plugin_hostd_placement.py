# -*- coding: utf-8 -*-
# ******************************************************************************
# ZYNTHIAN PROJECT: plugin-hostd placement (zynthian_plugin_hostd_placement)
#
# Where plugin-hostd runs each chain's plugins: the workers (worker_list), the host-wide plan against what runs
# (plan_get with no chain), a rack's requests against its placements (rack_get), and the feedback events that say
# one of them changed. Pure functions over the daemon's records plus one map that holds the last reading: nothing here
# opens a socket (the reader is handed an `ask`), so the records are testable as lines. The design is
# docs/chain-placement-view.md: the UI only READS the placement and asks for a mode through `place`; it writes no plan.
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
#
# This program is free software; you can redistribute it and/or modify it under the terms
# of the GNU General Public License as published by the Free Software Foundation; either
# version 2 of the License, or any later version. See the LICENSE.txt file.
# ******************************************************************************

import threading
from collections import namedtuple

from zyngine import zynthian_plugin_hostd_protocol

# The words of plugin-hostd's lines are the protocol table's own, read through its Python client (verb.<name>), never typed
# here: the verbs this reads, and the feedback events that say the placement changed (a worker died or came back, an
# instance came back or was quarantined, placed own until cleared). Without the protocol files there is no client and no
# event: nothing is read, and the engine refuses to start for it anyway.
_protocol = zynthian_plugin_hostd_protocol.reply_codes()
VERB = _protocol.client.verb if _protocol.loaded else None
EVENTS = (VERB.worker_died, VERB.worker_respawned, VERB.instance_restored, VERB.instance_quarantined) if VERB else ()

# One record of worker_list: <worker>:<pid>:<format>:<state>:<core>:<pool>:<place>:<i>,<i>,... A place is a word alone
# (own) or a word and its key (chain:<n>, pack:<k>, pool:<name>), which adds a field. `place` is the word as the daemon
# wrote it, so a place this code does not know yet (a later word) is kept raw, never mapped.
worker = namedtuple("worker", "name pid row state place key members")


def parse_worker(record):
    """A worker record as a `worker`, None for one of fewer fields (the shape before the core and pool fields)."""
    fields = record.split(":")
    if len(fields) < 8:
        return None
    keyed = len(fields) >= 9
    return worker(fields[0], int(fields[1]) if fields[1].isdigit() else None, fields[2], fields[3], fields[6],
                  fields[7] if keyed else None, [int(i) for i in fields[-1].split(",") if i.isdigit()])


def parse_workers(words):
    """The workers of a worker_list reply (the words after resp <n>), in the daemon's order."""
    return [w for w in map(parse_worker, words) if w]


def segments_of(text):
    """The segments of a plan, <i>,<i>;<i> as ((i, i), (i,)); - or nothing is no segment."""
    return tuple(tuple(int(i) for i in s.split(",") if i.isdigit()) for s in text.split(";") if s and s != "-")


def parse_host_plan(words):
    """The host-wide plan_get reply (the words after resp <n>): {chain: (planned, running)}, each the segments of the
    record <chain>:<planned>:<running>. A record of another shape is ignored."""
    plans = {}
    for record in words:
        fields = record.split(":")
        if len(fields) == 3 and fields[0].isdigit():
            plans[int(fields[0])] = (segments_of(fields[1]), segments_of(fields[2]))
    return plans


def parse_rack(words):
    """A rack_get reply (the words after resp 0): (the rack's default placement, [(instance, request, placed)]),
    each member <instance>/<request>/<placed>, - for none. None for a reply of another shape."""
    if not words:
        return None
    members = []
    for item in (words[1].split(",") if len(words) > 1 and words[1] != "-" else ()):
        parts = item.split("/")
        if len(parts) != 3 or not parts[0].isdigit():
            return None
        members.append((int(parts[0]), *(None if p == "-" else p for p in parts[1:])))
    return words[0], members


def parse_event(line):
    """(event, fields) for a feedback line that says the placement changed, else None. The line may carry the
    sequence number the seq extension puts first (#<n>)."""
    words = line.split()
    if words and words[0].startswith("#"):
        words = words[1:]
    if words and words[0] in EVENTS:
        return words[0], words[1:]
    return None


def place_key(w):
    """What a worker's place is as a person reads it: `own`, `chain`, `pack 1`, `pool name`, an unknown word as it is."""
    return w.place if w.key is None or w.place == "chain" else f"{w.place} {w.key}"


class placement_map:
    """The last reading of the placement, held until an event marks it stale. `available` is true once a worker_list
    was answered (a plugin-hostd is there; mod-host refuses it); `plans` is None while the daemon has no host-wide
    plan_get (before plugin-hostd's planner), and no mark of planned != running is made from it."""

    def __init__(self):
        self.lock = threading.Lock()
        self.reset()

    def reset(self):
        self.available = False
        self.stale = True
        self.workers = []
        self.plans = None  # {chain: (planned, running)}
        self.reads = 0  # how many times the daemon was read, for the tests

    def invalidate(self):
        self.stale = True

    def read(self, ask):
        """Read worker_list and the host-wide plan_get through `ask(verb, *args)`, which gives the words after resp
        <n> of the reply, or None for a refusal or no daemon. Marks the map fresh."""
        with self.lock:
            self.reads += 1
            listed = ask(VERB.worker_list)
            self.available = listed is not None
            self.workers = parse_workers(listed) if self.available else []
            plans = ask(VERB.plan_get) if self.available else None
            self.plans = None if plans is None else parse_host_plan(plans)
            self.stale = False
        return self

    def shown(self, places=True):
        """Whether the feature is offered: a plugin-hostd answered and has `place`. Hidden, never an error, otherwise."""
        return bool(self.available and places)

    def workers_of(self, instance):
        """The workers that hold an instance (more than one while a respawn is under way)."""
        return [w for w in self.workers if instance in w.members]

    def differs(self, chain):
        """Whether the plan of a hostd chain is not what runs. False when the daemon has no host-wide plan."""
        if not self.plans or chain not in self.plans:
            return False
        planned, running = self.plans[chain]
        return planned != running

    def sharing(self, chain_of):
        """{worker name: sorted chain ids} for the workers that run the members of more than one chain, `chain_of`
        giving the chain of an instance (None for one this UI does not own)."""
        shared = {}
        for w in self.workers:
            chains = {chain_of(i) for i in w.members} - {None}
            if len(chains) > 1:
                shared[w.name] = sorted(chains)
        return shared


def chain_detail(ask, read_plan_get, run):
    """What one hostd chain says about itself: {"reasons": {instance: reason}, "rack": (default, [(instance, request,
    placed)]) or None}. `read_plan_get` is the protocol client's reader of a plan_get reply; a verb the daemon refuses
    leaves its part empty."""
    detail = {"reasons": {}, "rack": None}
    plan = ask(VERB.plan_get, run)
    if plan is not None:
        try:
            for r in read_plan_get(plan)["reasons"]:
                detail["reasons"].setdefault(r["instance"], r["reason"])
        except (ValueError, KeyError, TypeError):
            pass
    rack = ask(VERB.rack_get, run)
    if rack is not None:
        detail["rack"] = parse_rack(rack)
    return detail
