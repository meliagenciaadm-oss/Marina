# Carrossel "Filmes que me fizeram chorar" (Marina). Gera slide-01..08.png em 1080x1350.
import os
D = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(D)
AM = "#F7E9A0"; FUNDO = "#1E1B2E"; ROXO = "#2C2742"
FILMES = [
  ("Klaus", "2019", "Era pra ser um filminho fofo de Natal. Saí destruída.", 3),
  ("História de um Casamento", "2019", "Aquela cena da carta. Só isso que eu vou dizer.", 4),
  ("Como Eu Era Antes de Você", "2016", "Eu sabia como ia terminar e chorei do mesmo jeito.", 5),
  ("A Culpa é das Estrelas", "2014", "Okay? Okay. 💔", 4),
  ("Sempre ao Seu Lado", "2009", "Filme de cachorro devia vir com aviso na capa.", 5),
  ("Marley & Eu", "2008", "Comecei rindo, terminei abraçada no travesseiro.", 4),
]
CSS = f"""*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1350px;overflow:hidden;font-family:'Inter Display','Noto Color Emoji';background:{FUNDO};color:#fff;position:relative}}
.star{{position:absolute;color:{AM};font-size:64px}}"""
def capa():
    return f"""<div style="position:absolute;inset:0;background:url('file://{D}/capa-beicinho.jpg') center 22%/cover"></div>
<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(20,16,30,.55) 0%,rgba(20,16,30,0) 45%)"></div>
<div style="position:absolute;top:120px;width:100%;text-align:center;font-weight:900;color:{AM};line-height:.92;letter-spacing:-2px;text-shadow:0 4px 18px rgba(0,0,0,.35)">
<div style="font-size:104px">FILMES QUE ME</div><div style="font-size:150px">FIZERAM</div><div style="font-size:150px">CHORAR</div>
<div style="font-size:50px;font-weight:700;letter-spacing:1px;margin-top:22px">EDIÇÃO NETFLIX 😭</div></div>
<span class="star" style="left:70px;top:300px">★</span><span class="star" style="right:70px;top:420px">★</span>
<div style="position:absolute;right:50px;bottom:50px;background:{AM};color:{FUNDO};font:800 36px 'Inter Display';padding:14px 30px;border-radius:40px">arrasta →</div>"""
def filme(i, t, ano, frase, n):
    return f"""<div style="position:absolute;inset:40px;border:3px solid {AM};border-radius:36px"></div>
<div style="position:absolute;left:100px;top:110px;font:900 260px/1 'Inter Display';color:{ROXO};-webkit-text-stroke:3px {AM}">{i:02d}</div>
<div style="position:absolute;left:100px;right:100px;top:470px">
<div style="font:900 {96 if len(t)<20 else 82}px/1.02 'Inter Display';color:{AM};letter-spacing:-2px">{t.upper()}</div>
<div style="font:600 40px 'Inter Display';color:#bdb6d6;margin-top:24px">{ano}</div>
<div style="font:600 54px/1.3 'Inter Display','Noto Color Emoji';margin-top:60px">“{frase}”</div></div>
<div style="position:absolute;left:100px;bottom:120px;font:700 34px 'Inter Display','Noto Color Emoji';color:#bdb6d6">NÍVEL DE CHORO&nbsp;&nbsp;<span style="font-size:50px">{'😭'*n}</span></div>
<span class="star" style="right:110px;top:140px">★</span>"""
def final():
    return f"""<div style="position:absolute;inset:40px;border:3px solid {AM};border-radius:36px"></div>
<div style="position:absolute;left:100px;right:100px;top:330px;text-align:center">
<div style="font:900 150px/1 'Inter Display';color:{AM};letter-spacing:-3px">E VOCÊ?</div>
<div style="font:700 64px/1.3 'Inter Display','Noto Color Emoji';margin-top:60px">Qual filme te destruiu?</div>
<div style="font:500 46px/1.4 'Inter Display','Noto Color Emoji';color:#bdb6d6;margin-top:40px">Me conta nos comentários que eu assisto<br>(e choro) 👇</div></div>
<span class="star" style="left:120px;top:200px">★</span><span class="star" style="right:120px;bottom:220px">★</span>"""
pages = [capa()] + [filme(i+1, *f) for i, f in enumerate(FILMES)] + [final()]
for k, body in enumerate(pages, 1):
    open(f"{D}/s{k:02d}.html","w").write(f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>")
print("html", len(pages))
