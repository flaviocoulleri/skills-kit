import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC = 'src/Tucapel_{}.png'
F = r'C:\Windows\Fonts\{}'
fb = lambda s: ImageFont.truetype(F.format('arialbd.ttf'), s)
fr = lambda s: ImageFont.truetype(F.format('arial.ttf'), s)

PRICE = {'gs1': '$2.440', 'gs2': '$1.890', 'bb2': '$2.090', 'preg': '$2.690', 'integral': '$2.690', 'risotto': '$4.700', 'sushi': '$2.290', 'chaufan': '$1.590'}
LABEL = {'gs1': 'Gran Selección G1 1 kg', 'gs2': 'Gran Selección G2 1 kg', 'bb2': 'Blue Bonnet G2 1 kg', 'preg': 'Pregraneado G1 1 kg',
         'integral': 'Integral G1 1 kg', 'risotto': 'Risotto Italiano 1 kg', 'sushi': 'Arroz Sushi 400 g', 'chaufan': 'Preparado Chaufán'}
_cache = {}


def pack(key, h):
    k = (key, h)
    if k not in _cache:
        im = Image.open(SRC.format(key)).convert('RGBA')
        im = im.crop(im.getchannel('A').getbbox())
        w = round(im.width * h / im.height)
        _cache[k] = im.resize((w, h), Image.LANCZOS)
    return _cache[k]


def wall(W, H, top=(222, 229, 235), bot=(200, 209, 217)):
    a = np.linspace(0, 1, H)[:, None, None]
    arr = (np.array(top)[None, None, :] * (1 - a) + np.array(bot)[None, None, :] * a).repeat(W, axis=1)
    im = Image.fromarray(arr.astype('uint8'), 'RGB').convert('RGBA')
    d = ImageDraw.Draw(im)
    for x in range(0, W, 36):           # perforado del panel trasero
        for y in range(0, H, 36):
            d.ellipse([x + 15, y + 15, x + 20, y + 20], fill=(188, 197, 206, 255))
    return im


def shadow(im, x, y, w, h):
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([x - 4, y - 7, x + w + 4, y + 9], fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))


def shelf_row(im, y_plank, groups, ph, margin, W, gap=34):
    """groups: [(key, facings, height)] sobre una repisa en y_plank. Devuelve nada; dibuja repisa, productos y etiquetas."""
    d = ImageDraw.Draw(im)
    widths = []
    for key, n, h in groups:
        widths.append(pack(key, h or ph).width * n - 6 * (n - 1))
    total = sum(widths) + gap * (len(groups) - 1)
    x = (W - total) // 2
    d.rectangle([margin - 10, y_plank, W - margin + 10, y_plank + 14], fill=(176, 184, 192))
    d.rectangle([margin - 10, y_plank, W - margin + 10, y_plank + 3], fill=(226, 231, 236))
    d.rectangle([margin - 10, y_plank + 14, W - margin + 10, y_plank + 52], fill=(236, 240, 243))   # riel de precios
    d.line([margin - 10, y_plank + 52, W - margin + 10, y_plank + 52], fill=(160, 169, 178), width=2)
    for (key, n, h), gw in zip(groups, widths):
        hh = h or ph
        p = pack(key, hh)
        gx = x
        for i in range(n):
            px = gx + i * (p.width - 6)
            shadow(im, px, y_plank, p.width, 10)
            im.alpha_composite(p, (px, y_plank - hh + 2))
        # etiqueta de precio
        tw = max(gw, 190)
        tx = x + gw // 2 - tw // 2
        d.rectangle([tx + 4, y_plank + 18, tx + tw - 4, y_plank + 48], fill=(255, 255, 255), outline=(190, 198, 206))
        d.text((tx + 10, y_plank + 21), LABEL[key], font=fr(11), fill=(60, 66, 72))
        d.text((tx + tw - 10, y_plank + 19), PRICE[key], font=fb(15), fill=(200, 30, 40), anchor='ra')
        x += gw + gap


def uprights(im, margin, y0, y1):
    d = ImageDraw.Draw(im)
    W = im.width
    for xs in (margin - 52, W - margin + 14):
        d.rectangle([xs, y0, xs + 38, y1], fill=(88, 96, 106))
        d.rectangle([xs + 4, y0, xs + 8, y1], fill=(120, 129, 139))


def finish(im, path):
    im = im.convert('RGB')
    arr = np.array(im).astype('float32')
    H, W = arr.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.22 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
    arr = arr * vig[:, :, None] + np.random.default_rng(3).normal(0, 2.2, arr.shape)
    out = Image.fromarray(np.clip(arr, 0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(0.5))
    out.save(path, quality=90)


# ---------- A: bloque de góndola 6 m
def gondola():
    W, H, m = 1800, 1180, 110
    im = wall(W, H)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 112], fill=(18, 54, 110))
    d.text((W // 2, 56), 'PASILLO 7  ·  ARROZ Y LEGUMBRES', font=fb(40), fill=(255, 255, 255), anchor='mm')
    uprights(im, m, 112, H - 70)
    y = 112 + 262
    for row in ([('gs1', 6, 230), ('gs2', 6, 230)], [('bb2', 4, 230), ('preg', 4, 230), ('integral', 4, 230)], [('risotto', 4, 230), ('sushi', 4, 230), ('chaufan', 4, 200)]):
        shelf_row(im, y, row, 230, m, W)
        y += 318
    d.rectangle([0, H - 70, W, H], fill=(150, 156, 162))
    d.rectangle([0, H - 70, W, H - 64], fill=(190, 196, 202))
    finish(im, 'gondolas/Gondola_Tucapel_Pasillo_arroz_6m.jpg')


# ---------- B: cabecera 2 m con precio especial
def cabecera():
    W, H, m = 1300, 1560, 100
    im = wall(W, H)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 250], fill=(196, 28, 40))
    d.polygon([(0, 250), (W, 250), (W, 268), (0, 268)], fill=(236, 188, 36))
    d.text((W // 2, 86), 'PRECIO ESPECIAL', font=fb(78), fill=(255, 255, 255), anchor='mm')
    d.text((W // 2, 166), 'OCTUBRE', font=fb(64), fill=(255, 226, 90), anchor='mm')
    d.text((W // 2, 220), 'Arroz Gran Selección G1 y G2', font=fr(32), fill=(255, 255, 255), anchor='mm')
    uprights(im, m, 268, H - 70)
    y = 268 + 250
    for row in ([('gs1', 7, 215)], [('gs1', 4, 215), ('gs2', 3, 215)], [('gs2', 7, 215)], [('gs1', 4, 215), ('gs2', 3, 215)]):
        shelf_row(im, y, row, 215, m, W, gap=24)
        y += 288
    d.rectangle([0, H - 70, W, H], fill=(150, 156, 162))
    d.rectangle([0, H - 70, W, H - 64], fill=(190, 196, 202))
    finish(im, 'gondolas/Cabecera_Tucapel_Precio_especial_octubre.jpg')


# ---------- C: culinarios y preparados
def culinarios():
    W, H, m = 1700, 880, 110
    im = wall(W, H, top=(230, 226, 214), bot=(210, 205, 190))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 100], fill=(46, 112, 72))
    d.text((W // 2, 50), 'ARROCES CULINARIOS Y PREPARADOS', font=fb(38), fill=(255, 255, 255), anchor='mm')
    uprights(im, m, 100, H - 60)
    y = 100 + 270
    for row in ([('risotto', 6, 250), ('sushi', 6, 250)], [('chaufan', 5, 210), ('integral', 4, 210)]):
        shelf_row(im, y, row, 250, m, W)
        y += 330
    d.rectangle([0, H - 60, W, H], fill=(150, 156, 162))
    finish(im, 'gondolas/Bloque_Tucapel_culinarios_y_preparados.jpg')


gondola()
cabecera()
culinarios()
print('ok')
