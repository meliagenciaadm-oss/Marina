# Renderiza o vídeo "O Homem-Formiga está VIVO?" com visuais 100% originais.
# Uso: python3 render.py <pasta_tts> <pasta_saida>
import sys, os, json, math, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from roteiro import CENAS

TTS, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
W, H, FPS = 1920, 1080, 30
SR = 44100
GAP_FRASE, GAP_CENA, INTRO, OUTRO = 0.38, 1.1, 1.2, 2.5

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FS = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
_fc = {}
def font(p, s):
    k = (p, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(p, s)
    return _fc[k]

# Identidade visual do canal: verde + amarelo manteiga
PYM = (255, 45, 65)                       # partículas Pym (vermelho do filme)
RED = (40, 200, 100)                      # verde principal (destaques)
CYAN = (160, 240, 170); PURP = (30, 140, 70)  # verdes claro/escuro (portais)
GOLD = (250, 226, 140); WHITE = (248, 246, 236); ORANGE = (250, 226, 140)  # amarelo manteiga

# ---------------- linha do tempo ----------------
meta = json.load(open(os.path.join(TTS, "meta.json"), encoding="utf-8"))
t = INTRO
cenas = []
for ci in range(len(CENAS)):
    fr = [m for m in meta if m["c"] == ci]
    start = t
    frases = []
    for m in fr:
        frases.append(dict(m, start=t - start, abs=t))
        t += m["dur"] + GAP_FRASE
    t += GAP_CENA - GAP_FRASE
    cenas.append(dict(vis=CENAS[ci][0], titulo=CENAS[ci][1], start=start, frases=frases))
TOTAL = t + OUTRO
for i, c in enumerate(cenas):
    c["dur"] = (cenas[i + 1]["start"] if i + 1 < len(cenas) else TOTAL) - c["start"]
if cenas[0]["start"] > 0:  # cena 0 absorve a introdução
    cenas[0]["dur"] += cenas[0]["start"]
    for f in cenas[0]["frases"]: f["start"] += cenas[0]["start"]
    cenas[0]["start"] = 0.0

# ---------------- utilidades de desenho ----------------
rng = np.random.default_rng(7)
STARS = rng.random((900, 3))  # x, y, brilho

def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def fade_in(t, t0, d=0.5): return ease((t - t0) / d)

def frase_idx(c, tt):
    idx = -1
    for i, f in enumerate(c["frases"]):
        if tt >= f["start"] - 0.05: idx = i
    return idx
def t_frase(c, i): return c["frases"][i]["start"] if 0 <= i < len(c["frases"]) else 1e9

def fundo(tt, tint=(6, 14, 9)):
    img = Image.new("RGB", (W, H), tint)
    d = ImageDraw.Draw(img)
    for x, y, b in STARS:
        px = (x * W + tt * (8 + 30 * b)) % W
        py = (y * H + math.sin(tt * 0.3 + x * 10) * 6) % H
        a = int(60 + 150 * b * (0.6 + 0.4 * math.sin(tt * 2 + x * 50)))
        r = 1 + int(b * 2)
        d.ellipse([px - r, py - r, px + r, py + r], fill=(min(255, a + 10), min(255, a + 20), int(a * 0.8)))
    return img

def text_c(d, xy, s, f, fill, anchor="mm", stroke=0, sfill=(0, 0, 0)):
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)

class Glow:
    """Camada de brilho em meia resolução (desfocada e somada)."""
    def __init__(s):
        s.img = Image.new("RGB", (W // 2, H // 2), (0, 0, 0)); s.d = ImageDraw.Draw(s.img)
    def apply(s, base, radius=18):
        g = s.img.filter(ImageFilter.GaussianBlur(radius)).resize((W, H))
        a = np.asarray(base, dtype=np.uint16) + np.asarray(g, dtype=np.uint16) * 2 // 1
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def vial(d, g, cx, cy, s, fill_lvl, tt, k=0, color=PYM):
    w, h = 70 * s, 210 * s
    x0, y0 = cx - w / 2, cy - h / 2
    liq_top = y0 + h * (1 - 0.78 * fill_lvl)
    d.rounded_rectangle([x0, liq_top, x0 + w, y0 + h], radius=int(30 * s), fill=tuple(int(c * 0.75) for c in color))
    d.rounded_rectangle([x0, y0 + 25 * s, x0 + w, y0 + h], radius=int(32 * s), outline=(200, 210, 230), width=max(2, int(4 * s)))
    d.rectangle([x0 + 8 * s, y0, x0 + w - 8 * s, y0 + 30 * s], fill=(70, 70, 85), outline=(200, 210, 230), width=2)
    for b in range(5):
        by = y0 + h - ((tt * 60 * s + b * 47 + k * 13) % (h * 0.7 * max(fill_lvl, 0.01)))
        bx = cx + math.sin(tt * 3 + b + k) * w * 0.25
        if by > liq_top + 6: d.ellipse([bx - 4 * s, by - 4 * s, bx + 4 * s, by + 4 * s], outline=(255, 190, 200), width=2)
    g.d.rounded_rectangle([x0 / 2, liq_top / 2, (x0 + w) / 2, (y0 + h) / 2], radius=int(15 * s), fill=color)

def egg(d, cx, cy, s, a=1.0):
    col = tuple(int(c * a) for c in (245, 232, 205))
    d.ellipse([cx - 55 * s, cy - 75 * s, cx + 55 * s, cy + 70 * s], fill=col)
    d.ellipse([cx - 30 * s, cy - 55 * s, cx - 10 * s, cy - 25 * s], fill=tuple(int(c * a) for c in (255, 252, 240)))

def portal(d, g, cx, cy, r, tt, cols=(PURP, CYAN)):
    for i in range(7):
        rr = r * (0.25 + ((i / 7 + tt * 0.25) % 1.0) * 0.85)
        col = cols[i % 2]
        d.ellipse([cx - rr, cy - rr * 0.95, cx + rr, cy + rr * 0.95], outline=col, width=3)
        g.d.ellipse([(cx - rr) / 2, (cy - rr) / 2, (cx + rr) / 2, (cy + rr) / 2], outline=col, width=3)
    g.d.ellipse([(cx - r * 0.3) / 2, (cy - r * 0.3) / 2, (cx + r * 0.3) / 2, (cy + r * 0.3) / 2], fill=(60, 150, 80))

def pessoa(d, g, cx, cy, s, col, label=None):
    d.ellipse([cx - 32 * s, cy - 150 * s, cx + 32 * s, cy - 86 * s], fill=col)
    d.rounded_rectangle([cx - 55 * s, cy - 78 * s, cx + 55 * s, cy + 90 * s], radius=int(45 * s), fill=col)
    g.d.ellipse([(cx - 60 * s) / 2, (cy - 150 * s) / 2, (cx + 60 * s) / 2, (cy + 90 * s) / 2], fill=col)
    if label: text_c(d, (cx, cy + 135 * s), label, font(FB, int(40 * s)), WHITE)

def quote_card(d, txt, y, a, size=58):
    if a <= 0: return
    f = font(FS, size)
    bw = d.textlength(txt, font=f) + 90
    x0 = W / 2 - bw / 2
    d.rounded_rectangle([x0, y - 60, x0 + bw, y + 60], radius=20, fill=(int(12 * a), int(30 * a), int(18 * a)), outline=tuple(int(c * a) for c in GOLD), width=3)
    text_c(d, (W / 2, y), txt, f, tuple(int(c * a) for c in WHITE))

# ---------------- cenas ----------------
def v_titulo(c, tt, img, d, g):
    portal(d, g, W / 2, H / 2 - 50, 470 + 30 * math.sin(tt), tt)
    a = fade_in(tt, 0.2, 1.0) * (1 - fade_in(tt, t_frase(c, 5), 0.3))
    jit = (random.random() - 0.5) * 14 if (tt % 1.7) < 0.08 else 0
    text_c(d, (W / 2 + jit, H / 2 - 120), "O HOMEM-FORMIGA", font(FB, 120), WHITE, stroke=6) if a > 0.5 else None
    text_c(d, (W / 2 - jit, H / 2 + 20), "ESTÁ VIVO?", font(FB, 150), RED, stroke=7) if a > 0.5 else None
    g.d.text((W / 4, (H / 2 + 20) / 2), "ESTÁ VIVO?", font=font(FB, 75), fill=tuple(int(v * a * 0.8) for v in RED), anchor="mm")
    i3 = t_frase(c, 3)
    if tt >= i3:
        for k in range(4):
            aa = fade_in(tt, i3 + k * 0.35, 0.3)
            if aa > 0: vial(d, g, W / 2 - 330 + k * 220, H / 2 + 280, 0.55, aa, tt, k)
    i5 = t_frase(c, 5)
    if tt >= i5:
        a2 = fade_in(tt, i5, 0.3)
        d.rectangle([0, H / 2 - 110, W, H / 2 + 110], fill=(int(20 * a2), int(120 * a2), int(55 * a2)))
        text_c(d, (W / 2, H / 2), "⚠ ALERTA DE SPOILER ⚠", font(FB, 110), WHITE, stroke=3)

def v_explosao(c, tt, img, d, g):
    cx, cy = W / 2, H / 2 - 40
    flash_t = t_frase(c, 6)
    shake = 0
    if tt < flash_t + 0.3:
        # canhão em wireframe
        col = CYAN
        d.rectangle([cx - 420, cy - 150, cx + 260, cy + 150], outline=col, width=4)
        d.polygon([(cx + 260, cy - 90), (cx + 620, cy - 50), (cx + 620, cy + 50), (cx + 260, cy + 90)], outline=col, width=4)
        for k in range(6):
            x = cx - 380 + k * 110
            d.line([x, cy - 150, x, cy + 150], fill=(40, 110, 60), width=2)
        d.ellipse([cx - 200, cy - 100, cx, cy + 100], outline=GOLD, width=5)
        pulse = (math.sin(tt * 6) + 1) / 2
        g.d.ellipse([(cx - 200) / 2, (cy - 100) / 2, cx / 2, (cy + 100) / 2], outline=(int(250 * pulse), int(226 * pulse), 90), width=6)
        g.d.rectangle([(cx - 420) / 2, (cy - 150) / 2, (cx + 260) / 2, (cy + 150) / 2], outline=(30, 100, 50), width=3)
        text_c(d, (cx - 80, cy + 210), "CANHÃO MULTIVERSAL", font(FB, 44), CYAN)
        i3 = t_frase(c, 3)
        if tt >= i3:  # pontinho vermelho = Scott entrando
            p = ease((tt - i3) / 3.0)
            px = cx - 700 + p * 600; py = cy + math.sin(tt * 5) * 10
            d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=GOLD)
            g.d.ellipse([px / 2 - 10, py / 2 - 10, px / 2 + 10, py / 2 + 10], fill=RED)
            text_c(d, (px, py - 45), "SCOTT", font(FB, 32), RED)
        i4 = t_frase(c, 4)
        if i4 <= tt < flash_t:
            a = min(fade_in(tt, i4, 0.4), 1 - fade_in(tt, t_frase(c, 5) + 2.5, 0.4))
            text_c(d, (W / 2, 150), "LIGAÇÃO PARA CASSIE", font(FB, 60), tuple(int(v * a) for v in GOLD))
    if tt >= flash_t:
        e = tt - flash_t
        fl = max(0.0, 1 - e / 0.9)
        for k in range(5):
            r = (e * 900 - k * 160)
            if r > 0:
                cc = ORANGE if k % 2 == 0 else RED
                d.ellipse([cx - r, cy - r * 0.6, cx + r, cy + r * 0.6], outline=cc, width=max(1, 14 - k * 2))
                g.d.ellipse([(cx - r) / 2, (cy - r * 0.6) / 2, (cx + r) / 2, (cy + r * 0.6) / 2], outline=cc, width=6)
        rs = random.Random(int(e * 30))
        for k in range(80):
            ang = (k * 2.39996); sp = 200 + (k * 37 % 500)
            px = cx + math.cos(ang) * sp * e * 1.6; py = cy + math.sin(ang) * sp * e * 1.0
            d.line([px, py, px - math.cos(ang) * 20, py - math.sin(ang) * 20], fill=GOLD, width=3)
        if fl > 0:
            ov = Image.new("RGB", (W, H), (255, 240, 220))
            img.paste(Image.blend(img, ov, fl * 0.95))
        a = fade_in(tt, t_frase(c, 7), 0.6)
        text_c(d, (W / 2, H / 2 + 260), "FIM... OU NÃO?", font(FB, 90), tuple(int(v * a) for v in WHITE), stroke=3)

def v_frascos(c, tt, img, d, g):
    i1 = t_frase(c, 1)
    xs = [W / 2 - 420 + k * 280 for k in range(4)]
    shift = 0
    i5 = t_frase(c, 4)
    if tt >= i5: shift = -330 * ease((tt - i5) / 1.2)
    for k, x in enumerate(xs):
        a = fade_in(tt, i1 + 0.4 + k * 0.45, 0.35)
        if a > 0:
            vial(d, g, x + shift, H / 2 - 20, 1.0, a, tt, k)
            text_c(d, (x + shift, H / 2 + 140), f"#{k+1}", font(FB, 44), tuple(int(v * a) for v in WHITE))
    a = fade_in(tt, i1, 0.5)
    text_c(d, (W / 2 + shift, 170), "PARTÍCULAS PYM", font(FB, 80), tuple(int(v * a) for v in RED), stroke=2)
    i3 = t_frase(c, 3)
    if i3 <= tt < i5:
        a = fade_in(tt, i3, 0.3)
        text_c(d, (W / 2, H / 2 + 260), "POR QUE QUATRO?", font(FB, 96), tuple(int(v * a) for v in GOLD), stroke=3)
    if tt >= i5:
        a = fade_in(tt, i5 + 0.8, 0.6)
        if a > 0:
            portal(d, g, W - 380, H / 2 - 20, 260 * a, tt)
            for k in range(14):
                x0 = W / 2 + 160 + k * 30
                if x0 < W - 600: d.ellipse([x0, H / 2 - 26, x0 + 12, H / 2 - 14], fill=tuple(int(v * a) for v in WHITE))
            text_c(d, (W - 380, H / 2 - 320), "REINO QUÂNTICO", font(FB, 56), tuple(int(v * a) for v in CYAN))
        if tt >= t_frase(c, 5):
            a = fade_in(tt, t_frase(c, 5), 0.4)
            text_c(d, (W / 2, H - 260), "A ROTA DE FUGA NO BOLSO", font(FB, 70), tuple(int(v * a) for v in GOLD), stroke=3)

def v_ovos(c, tt, img, d, g):
    i1 = t_frase(c, 1)
    a = fade_in(tt, i1 + 1.0, 0.5)
    quote_card(d, "“Quatro ovos nunca é demais.”", 190, a)
    i2 = t_frase(c, 2)
    for k in range(4):
        aa = fade_in(tt, i2 + k * 0.3, 0.3)
        if aa > 0: egg(d, 200 + k * 160, H / 2 + 80, 0.8, aa)
        ab = fade_in(tt, i2 + 1.4 + k * 0.3, 0.3)
        if ab > 0: vial(d, g, W - 680 + k * 160, H / 2 + 80, 0.75, ab, tt, k)
    if tt >= i2 + 1.2:
        p = 1 + 0.08 * math.sin(tt * 5)
        text_c(d, (W / 2, H / 2 + 80), "=", font(FB, int(170 * p)), GOLD)
        g.d.text((W / 4, (H / 2 + 80) / 2), "=", font=font(FB, int(85 * p)), fill=GOLD, anchor="mm")
    if tt >= i2: text_c(d, (480, H / 2 + 230), "4 OVOS", font(FB, 52), tuple(int(v * fade_in(tt, i2, 0.4)) for v in WHITE))
    if tt >= i2 + 1.4: text_c(d, (W - 440, H / 2 + 230), "4 FRASCOS", font(FB, 52), tuple(int(v * fade_in(tt, i2 + 1.4, 0.4)) for v in RED))
    i3 = t_frase(c, 3)
    if tt >= i3:
        aa = fade_in(tt, i3 + 0.8, 0.3)
        sz = int(200 - 60 * aa)
        text_c(d, (W / 2, H / 2 - 120), "CÓDIGO?", font(FB, max(sz, 120)), tuple(int(v * aa) for v in RED), stroke=4)

DECODE = [("4 ovos", "4 Partículas Pym"), ("Espalhe sobre o creme", "Vista os trajes"),
          ("Divida com os amigos", "Leve mais gente"), ("Não guarde na geladeira", "Faça isso AGORA")]
def v_decod(c, tt, img, d, g):
    x0, y0 = 230, 150
    d.rounded_rectangle([x0, y0, W - x0, y0 + 640], radius=26, fill=(14, 34, 22), outline=(60, 130, 80), width=3)
    text_c(d, (W / 2, y0 + 60), "RECEITA DA FAMÍLIA LANG", font(FS, 54), GOLD)
    d.line([x0 + 60, y0 + 110, W - x0 - 60, y0 + 110], fill=(60, 130, 80), width=2)
    for k, (a_, b_) in enumerate(DECODE):
        tk = t_frase(c, k + 1)
        a = fade_in(tt, tk, 0.4)
        if a <= 0: continue
        y = y0 + 180 + k * 120
        text_c(d, (x0 + 90, y), a_, font(FS, 50), tuple(int(v * a) for v in WHITE), anchor="lm")
        b = fade_in(tt, tk + 0.9, 0.4)
        text_c(d, (W / 2 + 60, y), "→", font(FB, 60), tuple(int(v * b) for v in GOLD))
        text_c(d, (W / 2 + 140, y), b_, font(FB, 52), tuple(int(v * b) for v in RED), anchor="lm")
        if b > 0: g.d.text(((W / 2 + 140) / 2, y / 2), b_, font=font(FB, 26), fill=tuple(int(v * b * 0.6) for v in RED), anchor="lm")
    i5 = t_frase(c, 5)
    if tt >= i5:
        a = fade_in(tt, i5, 0.3) * (0.6 + 0.4 * (math.sin(tt * 8) > 0))
        d.rectangle([0, H - 330, W, H - 210], fill=(int(20 * a), int(110 * a), int(50 * a)))
        text_c(d, (W / 2, H - 270), "O DOUTOR DESTINO PODIA ESTAR OUVINDO", font(FB, 62), tuple(int(v * min(1, a + 0.3)) for v in WHITE))

TL = [("2018", "GUERRA INFINITA", "Preso no Reino Quântico: escapa do estalo"),
      ("2019", "ULTIMATO", "Volta 5 anos depois (valeu, ratinho!)"),
      ("2023", "QUANTUMANIA", "Scott e Cassie saem vivos")]
def v_quantico(c, tt, img, d, g):
    cx, cy = W / 2, H / 2
    for k in range(18):
        z = ((k / 18) - tt * 0.18) % 1.0
        r = 40 / (z + 0.04)
        if r > 1800: continue
        col = PURP if k % 2 else CYAN
        f = min(1.0, (1 - z) * 1.4)
        cc = tuple(int(v * f) for v in col)
        ox = math.sin(tt * 0.7 + z * 3) * 60 * (1 - z)
        d.ellipse([cx + ox - r, cy - r * 0.8, cx + ox + r, cy + r * 0.8], outline=cc, width=max(1, int(6 * (1 - z))))
        g.d.ellipse([(cx + ox - r) / 2, (cy - r * 0.8) / 2, (cx + ox + r) / 2, (cy + r * 0.8) / 2], outline=cc, width=4)
    for k, (ano, nome, desc) in enumerate(TL):
        tk = t_frase(c, k + 1)
        a = fade_in(tt, tk, 0.4)
        if a <= 0: continue
        y = 220 + k * 230
        d.rounded_rectangle([140, y - 80, 1000, y + 90], radius=18, fill=(int(10 * a), int(28 * a), int(16 * a)), outline=tuple(int(v * a) for v in CYAN), width=3)
        text_c(d, (180, y - 25), f"{ano} • {nome}", font(FB, 54), tuple(int(v * a) for v in GOLD), anchor="lm")
        text_c(d, (180, y + 40), desc, font(FR, 40), tuple(int(v * a) for v in WHITE), anchor="lm")
    i4 = t_frase(c, 4)
    if tt >= i4:
        a = fade_in(tt, i4, 0.5)
        text_c(d, (W - 470, H / 2), "ESPECIALISTA\nEM REINO\nQUÂNTICO", font(FB, 72), tuple(int(v * a) for v in WHITE), stroke=3)

def v_trio(c, tt, img, d, g):
    # céu da incursão descendo
    p = min(1.0, tt / max(c["dur"], 1))
    hh = int(120 + p * 260)
    sky = np.zeros((hh, W, 3), np.float32)
    grad = np.linspace(1, 0, hh)[:, None]
    sky[..., 0] = 150 * grad; sky[..., 1] = 140 * grad; sky[..., 2] = 40 * grad
    base = np.asarray(img, np.float32)
    base[:hh] = np.maximum(base[:hh], sky)
    img.paste(Image.fromarray(base.astype(np.uint8)))
    d.text((W / 2, 70), "INCURSÃO", font=font(FB, 40), fill=GOLD, anchor="mm")
    i1, i4, i6 = t_frase(c, 1), t_frase(c, 4), t_frase(c, 6)
    nomes = [("CASSIE", GOLD), ("KATE", PURP), ("KAMALA", CYAN)]
    sh = 1.0
    if tt >= i4: sh = 1 - ease((tt - i4 - 0.5) / 2.0)
    if tt < i6:
        if tt >= i4: portal(d, g, W / 2, H / 2 + 120, 360 * ease((tt - i4) / 1.0), tt)
        for k, (n, col) in enumerate(nomes):
            a = fade_in(tt, i1 + k * 0.4, 0.4)
            if a <= 0 or sh <= 0.02: continue
            x = W / 2 + (k - 1) * 380 * sh
            pessoa(d, g, x, H / 2 + 120, 1.3 * sh, tuple(int(v * a) for v in col), n if sh > 0.5 else None)
        i3 = t_frase(c, 3)
        if i3 <= tt < i4 + 0.5:
            quote_card(d, "“Divida com os amigos.”", H - 330, fade_in(tt, i3, 0.4))
    else:
        a = fade_in(tt, i6, 0.5)
        portal(d, g, W / 2 - 400, H / 2 + 80, 240, tt)
        portal(d, g, W / 2 + 400, H / 2 + 80, 240, tt + 1.3)
        pessoa(d, g, W / 2 - 400, H / 2 + 120, 1.0, tuple(int(v * a) for v in RED), "SCOTT")
        pessoa(d, g, W / 2 + 400, H / 2 + 120, 0.9, tuple(int(v * a) for v in GOLD), "CASSIE")
        text_c(d, (W / 2, H / 2 + 80), "+", font(FB, 120), tuple(int(v * a) for v in WHITE))

rs = np.random.default_rng(3)
PATCH = [(rs.random() * 2 * math.pi, rs.random() * 2 - 1, [(40, 200, 100), (250, 226, 140), (20, 110, 55), (200, 230, 120), (120, 180, 80), (255, 240, 190)][int(rs.integers(0, 6))]) for _ in range(70)]
def v_battle(c, tt, img, d, g):
    cx, cy, R = W - 400, H / 2 - 20, 290
    for lon, lat, col in PATCH:
        L = lon + tt * 0.15
        x = math.sin(L) * math.sqrt(1 - lat * lat); z = math.cos(L)
        if z < -0.1: continue
        px, py = cx + x * R * 0.92, cy + lat * R * 0.92
        rr = 70 * (0.5 + 0.5 * z)
        sh = 0.45 + 0.55 * z
        d.polygon([(px + rr * math.cos(a + lon), py + rr * math.sin(a + lon)) for a in np.linspace(0, 2 * math.pi, 7)[:-1]], fill=tuple(int(v * sh) for v in col))
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=RED, width=5)
    g.d.ellipse([(cx - R) / 2, (cy - R) / 2, (cx + R) / 2, (cy + R) / 2], outline=RED, width=8)
    text_c(d, (cx, cy + R + 60), "MUNDO BÉLICO", font(FB, 60), RED)
    lines = [(1, "Destino destrói o multiverso", WHITE), (2, "HQ: sobreviventes formam a RESISTÊNCIA", GOLD),
             (3, "Esconderijo perfeito: o Reino Quântico", CYAN), (4, "GUERRAS SECRETAS • DEZ/2027", RED)]
    for k, (i, s, col) in enumerate(lines):
        a = fade_in(tt, t_frase(c, i), 0.4)
        if a > 0: text_c(d, (110, 250 + k * 150), s, font(FB, 44 if k < 3 else 54), tuple(int(v * a) for v in col), anchor="lm")
    a = fade_in(tt, t_frase(c, 3), 0.6)
    if a > 0: portal(d, g, cx - R + 10, cy - R + 30, 120 * a, tt)

def v_balanca(c, tt, img, d, g):
    text_c(d, (W / 2, 140), "OS PONTOS FRACOS", font(FB, 80), WHITE, stroke=2)
    itens = [(1, "Levar ≠ usar: o filme não mostra a fuga"), (2, "3ª fuga pelo Reino Quântico = repetitivo?"),
             (3, "O peso emocional da cena parece real"), (4, "Marvel não confirmou nada")]
    for k, (i, s) in enumerate(itens):
        a = fade_in(tt, t_frase(c, i), 0.4)
        if a <= 0: continue
        y = 300 + k * 150
        d.ellipse([200, y - 45, 290, y + 45], outline=tuple(int(v * a) for v in RED), width=6)
        text_c(d, (245, y), "✕", font(FB, 56), tuple(int(v * a) for v in RED))
        text_c(d, (340, y), s, font(FB, 54), tuple(int(v * a) for v in WHITE), anchor="lm")

def v_veredito(c, tt, img, d, g):
    i0, i2, i3, i4 = t_frase(c, 0), t_frase(c, 2), t_frase(c, 3), t_frase(c, 4)
    if tt < i2:
        for k in range(4):
            a = fade_in(tt, i0 + k * 0.25, 0.3)
            if a > 0: vial(d, g, 260 + k * 140, H / 2, 0.7, a, tt, k)
            b = fade_in(tt, i0 + 2.2 + k * 0.25, 0.3)
            if b > 0: egg(d, W - 680 + k * 140, H / 2, 0.7, b)
        a = fade_in(tt, i0 + 4.3, 0.4)
        text_c(d, (W / 2, H / 2 + 250), "+ A RECEITA NA DESPEDIDA", font(FB, 64), tuple(int(v * a) for v in GOLD), stroke=2)
    elif tt < i4:
        portal(d, g, W / 2, H / 2 - 30, 420, tt)
        a = fade_in(tt, i2, 0.5)
        text_c(d, (W / 2, H / 2 - 30), "VIVO", font(FB, 260), tuple(int(v * a) for v in RED), stroke=6)
        if tt >= i3:
            text_c(d, (W / 2, H / 2 + 200), "ou despedida de verdade?", font(FS, 70), WHITE, stroke=2)
    else:
        a = fade_in(tt, i4, 0.4)
        for k, (s, col) in enumerate([("COMENTE SUA TEORIA", WHITE), ("INSCREVA-SE", RED), ("ATIVE O SININHO", GOLD)]):
            y = 330 + k * 180
            aa = fade_in(tt, i4 + k * 0.6, 0.4)
            if k == 1:
                bw = 640
                d.rounded_rectangle([W / 2 - bw / 2, y - 70, W / 2 + bw / 2, y + 70], radius=20, fill=tuple(int(v * aa) for v in (30, 170, 80)))
                text_c(d, (W / 2, y), s, font(FB, 76), tuple(int(v * aa) for v in WHITE))
            else:
                text_c(d, (W / 2, y), s, font(FB, 70), tuple(int(v * aa) for v in col), stroke=2)

VIS = dict(titulo=v_titulo, explosao=v_explosao, frascos=v_frascos, ovos=v_ovos, decodificacao=v_decod,
           quantico=v_quantico, trio=v_trio, battleworld=v_battle, balanca=v_balanca, veredito=v_veredito)

def legenda(d, c, tt):
    i = frase_idx(c, tt)
    if i < 0: return
    f = c["frases"][i]
    if tt > f["start"] + f["dur"] + 0.25: return
    fnt = font(FB, 46)
    words, lines, cur = f["text"].split(), [], ""
    for w_ in words:
        s = (cur + " " + w_).strip()
        if d.textlength(s, font=fnt) > W - 360 and cur: lines.append(cur); cur = w_
        else: cur = s
    lines.append(cur)
    # no máximo 2 linhas visíveis: divide a frase longa no tempo
    if len(lines) > 2:
        chunks = [lines[k:k + 2] for k in range(0, len(lines), 2)]
        tot = sum(len(" ".join(ch)) for ch in chunks); acc = 0; prog = (tt - f["start"]) / max(f["dur"], 0.1)
        for ch in chunks:
            acc += len(" ".join(ch))
            if prog <= acc / tot: lines = ch; break
        else: lines = chunks[-1]
    y = H - 60 - 62 * (len(lines) - 1)
    for k, ln in enumerate(lines):
        text_c(d, (W / 2, y + k * 62), ln, fnt, GOLD, stroke=5, sfill=(0, 0, 0))

def cabecalho(d, c, tt):
    a = fade_in(tt, 0.3, 0.5) * (1 - fade_in(tt, c["dur"] - 0.6, 0.4))
    if c["vis"] == "titulo" or a <= 0: return
    fnt = font(FB, 34)
    tw = d.textlength(c["titulo"], font=fnt)
    d.rectangle([50, 40, 50 + 8, 96], fill=tuple(int(v * a) for v in RED))
    d.rectangle([58, 40, 90 + tw, 96], fill=(int(10 * a), int(26 * a), int(15 * a)))
    text_c(d, (74, 68), c["titulo"], fnt, tuple(int(v * a) for v in WHITE), anchor="lm")

VIG = None
def vinheta():
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    return np.clip(1.15 - 0.45 * r ** 2, 0.35, 1.0)[..., None].astype(np.float32)

def render_cena(ci):
    global VIG
    VIG = vinheta()
    random.seed(ci)
    c = cenas[ci]
    n = int(round(c["dur"] * FPS))
    out = os.path.join(OUT, f"cena_{ci:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                          "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    tint = dict(trio=(12, 14, 6), explosao=(6, 12, 10), quantico=(4, 16, 10)).get(c["vis"], (6, 14, 9))
    for fi in range(n):
        tt = fi / FPS
        img = fundo(tt + c["start"], tint)
        d = ImageDraw.Draw(img)
        g = Glow()
        VIS[c["vis"]](c, tt, img, d, g)
        img = g.apply(img)
        d = ImageDraw.Draw(img)
        cabecalho(d, c, tt)
        legenda(d, c, tt)
        arr = np.asarray(img, np.float32) * VIG
        # fade entre cenas
        fa = min(1.0, tt / 0.35, (c["dur"] - tt) / 0.35) if ci > 0 else min(1.0, (c["dur"] - tt) / 0.35, tt / 0.8)
        if ci == len(cenas) - 1: fa = min(fa, (c["dur"] - tt) / 1.2)
        arr *= max(0.0, min(1.0, fa))
        p.stdin.write(np.clip(arr, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
    return out

# ---------------- áudio ----------------
def load_mp3(path):
    raw = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"])
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def audio():
    N = int(TOTAL * SR) + SR
    voz = np.zeros(N, np.float32)
    for c in cenas:
        for f in c["frases"]:
            s = load_mp3(os.path.join(TTS, os.path.basename(f["file"])))
            i0 = int(f["abs"] * SR); voz[i0:i0 + len(s)] += s[:N - i0]
    t_ = np.arange(N) / SR
    # trilha ambiente original: drone grave + pulsação + ruído filtrado
    mus = np.zeros(N, np.float32)
    for fr, amp in [(55, .35), (82.41, .22), (110, .12), (164.8, .06), (130.8, .05)]:
        mus += amp * np.sin(2 * np.pi * fr * t_ + 0.3 * np.sin(2 * np.pi * 0.05 * t_)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.07 * t_ + fr))
    beat = (t_ % 1.6)
    mus += 0.5 * np.sin(2 * np.pi * 48 * t_) * np.exp(-beat * 9) + 0.3 * np.sin(2 * np.pi * 45 * t_) * np.exp(-np.maximum(beat - 0.28, 0) * 9) * (beat > 0.28)
    noise = np.random.default_rng(1).standard_normal(N).astype(np.float32)
    k = np.ones(400) / 400
    mus += 0.12 * np.convolve(noise, k, "same") * 8
    mus /= np.abs(mus).max()
    sfx = np.zeros(N, np.float32)
    for c in cenas[1:]:  # whoosh nas viradas de cena
        i0 = int((c["start"] - 0.25) * SR); L = int(0.9 * SR)
        env = np.sin(np.linspace(0, np.pi, L)) ** 2
        w = np.convolve(noise[i0:i0 + L], np.ones(30) / 30, "same") * env * 0.9
        sfx[i0:i0 + L] += w
    ce = next(c for c in cenas if c["vis"] == "explosao")  # explosão
    i0 = int((ce["start"] + ce["frases"][6]["start"]) * SR); L = int(3 * SR); tl = np.arange(L) / SR
    boom = (np.sin(2 * np.pi * (70 * np.exp(-tl * 1.5) + 25) * tl) * 1.2 + np.convolve(noise[:L], np.ones(60) / 60, "same") * 6) * np.exp(-tl * 1.6)
    sfx[i0:i0 + L] += boom * 0.8
    # ducking da trilha sob a voz
    envv = np.convolve(np.abs(voz), np.ones(SR // 5) / (SR // 5), "same")
    duck = 1 - 0.55 * np.clip(envv / 0.03, 0, 1)
    fade = np.clip(t_ / 2, 0, 1) * np.clip((TOTAL - t_) / 2.5, 0, 1)
    mix = voz * 1.0 + mus * 0.16 * duck * fade + sfx * 0.25
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    pcm = (mix * 32767).astype(np.int16)
    path = os.path.join(OUT, "audio.wav")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())
    return path

def srt():
    def ts(x):
        ms = int(round(x * 1000)); return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"
    out, n = [], 1
    for c in cenas:
        for f in c["frases"]:
            out.append(f"{n}\n{ts(f['abs'])} --> {ts(f['abs'] + f['dur'])}\n{f['text']}\n"); n += 1
    open(os.path.join(OUT, "legendas.srt"), "w", encoding="utf-8").write("\n".join(out))

if __name__ == "__main__":
    only = os.environ.get("ONLY")
    if only:  # prévia: renderiza só algumas cenas
        for ci in map(int, only.split(",")): print(render_cena(ci))
        sys.exit()
    print("duração total: %.1fs" % TOTAL)
    srt()
    a = audio()
    with Pool(4) as pool:
        parts = pool.map(render_cena, list(range(len(cenas))))
    lst = os.path.join(OUT, "lista.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    final = os.path.join(OUT, "homem_formiga_teoria.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", a,
                           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final])
    print(final)
