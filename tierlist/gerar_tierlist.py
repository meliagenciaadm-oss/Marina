"""Gera um vídeo vertical (1080x1920) de tier list de plot twists.

Uso: python3 gerar_tierlist.py [saida.mp4]
Para mudar itens/ranking, edite a lista FILMES abaixo (título, legenda, tier).
"""
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
SAIDA = sys.argv[1] if len(sys.argv) > 1 else "tierlist_plot_twists_livros.mp4"

TITULO = "TIER LIST"
SUBTITULO = "PLOT TWISTS DE LIVROS"

# (título em português, legenda (autor), tier) — na ordem em que aparecem no vídeo
FILMES = [
    ("Por Trás de Seus Olhos", "Sarah Pinborough", "C"),
    ("A Paciente Silenciosa", "Alex Michaelides", "S"),
    ("A Mulher na Janela", "A. J. Finn", "D"),
    ("Nunca Minta", "Freida McFadden", "A"),
    ("Verity", "Colleen Hoover", "B"),
    ("Nós Morávamos Aqui", "Marcus Kliewer", "A"),
    ("A Garota no Trem", "Paula Hawkins", "C"),
    ("Garota Exemplar", "Gillian Flynn", "S"),
    ("Objetos Cortantes", "Gillian Flynn", "B"),
    ("A Empregada", "Freida McFadden", "A"),
]

TIERS = [("S", (255, 82, 82)), ("A", (255, 159, 67)), ("B", (254, 211, 48)),
         ("C", (38, 222, 129)), ("D", (69, 170, 242))]

BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f = lambda s: ImageFont.truetype(BOLD, s)
F_TIT, F_SUB, F_TIER, F_TILE, F_TILE_ANO, F_BIG, F_BIG_ANO, F_END = (
    f(120), f(54), f(110), f(28), f(20), f(72), f(42), f(64))

TOP, ROW_H, GAP, LABEL_W = 360, 250, 12, 190
TILE_W, TILE_H, TILE_GAP = 205, ROW_H - 24, 12
BG = (18, 18, 24)

# tempos (segundos)
INTRO, POP, HOLD, MOVE, PAUSE, OUTRO = 1.5, 0.25, 1.15, 0.45, 0.25, 3.5
STEP = POP + HOLD + MOVE + PAUSE


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def wrap(draw, text, font, maxw):
    linhas, atual = [], ""
    for p in text.split():
        teste = (atual + " " + p).strip()
        if draw.textlength(teste, font=font) <= maxw or not atual:
            atual = teste
        else:
            linhas.append(atual)
            atual = p
    linhas.append(atual)
    return linhas


def slot(i):
    """Posição (x, y) do tile do filme i dentro da sua linha."""
    tier = FILMES[i][2]
    r = [t for t, _ in TIERS].index(tier)
    idx = sum(1 for j in range(i) if FILMES[j][2] == tier)
    x = LABEL_W + 20 + idx * (TILE_W + TILE_GAP)
    y = TOP + r * (ROW_H + GAP) + (ROW_H - TILE_H) // 2
    return x, y


def card(draw, x, y, w, h, nome, ano, cor, f_nome, f_ano):
    draw.rounded_rectangle([x, y, x + w, y + h], radius=int(18 * w / TILE_W) // 2 + 6,
                           fill=(40, 40, 52), outline=cor, width=max(4, int(6 * w / 700 * 2)))
    linhas = wrap(draw, nome.upper(), f_nome, w - 30)
    while f_nome.size > 10 and max(draw.textlength(l, font=f_nome) for l in linhas) > w - 24:
        f_nome = f(f_nome.size - 2)
        linhas = wrap(draw, nome.upper(), f_nome, w - 30)
    lh = f_nome.size + 8
    total = len(linhas) * lh + len(wrap(draw, str(ano), f_ano, w - 30)) * (f_ano.size + 6) + 10
    cy = y + (h - total) / 2
    for ln in linhas:
        tw = draw.textlength(ln, font=f_nome)
        draw.text((x + (w - tw) / 2, cy), ln, font=f_nome, fill="white")
        cy += lh
    sub = wrap(draw, str(ano), f_ano, w - 30)
    sh = f_ano.size + 6
    cy += 10
    for ln in sub:
        tw = draw.textlength(ln, font=f_ano)
        draw.text((x + (w - tw) / 2, cy), ln, font=f_ano, fill=(180, 180, 195))
        cy += sh


def cor_tier(t):
    return dict(TIERS)[t]


def frame(t):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # cabeçalho
    for txt, fnt, y, c in ((TITULO, F_TIT, 90, "white"), (SUBTITULO, F_SUB, 230, (254, 211, 48))):
        tw = d.textlength(txt, font=fnt)
        d.text(((W - tw) / 2, y), txt, font=fnt, fill=c)

    # linhas de tier
    for r, (nome, cor) in enumerate(TIERS):
        y = TOP + r * (ROW_H + GAP)
        d.rectangle([0, y, W, y + ROW_H], fill=(30, 30, 40))
        d.rectangle([0, y, LABEL_W, y + ROW_H], fill=cor)
        tw = d.textlength(nome, font=F_TIER)
        d.text(((LABEL_W - tw) / 2, y + (ROW_H - 130) / 2), nome, font=F_TIER, fill=BG)

    tl = t - INTRO
    atual = int(tl // STEP) if tl >= 0 else -1

    # filmes já posicionados
    for i in range(min(max(atual, 0), len(FILMES))):
        n, a, tier = FILMES[i]
        x, y = slot(i)
        card(d, x, y, TILE_W, TILE_H, n, a, cor_tier(tier), F_TILE, F_TILE_ANO)

    # filme atual (aparece grande no centro, depois voa para a linha)
    if 0 <= atual < len(FILMES):
        n, a, tier = FILMES[atual]
        lt = tl - atual * STEP
        BW, BH = 760, 520
        bx, by = (W - BW) / 2, (H - BH) / 2 + 60
        if lt < POP + HOLD:
            s = 0.6 + 0.4 * ease(lt / POP)
            w, h = BW * s, BH * s
            x, y = bx + (BW - w) / 2, by + (BH - h) / 2
            fn, fa = F_BIG, F_BIG_ANO
            cor = (255, 255, 255)
        else:
            p = ease((lt - POP - HOLD) / MOVE)
            sx, sy = slot(atual)
            x, y = bx + (sx - bx) * p, by + (sy - by) * p
            w, h = BW + (TILE_W - BW) * p, BH + (TILE_H - BH) * p
            fn = f(int(F_BIG.size + (F_TILE.size - F_BIG.size) * p))
            fa = f(int(F_BIG_ANO.size + (F_TILE_ANO.size - F_BIG_ANO.size) * p))
            cor = cor_tier(tier) if p > 0.5 else (255, 255, 255)
        # escurece o fundo enquanto o card está grande
        if lt < POP + HOLD:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, int(150 * ease(lt / POP))))
            img.paste(ov, (0, 0), ov)
            d = ImageDraw.Draw(img)
        card(d, x, y, w, h, n, a, cor, fn, fa)

    # final
    fim = INTRO + len(FILMES) * STEP
    if t >= fim:
        p = ease((t - fim) / 0.4)
        txt = "CONCORDA? COMENTA AÍ!"
        tw = d.textlength(txt, font=F_END)
        y = 1700 + (1 - p) * 120
        d.rounded_rectangle([(W - tw) / 2 - 30, y - 15, (W + tw) / 2 + 30, y + 90],
                            radius=24, fill=(255, 82, 82))
        d.text(((W - tw) / 2, y), txt, font=F_END, fill="white")
    return img


def main():
    total = INTRO + len(FILMES) * STEP + OUTRO
    n = int(total * FPS)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-f", "lavfi", "-t", f"{total}", "-i", "anullsrc=r=44100:cl=stereo",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
         "-c:a", "aac", "-shortest", "-movflags", "+faststart", SAIDA],
        stdin=subprocess.PIPE)
    for k in range(n):
        proc.stdin.write(frame(k / FPS).tobytes())
    proc.stdin.close()
    proc.wait()
    print(f"{SAIDA}: {total:.1f}s, {n} frames")


if __name__ == "__main__":
    main()
