#!/usr/bin/env python3
"""Device-selection tests for the wav2vec2 emissions pass.

lib/ctc_align.select_w2v_device picks CUDA when torch reports it,
CPU otherwise, with the GTS_W2V_DEVICE env override mirroring
GTS_ORT_PROVIDERS. torch (and the other heavy imports of ctc_align)
are stubbed, so this runs anywhere numpy exists — no GPU, no model.

Cases: cuda available / not available / env=cpu / env=cuda /
env=cuda-but-unavailable (must warn + fall back to CPU, never crash) /
env=garbage (warn + auto-detect). Plus a plumbing check that
compute_emissions actually moves the model and each chunk's inputs
to the selected device and returns plain CPU numpy.

Run: python tests/test_w2v_device.py
"""
import contextlib
import io
import os
import sys
import types
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "lib"))

# --- fake torch -----------------------------------------------------
_CUDA = {"available": True}


class FakeDevice:
    def __init__(self, name):
        self.type = str(name).split(":")[0]

    def __str__(self):
        return self.type

    def __eq__(self, other):
        return str(self) == str(other)

    def __hash__(self):
        return hash(str(self))


class FakeTensor:
    def __init__(self, arr, device="cpu"):
        self.arr = arr
        self.device = str(device)
        self.to_calls = []

    def to(self, device):
        self.to_calls.append(str(device))
        return FakeTensor(self.arr, device)

    def cpu(self):
        return FakeTensor(self.arr, "cpu")

    def numpy(self):
        return self.arr


class _NoGrad:
    def __enter__(self):
        return None

    def __exit__(self, *exc):
        return False


def _make_fake_torch():
    t = types.ModuleType("torch")
    t.device = FakeDevice
    t.cuda = SimpleNamespace(
        is_available=lambda: _CUDA["available"],
        get_device_name=lambda i: "FakeGPU")
    t.backends = SimpleNamespace(
        cuda=SimpleNamespace(matmul=SimpleNamespace(allow_tf32=True)),
        cudnn=SimpleNamespace(allow_tf32=True))
    t.no_grad = _NoGrad
    t.log_softmax = lambda x, dim: FakeTensor(
        np.zeros((1, 50, 63), dtype=np.float32), x.device)
    return t


class FakeModel:
    def __init__(self):
        self.to_calls = []
        self.seen_input_devices = []

    def to(self, device):
        self.to_calls.append(str(device))
        return self

    def __call__(self, input_values):
        self.seen_input_devices.append(input_values.device)
        return SimpleNamespace(logits=FakeTensor(
            np.zeros((1, 50, 63), dtype=np.float32), input_values.device))


def _fake_processor(wav_slice, sampling_rate=None, return_tensors=None):
    return SimpleNamespace(input_values=FakeTensor(None, "cpu"))


# Stub the heavy modules before importing ctc_align.
sys.modules["torch"] = _make_fake_torch()
sys.modules["librosa"] = types.ModuleType("librosa")
sys.modules["timestamper"] = types.ModuleType("timestamper")
_fa = types.ModuleType("ctc_forced_aligner")
_fa.forced_align = lambda *a, **k: None
_fa.merge_repeats = lambda *a, **k: None
sys.modules["ctc_forced_aligner"] = _fa

import ctc_align  # noqa: E402


def _select(env, cuda_available):
    """Run select_w2v_device under the given conditions; return
    (device_str, captured_stdout)."""
    _CUDA["available"] = cuda_available
    old = os.environ.get("GTS_W2V_DEVICE")
    if env is None:
        os.environ.pop("GTS_W2V_DEVICE", None)
    else:
        os.environ["GTS_W2V_DEVICE"] = env
    try:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            dev = ctc_align.select_w2v_device()
        return str(dev), buf.getvalue()
    finally:
        if old is None:
            os.environ.pop("GTS_W2V_DEVICE", None)
        else:
            os.environ["GTS_W2V_DEVICE"] = old


def main():
    bad = 0

    def check(name, got, want):
        nonlocal bad
        if got != want:
            bad += 1
            print(f"FAIL: {name}: got {got!r}, want {want!r}")

    # (env, cuda_available, expected device, expected text in output)
    cases = [
        (None, True, "cuda", "wav2vec2 device: cuda"),
        (None, False, "cpu", "wav2vec2 device: cpu"),
        ("cpu", True, "cpu", "(GTS_W2V_DEVICE): cpu"),
        ("cuda", True, "cuda", "(GTS_W2V_DEVICE): cuda"),
        ("cuda", False, "cpu", "falling back to CPU"),
        ("bogus", True, "cuda", "unknown GTS_W2V_DEVICE"),
        ("bogus", False, "cpu", "unknown GTS_W2V_DEVICE"),
    ]
    for env, avail, want_dev, want_text in cases:
        dev, out = _select(env, avail)
        check(f"env={env} cuda={avail} device", dev, want_dev)
        check(f"env={env} cuda={avail} message", want_text in out, True)

    # Plumbing: compute_emissions must move model + chunk inputs to
    # the selected device and hand back plain CPU numpy, on both the
    # auto-CUDA path and the forced-CPU A/B path.
    wav = np.zeros(16000, dtype=np.float32)  # 1 s -> a single chunk
    for env, avail, want in [(None, True, "cuda"), ("cpu", True, "cpu")]:
        _CUDA["available"] = avail
        if env is None:
            os.environ.pop("GTS_W2V_DEVICE", None)
        else:
            os.environ["GTS_W2V_DEVICE"] = env
        torch_fake = sys.modules["torch"]
        torch_fake.backends.cuda.matmul.allow_tf32 = True
        torch_fake.backends.cudnn.allow_tf32 = True
        model = FakeModel()
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                em = ctc_align.compute_emissions(model, _fake_processor, wav)
        finally:
            os.environ.pop("GTS_W2V_DEVICE", None)
        check(f"emissions env={env} model.to", model.to_calls, [want])
        check(f"emissions env={env} input device",
              model.seen_input_devices, [want])
        check(f"emissions env={env} output",
              (type(em), em.shape, em.dtype),
              (np.ndarray, (50, 63), np.float32))
        if want == "cuda":
            check("emissions cuda TF32 pinned off",
                  (torch_fake.backends.cuda.matmul.allow_tf32,
                   torch_fake.backends.cudnn.allow_tf32),
                  (False, False))

    total = len(cases) * 2 + 3 * 2 + 1
    print(f"{total - bad}/{total} wav2vec2 device cases pass")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
