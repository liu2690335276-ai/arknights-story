import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
S = 1024
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# rounded background: dark slab with accent edge
r = 190
d.rounded_rectangle([0, 0, S - 1, S - 1], radius=r, fill=(20, 22, 26, 255))

# accent band (diagonal) clipped by rounded mask
band = Image.new("RGBA", (S, S), (0, 0, 0, 0))
bd = ImageDraw.Draw(band)
bd.polygon([(0, S), (S, S), (S, S - 300), (0, S - 520)], fill=(176, 71, 47, 255))
bd.polygon([(0, S), (S, S), (S, S - 150), (0, S - 300)], fill=(226, 112, 90, 255))
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=r, fill=255)
img.paste(band, (0, 0), Image.composite(band, Image.new("RGBA", (S, S), (0, 0, 0, 0)), mask).split()[3])

# glyph
font = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 470, index=0)
text = "舟"
bbox = d.textbbox((0, 0), text, font=font)
tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
tx = (S - tw) / 2 - bbox[0]
ty = (S - th) / 2 - bbox[1] - 40
d.text((tx, ty), text, font=font, fill=(250, 248, 244, 255))

# small caption dots (reading motif)
for i, cx in enumerate((352, 512, 672)):
    d.ellipse([cx - 16, 812, cx + 16, 844], fill=(250, 248, 244, 210 if i == 1 else 120))

sizes = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
for name, px in sizes.items():
    out = os.path.join(BASE, "res", "mipmap-" + name, "ic_launcher.png")
    img.resize((px, px), Image.LANCZOS).save(out, "PNG")
    print("wrote", out, px)

img.save(os.path.join(BASE, "icon-preview.png"), "PNG")
print("ok")
