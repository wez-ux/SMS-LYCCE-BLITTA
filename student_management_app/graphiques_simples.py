"""
Diagrammes en barres dessinés avec Pillow, utilisés quand matplotlib n'est pas
disponible (Windows 32 bits : matplotlib n'y est plus distribué).
Même usage que create_chart / create_dual_chart : retourne un BytesIO PNG.
"""
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont


def _police(taille):
    for nom in ('arial.ttf', 'DejaVuSans.ttf', 'Arial.ttf'):
        try:
            return ImageFont.truetype(nom, taille)
        except OSError:
            continue
    return ImageFont.load_default()


def diagramme_barres(labels, series, titre, largeur=1200, hauteur=650):
    """series : [(nom, valeurs, (r, g, b)), ...] — une ou plusieurs séries côte à côte."""
    labels = [str(l) for l in labels]
    img = Image.new('RGB', (largeur, hauteur), 'white')
    d = ImageDraw.Draw(img)
    f_titre, f_txt, f_petit = _police(26), _police(16), _police(14)

    marge_g, marge_d, marge_h, marge_b = 80, 30, 70, 150
    x0, y0, x1, y1 = marge_g, marge_h, largeur - marge_d, hauteur - marge_b
    d.text((largeur / 2, 25), titre, fill='black', font=f_titre, anchor='mm')

    import math
    plus_grand = max([max([float(v or 0) for v in vals] or [0]) for _, vals, _ in series] or [0]) or 1
    pas_axe = max(1, math.ceil(plus_grand / 5))
    maxi = pas_axe * 5
    # Axes et graduations (nombres entiers)
    d.line((x0, y0, x0, y1), fill='black', width=2)
    d.line((x0, y1, x1, y1), fill='black', width=2)
    for i in range(6):
        y = y1 - (y1 - y0) * i / 5
        d.line((x0 - 5, y, x1, y), fill=(225, 225, 225) if i else 'black')
        d.text((x0 - 10, y), str(pas_axe * i), fill='black', font=f_petit, anchor='rm')
    d.text((x0 - 10, y0 - 18), "Nombre d'élèves", fill='black', font=f_petit, anchor='lm')

    n = max(len(labels), 1)
    pas = (x1 - x0) / n
    larg_barre = pas * 0.7 / max(len(series), 1)
    for i, label in enumerate(labels):
        debut = x0 + pas * i + pas * 0.15
        for k, (_, valeurs, couleur) in enumerate(series):
            v = float(valeurs[i] or 0) if i < len(valeurs) else 0
            h = (y1 - y0) * v / maxi
            bx = debut + k * larg_barre
            d.rectangle((bx, y1 - h, bx + larg_barre - 2, y1), fill=couleur,
                        outline=tuple(max(c - 60, 0) for c in couleur))
            d.text((bx + larg_barre / 2, y1 - h - 4), f"{v:g}", fill='black', font=f_petit, anchor='mb')
        # Étiquette inclinée sous l'axe
        etiquette = Image.new('RGBA', (160, 24), (255, 255, 255, 0))
        ImageDraw.Draw(etiquette).text((158, 12), label[:22], fill='black', font=f_petit, anchor='rm')
        etiquette = etiquette.rotate(40, expand=True)
        img.paste(etiquette, (int(x0 + pas * i + pas / 2 - etiquette.width + 10), int(y1 + 5)), etiquette)

    # Légende
    if len(series) > 1:
        lx = x1 - 160
        for k, (nom, _, couleur) in enumerate(series):
            ly = y0 + k * 24
            d.rectangle((lx, ly, lx + 16, ly + 16), fill=couleur)
            d.text((lx + 24, ly + 8), nom, fill='black', font=f_txt, anchor='lm')

    tampon = BytesIO()
    img.save(tampon, format='PNG')
    tampon.seek(0)
    return tampon
