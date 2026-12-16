"""Gera as imagens de resultado/abertura dos enigmas em PT (saída em imagens/novas/).

- Moldura CORRECT/INCORRECT: remonta CORRETO/INCORRETO com as letras do próprio original.
- Banner PUZZLE -> ENIGMA, faixas PUZZLE SOLVED!/OH, NO.../CLUES CONNECTED: fonte Luckiest Guy.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fontes', 'LuckiestGuy.ttf')
os.makedirs('imagens/novas', exist_ok=True)


def orig(name):
    return np.array(Image.open(f'imagens/orig/{name}.png'))


# ---------- moldura do resultado: reorganiza as letras originais ----------
def rebuild_frame(name, color, order, out):
    a = orig(name)
    text = (np.abs(a[..., :3].astype(int) - color).sum(-1) <= 8) & (a[..., 3] > 0)
    y0, y1 = 360, 740                      # faixa vertical do texto (fora dela ficam as bordas)
    cols = (text[y0:y1] & (a[y0:y1, :, 3] > 128)).any(0)
    runs, s = [], None
    for x, v in enumerate(cols):
        if v and s is None: s = x
        if not v and s is not None: runs.append((s, x)); s = None
    gap = int(np.mean([b[0] - a_[1] for a_, b in zip(runs, runs[1:])]))
    x0, x1 = runs[0][0] - 12, runs[-1][1] + 12
    glyphs = [a[y0:y1, r[0] - 6:r[1] + 6].copy() for r in runs]
    masks = [text[y0:y1, r[0] - 6:r[1] + 6] for r in runs]
    new = a.copy()
    region = new[y0:y1, x0:x1]
    region[text[y0:y1, x0:x1]] = (255, 255, 255, 0)   # apaga o texto antigo (fundo é transparente)
    widths = [runs[i][1] - runs[i][0] for i in order]
    total = sum(widths) + gap * (len(order) - 1)
    x = (runs[0][0] + runs[-1][1]) // 2 - total // 2
    for i, wd in zip(order, widths):
        g, m = glyphs[i], masks[i]
        dst = new[y0:y1, x - 6:x - 6 + g.shape[1]]
        dst[m] = g[m]
        x += wd + gap
    Image.fromarray(new).save(f'imagens/novas/{out}.png')


rebuild_frame('Nazo_ResultFrame_CORRECT_en', (87, 26, 23), [0, 1, 2, 3, 4, 6, 1], 'Nazo_ResultFrame_CORRECT_en')       # CORRETO
rebuild_frame('Nazo_ResultFrame_INCORRECT_en', (31, 62, 84), [0, 1, 2, 3, 4, 5, 6, 8, 3], 'Nazo_ResultFrame_INCORRECT_en')  # INCORRETO


# ---------- texto desenhado com fonte ----------
def fit_font(lines, cap_h, max_w):
    f = ImageFont.truetype(FONT, 100)
    s = int(100 * cap_h / (f.getbbox('H')[3] - f.getbbox('H')[1]))
    while True:
        f = ImageFont.truetype(FONT, s)
        if max(f.getlength(l) for l in lines) <= max_w: return f
        s -= 2


def text_mask(size, lines, font, cy, line_gap, stroke=0):
    W, H = size
    m = Image.new('L', size, 0)
    d = ImageDraw.Draw(m)
    hb = font.getbbox('H'); ch = hb[3] - hb[1]
    total = ch * len(lines) + line_gap * (len(lines) - 1)
    y = cy - total // 2 - hb[1]
    for l in lines:
        bb = d.textbbox((0, 0), l, font=font, stroke_width=stroke)
        d.text(((W - (bb[2] - bb[0])) // 2 - bb[0], y), l, font=font, fill=255, stroke_width=stroke)
        y += ch + line_gap
    return m


def telop(out, lines, size, cap_h, max_w, cy, line_gap=0, hard=(8, 8, 58), soft=None):
    f = fit_font(lines, cap_h, max_w)
    m = text_mask(size, lines, f, cy, line_gap)
    img = Image.new('RGBA', size, (60, 30, 0, 0))
    brown = Image.new('RGBA', size, (60, 30, 0, 255))
    if soft:
        blur, alpha = soft
        sm = m.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v * alpha // 255)
        img = Image.composite(brown, img, sm)
    dx, dy, alpha = hard
    hm = Image.new('L', size, 0); hm.paste(m, (dx, dy))
    sh = Image.new('RGBA', size, (60, 30, 0, 0)); sh.putalpha(hm.point(lambda v: v * alpha // 255))
    img = Image.alpha_composite(img, sh)
    white = Image.new('RGBA', size, (255, 255, 255, 0)); white.putalpha(m)
    img = Image.alpha_composite(img, white)
    img.save(f'imagens/novas/{out}.png')


telop('nazo_result_Telop_Correct_en', ['ENIGMA RESOLVIDO!'], (1920, 432), 200, 1780, 222)
telop('nazo_result_Telop_Incorrect_en', ['AH, NÃO...'], (1920, 432), 210, 1300, 228)
telop('DeductionProg_Telop_en', ['PISTAS', 'CONECTADAS'], (1920, 432), 140, 1500, 218, line_gap=24,
      hard=(6, 10, 165), soft=(18, 45))

# ---------- banner de abertura PUZZLE -> ENIGMA (marrom com contorno creme) ----------
size = (704, 168)
f = fit_font(['ENIGMA'], 100, 570)
fill = text_mask(size, ['ENIGMA'], f, 96, 0)
outline = text_mask(size, ['ENIGMA'], f, 96, 0, stroke=11)
img = Image.new('RGBA', size, (221, 221, 183, 0))
img.putalpha(outline)
brown = Image.new('RGBA', size, (60, 30, 0, 255))
img = Image.composite(brown, img, fill)
img.save('imagens/novas/UI_NazoStart_TextPUZZLE_en.png')
print('ok')
