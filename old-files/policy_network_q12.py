# Fixed point Q12 policy for MicroPython (native Viper emitter).
# Requires the matching policy_q12.bin in the same device root directory.
import micropython
import struct

POLICY_INPUT_SIZE = 4
POLICY_OUTPUT_SIZE = 2

# One contiguous bytearray per layer, little-endian signed int32.
_p0 = bytearray(64 * 5 * 4)
_p1 = bytearray(64 * 65 * 4)
_p2 = bytearray(2 * 65 * 4)
_lut = bytearray(257 * 4)

with open("policy_q12.bin", "rb") as f:
    for b in (_p0, _p1, _p2, _lut):
        if f.readinto(b) != len(b):
            raise ValueError("Truncated policy_q12.bin")
    if f.read(1):
        raise ValueError("Unexpected policy_q12.bin size")

_x = bytearray(16)
_h0 = bytearray(256)
_h1 = bytearray(256)
_y = bytearray(8)
_out = [0.0, 0.0]

@micropython.viper
def _dense(x:ptr32, p:ptr32, y:ptr32, layer:int):
    n = 64
    m = 64
    if layer == 0:
        n = 4
    if layer == 2:
        m = 2
    k = 0
    for i in range(m):
        s = int(p[k])
        k += 1
        for j in range(n):
            s += int(p[k]) * int(x[j])
            k += 1
        y[i] = s >> 12

@micropython.viper
def _activate(x:ptr32, lut:ptr32):
    for i in range(64):
        v = int(x[i])
        a = v
        if a < 0:
            a = -a
        if a >= 32768:
            z = 4096
        else:
            idx = a >> 7
            frac = a & 127
            low = int(lut[idx])
            high = int(lut[idx + 1])
            z = low + (((high - low) * frac + 64) >> 7)
        if v < 0:
            z = -z
        x[i] = z

def policy_forward(obs):
    if len(obs) != 4:
        raise ValueError("Expected 4 observations")
    for i in range(4):
        v = obs[i]
        # Bound the input to the validated arithmetic domain, not silently clip.
        if not (-4.0 <= v <= 4.0):
            raise ValueError("Q12 observation outside [-4, 4]")
        struct.pack_into("<i", _x, i * 4, round(v * 4096))
    _dense(_x, _p0, _h0, 0)
    _activate(_h0, _lut)
    _dense(_h0, _p1, _h1, 1)
    _activate(_h1, _lut)
    _dense(_h1, _p2, _y, 2)
    _out[0] = struct.unpack_from("<i", _y, 0)[0] / 4096
    _out[1] = struct.unpack_from("<i", _y, 4)[0] / 4096
    return _out
