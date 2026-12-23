# ******************************************************************************
# ZYNTHIAN PROJECT: Zynthian Control Device Driver
#
# Zynthian Control Device Driver for "riband wearable controller"
#
# Copyright (C) 2015-2025 Fernando Moyano <jofemodo@zynthian.org>
#                         Brian Walton <riban@zynthian.org>
#
# ******************************************************************************
#
# This program is free software; you can redistribute it and/or
# modify it under the terms of the GNU General Public License as
# published by the Free Software Foundation; either version 2 of
# the License, or any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# For a full copy of the GNU General Public License see the LICENSE.txt file.
#
# ******************************************************************************

import logging

# Zynthian specific modules
from zyngine.ctrldev.zynthian_ctrldev_base import zynthian_ctrldev_zynpad
from zyncoder.zyncore import lib_zyncore
from zynlibs.zynseq import zynseq

# ------------------------------------------------------------------------------
# riban wearable MIDI controller
# ------------------------------------------------------------------------------


class zynthian_ctrldev_riband(zynthian_ctrldev_zynpad):

    dev_ids = ["riband Bluetooth"]

    # Function to initialise class
    def __init__(self, state_manager, idev_in, idev_out=None):
        super().__init__(state_manager, idev_in, idev_out)
        self.cols = 4
        self.rows = 4

    def light_off(self):
        if self.idev_out is None:
            return
        for note in range(self.cols * self.rows):
            lib_zyncore.dev_send_note_on(self.idev_out, 0, note, 0)

    def update_pad(self, row, col, pad_info):
        if col >= self.cols:
            return  # No pads for the phrase launcher
        vel = 0
        if pad_info is not None and pad_info["repeat"] != 0 and pad_info["mode"] != 0 and pad_info["group"] < 16:
            state = pad_info["state"]
            if state == zynseq.SEQ_STOPPED:
                vel = 4 + pad_info["group"]
            elif state in (zynseq.SEQ_PLAYING, zynseq.SEQ_CHILD_PLAYING):
                vel = 64 + pad_info["group"]
            elif state in (zynseq.SEQ_STOPPING, zynseq.SEQ_STOPPING_SYNC, zynseq.SEQ_FORCED_STOP,
                           zynseq.SEQ_CHILD_STOPPING):
                vel = 33
            elif state == zynseq.SEQ_STARTING:
                vel = 31
        lib_zyncore.dev_send_note_on(self.idev_out, 0, col * self.rows + row, vel)

    def pad_off(self, col, row):
        lib_zyncore.dev_send_note_on(self.idev_out, 0, col * self.rows + row, 0)

    def midi_event(self, ev):
        evtype = (ev[0] >> 4) & 0x0F
        if evtype == 0x9:
            note = ev[1] & 0x7F
            vel = ev[2] & 0x7F
            if vel > 0 and note < self.cols * self.rows:
                # Toggle pad
                col, row = divmod(note, self.rows)
                midi_chan = self.get_filtered_midi_chan_by_index(self.scroll_h + col)
                if midi_chan is not None:
                    self.zynseq.libseq.togglePlayState(self.zynseq.scene, self.scroll_v + row, midi_chan)
                return True
        return False

# ------------------------------------------------------------------------------
