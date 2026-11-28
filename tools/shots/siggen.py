#!/usr/bin/python3
# A JACK client "omx-sig" with two outputs that plays SIG into every audio input of the plugin's client (any client
# but system, omx-rta-read and itself), re-scanning twice a second so a plugin added later is fed too.
#   SIG=sine:<hz>[:<dBFS>]   a sine (default -12 dBFS)
#   SIG=pink[:<dBFS>]        pink noise (Voss-McCartney-free: white through a 1/f FIR made once), RMS at dBFS
#   SIG=wav:<path>[:<dBFS>]  a 16-bit PCM WAV at the server's rate, looped, peak-normalised to dBFS
import os
import sys
import threading
import time
import wave

import jack
import numpy as np

spec = os.environ.get("SIG", "sine:1000").split(":")
client = jack.Client("omx-sig", no_start_server=True)
rate = client.samplerate
outs = [client.outports.register(f"out_{i + 1}") for i in range(2)]


def db(x, default):
    return 10 ** (float(x if x else default) / 20)


if spec[0] == "sine":
    hz, amp = float(spec[1]), db(spec[2] if len(spec) > 2 else None, -12)
    n = rate  # one second: a whole number of cycles for an integer hz
    loop = (amp * np.sin(2 * np.pi * hz * np.arange(n) / rate)).astype(np.float32)
elif spec[0] == "pink":
    n = rate * 8
    rng = np.random.default_rng(1)
    white = rng.standard_normal(n)
    f = np.fft.rfftfreq(n, 1 / rate)
    shape = np.where(f > 0, 1 / np.sqrt(np.maximum(f, 1.0)), 0.0)
    pink = np.fft.irfft(np.fft.rfft(white) * shape, n)
    loop = (pink / np.sqrt(np.mean(pink ** 2)) * db(spec[1] if len(spec) > 1 else None, -18)).astype(np.float32)
elif spec[0] == "wav":
    with wave.open(spec[1]) as w:
        assert w.getsampwidth() == 2 and w.getframerate() == rate, (w.getsampwidth(), w.getframerate(), rate)
        ch = w.getnchannels()
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32).reshape(-1, ch)
    mono = pcm.mean(axis=1)
    loop = (mono / np.max(np.abs(mono)) * db(spec[2] if len(spec) > 2 else None, -3)).astype(np.float32)
else:
    sys.exit(f"SIG={spec}: no such signal")

pos = [0]


@client.set_process_callback
def process(frames):
    p = pos[0]
    idx = (p + np.arange(frames)) % len(loop)
    block = loop[idx]
    for o in outs:
        o.get_array()[:] = block
    pos[0] = (p + frames) % len(loop)


stop = threading.Event()
with client:
    print(f"omx-sig: {spec} at {rate} Hz, {len(loop)} samples, RMS {20 * np.log10(np.sqrt(np.mean(loop ** 2))):.2f} dBFS",
          flush=True)
    done = set()
    while not stop.is_set():
        mine = {o.name for o in outs}
        targets = [p for p in client.get_ports(is_audio=True, is_input=True)
                   if not p.name.startswith(("system:", "omx-rta-read", "omx-sig:"))]
        for k, t in enumerate(sorted(targets, key=lambda p: p.name)):
            src = outs[k % 2]
            if (src.name, t.name) not in done:
                try:
                    client.connect(src, t)
                    print(f"omx-sig: {src.name} -> {t.name}", flush=True)
                except jack.JackError:
                    pass
                done.add((src.name, t.name))
        time.sleep(0.5)
