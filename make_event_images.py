"""Imagens de texto da cutscene do fim do capítulo 1 (EV_29_003000), em todas as resoluções.
Mesmo estilo do original: Bahnschrift Bold creme, duas linhas centralizadas, sem sombra."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = r'C:\Windows\Fonts\bahnschrift.ttf'
CREME = (249, 255, 214)
TEXTOS = {'01': ['A seguir em', 'The New World of Steam'],
          '02': ['Novos mistérios e', 'enigmas aguardam!']}
TRACK, STRETCH = 3, 1.1
RES = ['fhd', '4k', 'uhd_high']
os.makedirs('imagens/novas', exist_ok=True)


def font(size):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_name('Bold')
    return f


for res in RES:
    for k, linhas in TEXTOS.items():
        n = f'UI_EV_29_003000_en_{res}_{k}'
        orig = np.array(Image.open(f'imagens/orig/{n}.png'))
        H, W = orig.shape[:2]
        m = orig[..., 3] > 128
        ys = np.nonzero(m.any(1))[0]
        top, bot = ys[0], ys[-1]
        # escala relativa ao fhd (bloco de 2 linhas: 174 px de altura)
        s = (bot - top + 1) / 175
        cap, pitch = 68 * s, 102 * s
        size = 200
        f = font(size)
        hb = f.getbbox('H')
        size = int(size * cap / (hb[3] - hb[1]))
        f = font(size)
        while max(f.getlength(t) + TRACK * s * len(t) for t in linhas) * STRETCH > W * 0.85:
            size -= 1; f = font(size)
        hb = f.getbbox('H'); ch = hb[3] - hb[1]
        cy = (top + bot) / 2
        base1 = cy - pitch / 2 + ch / 2 - 4 * s
        mask = Image.new('L', (W, H), 0)
        for i, t in enumerate(linhas):
            # linha desenhada com espaçamento extra e alargada (a fonte original é mais larga)
            lw = int(f.getlength(t) + TRACK * s * len(t)) + 4
            ln = Image.new('L', (lw, int(pitch * 1.4)), 0)
            d = ImageDraw.Draw(ln)
            x, by = 2, int(pitch)
            for c in t:
                d.text((x, by), c, font=f, fill=255, anchor='ls')
                x += f.getlength(c) + TRACK * s
            ln = ln.resize((int(lw * STRETCH), ln.height), Image.LANCZOS)
            b = base1 + i * pitch
            mask.paste(ln, (int((W - ln.width) / 2), int(b - by)), ln)
        a = np.array(mask)
        out = np.zeros((H, W, 4), np.uint8)   # transparente = (0,0,0,0), como no original
        out[a > 0, :3] = CREME
        out[..., 3] = a
        Image.fromarray(out).save(f'imagens/novas/{n}.png')
print('ok')
