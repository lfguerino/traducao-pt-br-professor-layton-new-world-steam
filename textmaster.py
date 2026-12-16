"""Parser/writer for DA_TextMaster.uexp (legacy, unversioned properties).
Each row: u16 fragment header(s) [+ zero mask], int64 Id, then 10 FStrings."""
import struct, sys, json

LANGS = ['ja_JP','en_US','en_GB','fr_FR','it_IT','de_DE','es_ES','zh_TW','zh_CN','ko_KR']

class R:
    def __init__(s, d, p=0): s.d, s.p = d, p
    def u16(s): v = struct.unpack_from('<H', s.d, s.p)[0]; s.p += 2; return v
    def u8(s): v = s.d[s.p]; s.p += 1; return v
    def i32(s): v = struct.unpack_from('<i', s.d, s.p)[0]; s.p += 4; return v
    def i64(s): v = struct.unpack_from('<q', s.d, s.p)[0]; s.p += 8; return v
    def fstr(s):
        n = s.i32()
        if n == 0: return ''
        if n < 0:
            v = s.d[s.p:s.p - 2*n].decode('utf-16le'); s.p += -2*n
        else:
            v = s.d[s.p:s.p + n].decode('latin1'); s.p += n
        return v[:-1]

def read_frags(r):
    frags = []
    while True:
        h = r.u16()
        frags.append((h & 0x7f, bool(h & 0x80), (h >> 9) & 0x7f))
        if h & 0x100: break
    total = sum(f[2] for f in frags)
    zmask = None
    if any(f[1] for f in frags):
        if total <= 8: m = r.u8()
        elif total <= 16: m = r.u16()
        else:
            words = (total + 31) // 32
            m = 0
            for i in range(words): m |= r.i32() & 0xffffffff << (32*i)
        zmask = m
    # yield (schema_index, is_zero)
    out, idx, k = [], 0, 0
    for skip, _, num in frags:
        idx += skip
        for _ in range(num):
            z = bool(zmask >> k & 1) if zmask is not None else False
            out.append((idx, z)); idx += 1; k += 1
    return out

def parse(data):
    r = R(data)
    top = read_frags(r)
    count = r.i32()
    rows = []
    for _ in range(count):
        props = read_frags(r)
        row = {'Id': 0, **{l: '' for l in LANGS}}
        if any(z for _, z in props): row['_zero'] = [i for i, z in props if z]
        for idx, z in props:
            if idx == 0: row['Id'] = 0 if z else r.i64()
            elif 1 <= idx <= 10: row[LANGS[idx-1]] = '' if z else r.fstr()
            else: raise ValueError(f'unknown prop {idx} at {r.p:#x}')
        rows.append(row)
    return top, rows, r.p

if __name__ == '__main__':
    data = open(sys.argv[1], 'rb').read()
    top, rows, end = parse(data)
    print('top', top, 'rows', len(rows), 'end', hex(end), 'size', hex(len(data)), 'tail', data[end:].hex())
    json.dump(rows, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

def w_fstr(s):
    if s == '': return struct.pack('<i', 0)
    if all(ord(c) < 128 for c in s):
        b = s.encode('ascii') + b'\0'; return struct.pack('<i', len(b)) + b
    b = s.encode('utf-16le') + b'\0\0'; return struct.pack('<i', -(len(b)//2)) + b

def w_row(row):
    vals = [row['Id']] + [row[l] for l in LANGS]
    zeros = [i in row.get('_zero', ()) for i in range(len(vals))]
    hdr = 0x100 | (len(vals) << 9) | (0x80 if any(zeros) else 0)
    out = struct.pack('<H', hdr)
    if any(zeros):
        m = sum(1 << i for i, z in enumerate(zeros) if z)
        out += struct.pack('<H', m)
    out += b'' if zeros[0] else struct.pack('<q', vals[0])
    for v, z in zip(vals[1:], zeros[1:]):
        if not z: out += w_fstr(v)
    return out

def build(orig, rows):
    """Rebuild uexp bytes: keep top header & trailing bytes from original."""
    top, _, end = parse(orig)
    body = b''.join(w_row(r) for r in rows)
    return orig[:2] + struct.pack('<i', len(rows)) + body + orig[end:]

def patch_uasset(uasset, old_uexp_len, new_uexp_len):
    """Fix export SerialSize and BulkDataStartOffset for the new uexp size."""
    d = bytearray(uasset); hdr = len(d)
    delta = new_uexp_len - old_uexp_len
    old_ser = old_uexp_len - 4
    for old, new in ((old_ser, old_ser + delta), (hdr + old_ser, hdr + old_ser + delta)):
        pat = struct.pack('<q', old); i = d.find(pat)
        assert i >= 0 and d.find(pat, i + 1) < 0, f'value {old:#x} not unique'
        d[i:i+8] = struct.pack('<q', new)
    return bytes(d)
