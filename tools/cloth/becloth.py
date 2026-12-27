"""Reads and writes `.becloth` files: named f32 tensors, which are the network's weights and also the test fixtures.

  8 bytes   "BECLOTH1"
  u32       how many tensors
  per tensor: u32 name length, the name (UTF-8), u32 number of dimensions, u32 each dimension, then the f32 data,
  all little-endian, the last dimension varying fastest.

Whole numbers such as vertex numbers are stored as f32 too: exact up to 16 million.
"""

import struct

import numpy as np

MAGIC = b"BECLOTH1"


def write(path, tensors):
    """`tensors` is a list of (name, array)."""
    with open(path, "wb") as f:
        f.write(MAGIC)
        f.write(struct.pack("<I", len(tensors)))
        for name, a in tensors:
            a = np.ascontiguousarray(np.asarray(a, dtype="<f4"))
            raw = name.encode()
            f.write(struct.pack("<I", len(raw)) + raw)
            f.write(struct.pack("<I", a.ndim) + b"".join(struct.pack("<I", d) for d in a.shape))
            f.write(a.tobytes())


def read(path):
    data = open(path, "rb").read()
    assert data[:8] == MAGIC
    at = 8
    (count,) = struct.unpack_from("<I", data, at)
    at += 4
    out = {}
    for _ in range(count):
        (n,) = struct.unpack_from("<I", data, at)
        at += 4
        name = data[at : at + n].decode()
        at += n
        (nd,) = struct.unpack_from("<I", data, at)
        at += 4
        dims = struct.unpack_from("<" + "I" * nd, data, at)
        at += 4 * nd
        size = int(np.prod(dims)) if nd else 1
        out[name] = np.frombuffer(data, dtype="<f4", count=size, offset=at).reshape(dims).copy()
        at += 4 * size
    return out
