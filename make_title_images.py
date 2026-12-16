"""Gera as imagens da tela de título em PT: 'Pressione qualquer botão' e o rodapé com o crédito.
Saída em imagens/novas/*.png (mesmas dimensões das originais)."""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = r'C:\Windows\Fonts\bahnschrift.ttf'
CREDITO = 'Tradução por lfguerino - 10/12/2026'
os.makedirs('imagens/novas', exist_ok=True)


def font(size, var):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_name(var)
    return f


def text_layer(text, var, cap_h, max_w, fill, size, shadow_alpha=80, blur=6, dy=3):
    """Texto com sombra difusa, centralizado numa imagem transparente de `size`."""
    # mede o tamanho de fonte que dá a altura de maiúscula desejada
    s = 200
    f = font(s, var)
    ch = f.getbbox('H')[3] - f.getbbox('H')[1]
    s = int(s * cap_h / ch)
    f = font(s, var)
    while f.getlength(text) > max_w:
        s -= 1
        f = font(s, var)
    W, H = size
    mask = Image.new('L', size, 0)
    d = ImageDraw.Draw(mask)
    bb = d.textbbox((0, 0), text, font=f)
    hb = f.getbbox('H')
    x = (W - (bb[2] - bb[0])) // 2 - bb[0]
    y = (H - (hb[3] - hb[1])) // 2 - hb[1] - 4
    d.text((x, y), text, font=f, fill=255)
    sh = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(blur))
    sh = sh.point(lambda v: v * shadow_alpha // 255)
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    black = Image.new('RGBA', size, (0, 0, 0, 255))
    out.paste(black, (0, dy), sh)
    out.paste(Image.new('RGBA', size, fill + (255,)), (0, 0), mask)
    return out


# "Press Any Button": 1664x112 (en/gb) e 1072x108 (sem sufixo)
CREME = (249, 255, 214)
text_layer('Pressione qualquer botão', 'Bold', 70, 1600, CREME, (1664, 112)).save('imagens/novas/UI_Title_PressAnyButton_en.png')
text_layer('Pressione qualquer botão', 'Bold Condensed', 74, 1060, CREME, (1072, 108)).save('imagens/novas/UI_Title_PressAnyButton.png')

# Rodapé: copyright original reduzido em cima + crédito embaixo (656x112)
orig = Image.open('imagens/orig/UI_Title_copyright.png')
cp = orig.crop(orig.getbbox())
k = 66 / cp.height
cp = cp.resize((round(cp.width * k), 66), Image.LANCZOS)
foot = Image.new('RGBA', (656, 112), (0, 0, 0, 0))
foot.alpha_composite(cp, ((656 - cp.width) // 2, 0))
cred = text_layer(CREDITO, 'SemiBold', 24, 640, (255, 255, 255), (656, 44), shadow_alpha=110, blur=3, dy=2)
foot.alpha_composite(cred, (0, 68))
foot.save('imagens/novas/UI_Title_copyright.png')
print('ok')
