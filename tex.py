"""Read/write single-mip PF_DXT5 / PF_BC7 / PF_B8G8R8A8 Texture2D assets (UE5 cooked, legacy .uexp) as PNG.

The pixel data sits inline in the .uexp right after the pixel-format string + 12 bytes,
followed by SizeX, SizeY, SizeZ. Replacing it with data of the same size needs no
header changes. On import only the 4x4 blocks whose pixels changed are re-encoded;
the rest keep the original compressed bytes.

  python tex.py export <uexp> <png>
  python tex.py import <uexp> <png> <out_uexp>
"""
import struct, sys
import numpy as np
import texture2ddecoder
from PIL import Image

FORMATS = {b'PF_DXT5': 'dxt5', b'PF_BC7': 'bc7', b'PF_B8G8R8A8': 'bgra'}


def locate(e):
    for tag, fmt in FORMATS.items():
        i = e.find(tag + b'\0')
        if i >= 0:
            break
    else:
        raise ValueError('formato não suportado')
    w, h = struct.unpack_from('<ii', e, i - 16)
    st = i + len(tag) + 1 + 12
    sz = w * h * 4 if fmt == 'bgra' else (w // 4) * (h // 4) * 16
    assert struct.unpack_from('<iii', e, st + sz) == (w, h, 1), 'layout inesperado (mais de um mip?)'
    return fmt, w, h, st, sz


def decode(fmt, data, w, h):
    if fmt == 'bgra':
        return np.array(Image.frombytes('RGBA', (w, h), data, 'raw', 'BGRA'))
    fn = texture2ddecoder.decode_bc3 if fmt == 'dxt5' else texture2ddecoder.decode_bc7
    return np.array(Image.frombytes('RGBA', (w, h), fn(data, w, h), 'raw', 'BGRA'))


def to_blocks(a):
    h, w = a.shape[:2]
    return a.reshape(h // 4, 4, w // 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 4)


# ---------- DXT5 ----------
def c565(v):
    r, g, b = (v >> 11) & 31, (v >> 5) & 63, v & 31
    return (r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2)


def to565(c):
    return (round(c[0] * 31 / 255) << 11) | (round(c[1] * 63 / 255) << 5) | round(c[2] * 31 / 255)


def enc_dxt5(blk):
    blk = [tuple(int(v) for v in p) for p in blk]
    amax, amin = max(p[3] for p in blk), min(p[3] for p in blk)
    if amax == amin:
        out = bytes([amax, amin]) + bytes(6)
    else:
        al = [amax, amin] + [((7 - k) * amax + k * amin) // 7 for k in range(1, 7)]
        bits = 0
        for k, p in enumerate(blk):
            bits |= min(range(8), key=lambda j: abs(al[j] - p[3])) << (3 * k)
        out = bytes([amax, amin]) + bits.to_bytes(6, 'little')
    vis = [p for p in blk if p[3] > 8] or blk
    ch = max(range(3), key=lambda c: max(p[c] for p in vis) - min(p[c] for p in vis))
    c0, c1 = to565(max(vis, key=lambda p: p[ch])), to565(min(vis, key=lambda p: p[ch]))
    if c0 < c1:
        c0, c1 = c1, c0
    if c0 == c1:
        return out + struct.pack('<HHI', c0, c1, 0)
    p0, p1 = c565(c0), c565(c1)
    cl = [p0, p1, tuple((2 * a + b) // 3 for a, b in zip(p0, p1)), tuple((a + 2 * b) // 3 for a, b in zip(p0, p1))]
    bits = 0
    for k, p in enumerate(blk):
        bits |= min(range(4), key=lambda j: sum((cl[j][c] - p[c]) ** 2 for c in range(3))) << (2 * k)
    return out + struct.pack('<HHI', c0, c1, bits)


# ---------- BC7 (modo 6: 1 subconjunto, RGBA 7+p bits, índices de 4 bits) ----------
W4 = np.array([0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64])


def quant(v):
    """8 bits -> (q 7 bits, p-bit) por extremo, escolhendo o p-bit de menor erro."""
    best = None
    for p in (0, 1):
        q = np.clip(np.round((v - p) / 2), 0, 127)
        err = np.abs(q * 2 + p - v).sum(-1)
        if best is None:
            best = [q, np.zeros(len(v), int), err]
        else:
            m = err < best[2]
            best[0][m] = q[m]; best[1][m] = 1; best[2][m] = err[m]
    return best[0].astype(int), best[1]


def palette(q0, p0, q1, p1):
    e0 = (q0 * 2 + p0[:, None])[:, None, :]
    e1 = (q1 * 2 + p1[:, None])[:, None, :]
    w = W4[None, :, None]
    return ((64 - w) * e0 + w * e1 + 32) >> 6


def nearest(pal, px):
    diff = (pal[:, None, :, :] - px[:, :, None, :]) ** 2
    wa = (px[:, :, None, 3:] + 16) / 271.0  # erro de cor pesa menos onde o pixel é transparente
    return (diff[..., :3] * wa).sum(-1).__add__(diff[..., 3] * 2).argmin(-1)


def enc_bc7(blocks):
    px = blocks.astype(float)
    # a cor de pixels invisíveis não importa: usa a média dos visíveis para não distorcer o ajuste
    vis = px[..., 3:] >= 8
    nv = vis.sum(1)
    vmean = (px[..., :3] * vis).sum(1) / np.maximum(nv, 1)
    px[..., :3] = np.where(vis | (nv == 0)[:, None, :], px[..., :3], vmean[:, None, :])
    mean = px.mean(1)
    c = px - mean[:, None]
    cov = np.einsum('nki,nkj->nij', c, c)
    ax = np.ones((len(px), 4)) * 0.5
    for _ in range(8):
        ax = np.einsum('nij,nj->ni', cov, ax)
        ax /= np.linalg.norm(ax, axis=1, keepdims=True) + 1e-9
    t = np.einsum('nki,ni->nk', c, ax)
    e0 = np.clip(mean + t.min(1)[:, None] * ax, 0, 255)
    e1 = np.clip(mean + t.max(1)[:, None] * ax, 0, 255)
    pxi = px.astype(int)
    for it in range(2):
        q0, p0 = quant(e0); q1, p1 = quant(e1)
        idx = nearest(palette(q0, p0, q1, p1), pxi)
        if it == 1:
            break
        # reajuste por mínimos quadrados dos extremos dados os índices
        wv = W4[idx] / 64.0
        a = ((1 - wv) ** 2).sum(1); b = (wv * (1 - wv)).sum(1); d = (wv ** 2).sum(1)
        det = a * d - b * b
        ok = np.abs(det) > 1e-6
        r0 = ((1 - wv)[:, :, None] * px).sum(1); r1 = (wv[:, :, None] * px).sum(1)
        n0 = (d[:, None] * r0 - b[:, None] * r1) / np.where(ok, det, 1)[:, None]
        n1 = (a[:, None] * r1 - b[:, None] * r0) / np.where(ok, det, 1)[:, None]
        e0 = np.where(ok[:, None], np.clip(n0, 0, 255), e0)
        e1 = np.where(ok[:, None], np.clip(n1, 0, 255), e1)
    # índice âncora (pixel 0) precisa ter o bit alto 0
    sw = idx[:, 0] >= 8
    q0[sw], q1[sw] = q1[sw].copy(), q0[sw].copy()
    p0[sw], p1[sw] = p1[sw].copy(), p0[sw].copy()
    idx[sw] = 15 - idx[sw]
    n = len(px)
    bits = np.zeros((n, 128), np.uint8)
    pos = [7]

    def put(vals, nb):
        for k in range(nb):
            bits[:, pos[0] + k] = (vals >> k) & 1
        pos[0] += nb
    bits[:, 6] = 1  # modo 6
    for ch in range(4):
        put(q0[:, ch], 7); put(q1[:, ch], 7)
    put(p0, 1); put(p1, 1)
    put(idx[:, 0], 3)
    for k in range(1, 16):
        put(idx[:, k], 4)
    return np.packbits(bits, axis=1, bitorder='little')


def import_png(e, png):
    fmt, w, h, st, sz = locate(e)
    new = np.array(Image.open(png).convert('RGBA'))
    assert new.shape[:2] == (h, w), f'a imagem precisa ter {w}x{h}'
    if fmt == 'bgra':
        raw = Image.fromarray(new).tobytes('raw', 'BGRA')
        n = sum(1 for a, b in zip(raw[::4096], e[st:st + sz:4096]) if a != b)
        return e[:st] + raw + e[st + sz:], fmt, n, sz // 4096
    data = bytearray(e[st:st + sz])
    ob, nb = to_blocks(decode(fmt, bytes(data), w, h)), to_blocks(new)
    changed = np.nonzero((ob != nb).any((1, 2)))[0]
    if len(changed):
        if fmt == 'bc7':
            enc = enc_bc7(nb[changed])
            for k, bi in enumerate(changed):
                data[bi * 16:bi * 16 + 16] = enc[k].tobytes()
        else:
            for bi in changed:
                data[bi * 16:bi * 16 + 16] = enc_dxt5(nb[bi])
    return e[:st] + bytes(data) + e[st + sz:], fmt, len(changed), len(ob)


if __name__ == '__main__':
    cmd, uexp, png = sys.argv[1:4]
    e = open(uexp, 'rb').read()
    if cmd == 'export':
        fmt, w, h, st, sz = locate(e)
        Image.fromarray(decode(fmt, e[st:st + sz], w, h)).save(png)
        print(f'{fmt} {w}x{h} -> {png}')
    else:
        out, fmt, nch, nall = import_png(e, png)
        open(sys.argv[4], 'wb').write(out)
        print(f'{png} -> {sys.argv[4].split("/")[-1]} ({fmt}, {nch}/{nall} blocos recodificados)')
