# -*- coding: utf-8 -*-
"""Cardápio Spesso Adesso (Botafogo Praia Shopping): lê os 3 PDFs e gera
   adesso/{pt,en,es}/index.html, adesso/index.html, as imagens, os PDFs leves
   e o cartaz A4 com um QR code só (abre /adesso/, onde o cliente escolhe o idioma).

   Cardápio mudou: trocar os nomes em PDFS e DATA, rodar `py gerar.py`, commitar.
   Os endereços não mudam, então o cartaz impresso continua valendo.
"""
import html, re, sys, unicodedata
from pathlib import Path

import fitz
import qrcode
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

SITE = Path(__file__).resolve().parents[2]
OUT = SITE / "adesso"
MIX = Path.home() / "Desktop/Arquivos/1 - Spesso Franquias Ltda/Mix de Produtos"
DATA = "15/12/2026"
PDFS = {
    "pt": MIX / "[Cardápio ADESSO] 15 de dezembro de 2026 - PORTUGUES.pdf",
    "en": MIX / "[Cardápio ADESSO] 15 de dezembro de 2026 - INGLES.pdf",
    "es": MIX / "[Cardápio ADESSO] 15 de dezembro de 2026 - ESPANHOL.pdf",
}
CARTAZ_ANTIGO = MIX / "[ADESSO] QR Codes - antigos.pdf"
CARTAZ_NOVO = MIX / "[ADESSO] QR Code - A4.pdf"
BASE = "https://spesso.com.br/adesso/"
AZUL = "#135194"

T = {
    "pt": dict(lang="pt-BR", nome="Português", titulo="Cardápio Spesso Adesso", farinha="Produzido com farinha italiana",
               pdf="Baixar em PDF", atual="Cardápio de", secoes="Seções do cardápio", idiomas="Idioma"),
    "en": dict(lang="en", nome="English", titulo="Spesso Adesso Menu", farinha="Made with Italian flour",
               pdf="Download PDF", atual="Menu updated", secoes="Menu sections", idiomas="Language"),
    "es": dict(lang="es", nome="Español", titulo="Menú Spesso Adesso", farinha="Elaborado con harina italiana",
               pdf="Descargar PDF", atual="Menú del", secoes="Secciones del menú", idiomas="Idioma"),
}

# ---------------------------------------------------------------- letreiro
def _fonte():
    for p in (Path.home() / "AppData/Local/Microsoft/Windows/Fonts/Chocolatier.ttf", Path("C:/Windows/Fonts/Chocolatier.ttf")):
        if p.exists():
            return TTFont(p)
    sys.exit("Falta a fonte Chocolatier instalada no Windows.")

FONTE = _fonte()
GS, CMAP, UPM = FONTE.getGlyphSet(), FONTE.getBestCmap(), FONTE["head"].unitsPerEm

def letreiro(texto, classe="let", cor="currentColor"):
    """Título desenhado em curvas (a fonte do cardápio não vai para o site)."""
    texto, x, partes = texto.replace("`", "’"), 0, []
    for c in texto:
        g = CMAP.get(ord(c))
        if g is None:
            sys.exit(f"Sem desenho para {c!r} em {texto!r}")
        pen = SVGPathPen(GS, ntos=lambda v: str(round(v)))
        GS[g].draw(pen)
        if pen.getCommands():
            partes.append(f'<path transform="translate({round(x)} 0)" d="{pen.getCommands()}"/>')
        x += GS[g].width
    topo, base = round(UPM * .98), round(UPM * .26)
    return (f'<svg class="{classe}" style="aspect-ratio:{x/(topo+base):.3f}" viewBox="0 {-topo} {round(x)} {topo+base}" '
            f'fill="{cor}" aria-hidden="true"><g transform="scale(1 -1)">{"".join(partes)}</g></svg>')

# ---------------------------------------------------------------- leitura
def limpa(s):
    s = s.replace("ﬁ", "fi").replace("ﬂ", "fl").replace("`", "’")
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r" \.$", ".", s)
    s = re.sub(r"\((\d+) (\w+\.?)\)", "(\\1\u00a0\\2)", s)   # "(10 unid.)" não quebra no meio
    return re.sub(r"\.\.$", ".", s)

def spans(pagina):
    out = []
    for b in pagina.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                if s["text"].strip() and "Oswald" not in s["font"]:
                    out.append(dict(t=s["text"], f=s["font"], z=s["size"], c=s["color"], x=s["origin"][0], y=s["origin"][1]))
    return out

def display(s):
    return "Chocolatier" in s["f"] or "Display" in s["f"]

def prato_do_dia(pag):
    ss = spans(pag)
    grandes = sorted((s for s in ss if display(s) and s["z"] > 50), key=lambda s: s["y"])
    arco = "".join(s["text"] for s in sorted(
        (x for b in pag.get_text("dict")["blocks"] for l in b.get("lines", []) for x in l["spans"] if 13 < x["size"] < 13.5 and ("Choc" in x["font"] or "Display" in x["font"])),
        key=lambda s: s["bbox"][0]))
    arco = re.sub(r"(?i)^(set|men[uú])\s*", r"\1 ", arco)
    formula = next(s for s in ss if display(s) and "+" in s["t"])
    preco = next(s for s in ss if re.fullmatch(r"\d+,\d\d", s["t"].strip()))
    opcoes = []
    resto = sorted((s for s in ss if s["y"] > 560), key=lambda s: (s["y"], s["x"]))
    for s in resto:
        if display(s):
            opcoes.append([s["t"].strip(), ""])
        elif opcoes:
            opcoes[-1][1] = limpa(opcoes[-1][1] + " " + s["t"])
    escolha = next(s for s in ss if s["c"] == 0xFFFFFF)
    return dict(kicker=limpa(arco), titulo=" ".join(s["t"].strip() for s in grandes), formula=formula["t"].strip(),
                preco="R$ " + preco["t"].strip(), escolha=limpa(escolha["t"]), opcoes=opcoes)

def secoes(doc):
    secs, veg = [], False
    for n in range(2, len(doc)):
        ss = spans(doc[n])
        if n == 5:   # pizzas: título grande + palavra espaçada embaixo
            tit = next(s for s in ss if display(s) and s["z"] > 40)
            letras = sorted((s for s in ss if display(s) and s["z"] < 25), key=lambda s: s["x"])
            secs.append(dict(t=tit["t"].strip(), sub="".join(s["t"].replace(" ", "") for s in letras), itens=[], nota="", extra="", farinha=True, z=49))
            ss = [s for s in ss if not display(s)]
        for col in (0, 1):
            cs = sorted((s for s in ss if (s["x"] >= 290) == bool(col)), key=lambda s: (s["y"], s["x"]))
            linhas = []
            for s in cs:   # junta o que está na mesma linha
                if linhas and abs(linhas[-1][0]["y"] - s["y"]) < 3:
                    linhas[-1].append(s)
                else:
                    linhas.append([s])
            for s in (s for l in linhas for s in sorted(l, key=lambda s: s["x"])):
                t, item = s["t"], (secs[-1]["itens"][-1] if secs and secs[-1]["itens"] else None)
                if display(s):
                    if secs and s["z"] > 40 and secs[-1]["z"] > 40 and not secs[-1]["itens"]:
                        secs[-1]["t"] += " " + t.strip()
                    else:
                        secs.append(dict(t=t.strip(), sub="", itens=[], nota="", extra="", farinha=s["z"] > 40, z=s["z"]))
                elif s["c"] == 0xFFFFFF:
                    veg = limpa(t)
                elif s["z"] < 8.2:
                    secs[-1]["extra"] = limpa(secs[-1]["extra"] + " " + t)
                elif "ExtraBold" in s["f"] and 11.2 < s["z"] < 13:
                    secs[-1]["nota"] = limpa(secs[-1]["nota"] + " " + t)
                elif "ExtraBold" in s["f"]:
                    item["det"].append([limpa(t), ""])
                elif "Light" in s["f"]:
                    item["det"][-1][1] = limpa(item["det"][-1][1] + " " + t)
                elif "Itali" in s["f"]:
                    item["desc"] = limpa(item["desc"] + " " + t)
                elif "Bold" in s["f"]:
                    if s["c"] == 0 or "R$" not in t:
                        if item is None or item["preco"]:
                            item = dict(nome="", preco="", desc="", det=[], veg=veg)
                            veg = False
                            secs[-1]["itens"].append(item)
                        item["nome"] = limpa(item["nome"] + " " + t).rstrip("| ")
                    else:
                        item["preco"] = "R$ " + re.search(r"\d+,\d\d", t).group()
                else:
                    sys.exit(f"Trecho não reconhecido na p.{n+1}: {s}")
    return secs

# ---------------------------------------------------------------- páginas
E = lambda s: html.escape(s).replace("R$ ", "R$&nbsp;")
def frase(s):
    """Rótulo acessível do letreiro: a fonte mistura maiúscula e minúscula só pelo desenho."""
    return E(s.replace("`", "’").strip().capitalize())

CAB = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{titulo}</title>
<meta name="description" content="Spesso Adesso · Botafogo Praia Shopping, Rio de Janeiro"/>
<meta property="og:title" content="{titulo}"/>
<meta property="og:image" content="https://spesso.com.br/adesso/img/casa.webp"/>
<meta name="theme-color" content="#ffffff"/>
<link rel="canonical" href="{url}"/>
<link rel="alternate" hreflang="pt-BR" href="https://spesso.com.br/adesso/pt/"/>
<link rel="alternate" hreflang="en" href="https://spesso.com.br/adesso/en/"/>
<link rel="alternate" hreflang="es" href="https://spesso.com.br/adesso/es/"/>
<link rel="preconnect" href="https://fonts.googleapis.com"/>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/>
<link href="https://fonts.googleapis.com/css2?family=Montserrat:ital,wght@0,400;0,600;0,700;0,800;1,500&display=swap" rel="stylesheet"/>
<link rel="stylesheet" href="/adesso/adesso.css"/>
</head>
"""

def idiomas(atual):
    t = T[atual]
    return f'<nav class="idiomas" aria-label="{t["idiomas"]}">' + "".join(
        f'<a href="/adesso/{k}/" lang="{v["lang"]}"' + (' aria-current="page"' if k == atual else "") + f'>{v["nome"]}</a>'
        for k, v in T.items()) + "</nav>"

def pagina(k, dia, secs):
    t = T[k]
    h = [CAB.format(lang=t["lang"], titulo=t["titulo"], url=f"{BASE}{k}/"), "<body>",
         f'<header class="topo"><a href="/adesso/"><img class="logo" src="/adesso/img/logo.svg" alt="Spesso Adesso" width="208" height="90"/></a>{idiomas(k)}'
         f'<img class="casa" src="/adesso/img/casa.webp" alt="" width="1500" height="700"/><h1 class="so-leitor">{t["titulo"]}</h1></header>']
    h.append(f'<nav class="secoes" aria-label="{t["secoes"]}"><div><a href="#dia">{frase(dia["titulo"])}</a>' + "".join(
        f'<a href="#s{i}">{frase(s["t"] if not s["sub"] or k != "en" else "Pizzas")}</a>' for i, s in enumerate(secs)) + "</div></nav>")
    h.append("<main>")
    h.append(f'<section class="dia" id="dia"><p class="kicker">{E(dia["kicker"])}</p>'
             f'<h2 aria-label="{frase(dia["titulo"])}">{letreiro(dia["titulo"])}</h2>'
             f'<p class="formula">{E(dia["formula"].upper())}</p><p class="valor">{E(dia["preco"])}</p>'
             f'<div class="opcoes"><p class="escolha">{E(dia["escolha"])}</p>' + "".join(
                 f'<h3 aria-label="{frase(a)}">{letreiro(a)}</h3><p>{E(b)}</p>' for a, b in dia["opcoes"]) + "</div></section>")
    for i, s in enumerate(secs):
        inteiro = (s["t"] + " " + s["sub"]).strip()
        h.append(f'<section id="s{i}"><h2 aria-label="{frase(inteiro)}">{letreiro(s["t"])}'
                 + (f'<span class="sub" aria-hidden="true">{E(s["sub"].upper())}</span>' if s["sub"] else "") + "</h2>")
        if s["nota"]:
            h.append(f'<p class="nota">{E(s["nota"])}</p>')
        if s["farinha"]:
            h.append(f'<p class="farinha"><i aria-hidden="true"></i>{t["farinha"]}</p>')
        h.append('<div class="itens">')
        for it in s["itens"]:
            h.append("<article>" + (f'<span class="veg">{E(it["veg"])}</span>' if it["veg"] else "")
                     + f'<h3><span>{E(it["nome"])}</span> <b>{E(it["preco"])}</b></h3>'
                     + (f'<p class="desc">{E(it["desc"])}</p>' if it["desc"] else "")
                     + "".join(f'<p class="det"><b>{E(a)}</b> {E(b)}</p>' for a, b in it["det"]) + "</article>")
        h.append("</div>")
        if s["extra"]:
            h.append(f'<p class="extra">{E(s["extra"].lstrip("+"))}</p>')
        h.append("</section>")
    h.append("</main>")
    h.append(f'<footer><img class="mar" src="/adesso/img/mar.webp" alt="" loading="lazy" width="1500" height="490"/><div>'
             f'<p><a class="baixar" href="/adesso/pdf/cardapio-adesso-{k}.pdf">{t["pdf"]}</a></p>{idiomas(k)}'
             f'<p>Botafogo Praia Shopping · Rio de Janeiro<br/><a href="https://instagram.com/spesso.rio" rel="noopener">@spesso.rio</a></p>'
             f'<p class="versao">{t["atual"]} {DATA}</p></div></footer></body></html>\n')
    return "\n".join(h)

def entrada():
    return (CAB.format(lang="pt-BR", titulo="Spesso Adesso · Cardápio · Menu · Menú", url=BASE)
            + '<body class="entrada"><main><h1><img class="logo" src="/adesso/img/logo.svg" alt="Spesso Adesso" width="208" height="90"/></h1>'
            + '<nav aria-label="Idioma · Language">' + "".join(
                f'<a href="/adesso/{k}/" lang="{v["lang"]}" aria-label="{v["nome"]}">{letreiro(v["nome"].upper())}</a>' for k, v in T.items())
            + '</nav></main><img class="casa" src="/adesso/img/casa.webp" alt="" width="1500" height="700"/></body></html>\n')

# ---------------------------------------------------------------- imagens
def acha(p):
    """O acento do nome do arquivo pode vir decomposto (Mac) ou composto."""
    n = lambda x: unicodedata.normalize("NFC", x)
    return next((f for f in p.parent.iterdir() if n(f.name) == n(p.name)), None) or sys.exit(f"Não achei {p}")

def letras(s):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", s).lower())

def confere(k, doc, pag):
    """Nenhuma linha de texto do PDF pode faltar na página."""
    corpo = re.sub(r"<(head|style).*?</\1>", "", pag, flags=re.S)
    rot = " ".join(re.findall(r'aria-label="([^"]*)"', corpo))
    tudo = letras(html.unescape(re.sub(r"<[^>]+>", " ", corpo) + rot))
    falta = [s["t"] for n in range(1, len(doc)) for s in spans(doc[n]) if letras(s["t"]) not in tudo]
    print(k, "texto do PDF ausente na página:", falta or "nada")

def imagens(doc):
    (OUT / "img").mkdir(parents=True, exist_ok=True)
    def corta(n, y0, y1, nome, larg=1500):
        p = doc[n]
        pm = p.get_pixmap(dpi=200, clip=fitz.Rect(0, y0, p.rect.width, y1))
        im = Image.frombytes("RGB", (pm.width, pm.height), pm.samples)
        im = im.resize((larg, round(im.height * larg / im.width)), Image.LANCZOS)
        im.save(OUT / "img" / nome, quality=80, method=6)
        print(nome, im.size, (OUT / "img" / nome).stat().st_size // 1024, "KB")
    corta(0, 335, 613, "casa.webp")
    corta(2, 684, 842, "mar.webp")
    im = Image.open(__import__("io").BytesIO(doc.extract_image(doc[1].get_images()[0][0])["image"])).convert("RGB")
    im = im.resize((1200, round(im.height * 1200 / im.width)), Image.LANCZOS)
    im.save(OUT / "img/estrada.webp", quality=78, method=6)
    print("estrada.webp", im.size)

def logo():
    d = fitz.open(CARTAZ_ANTIGO)
    p = d[0]
    for im in p.get_images():
        p.delete_image(im[0])
    p.set_cropbox(fitz.Rect(186, 96, 380, 184))
    svg = p.get_svg_image(text_as_path=True)
    svg = re.sub(r"<image\b.*?/>", "", svg, flags=re.S)   # sobra das fotos apagadas
    (OUT / "img/logo.svg").write_text(svg, encoding="utf-8")
    print("logo.svg", len(svg) // 1024, "KB")

def pdf_leve(k, doc):
    (OUT / "pdf").mkdir(parents=True, exist_ok=True)
    doc.rewrite_images(dpi_threshold=170, dpi_target=150, quality=80)
    f = OUT / "pdf" / f"cardapio-adesso-{k}.pdf"
    doc.set_metadata({"title": T[k]["titulo"]})
    doc.save(f, garbage=4, deflate=True)
    print(f.name, f.stat().st_size // 1024, "KB")

# ---------------------------------------------------------------- cartaz
def qr_svg(url):
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q, border=0)
    q.add_data(url)
    q.make(fit=True)
    m = q.get_matrix()
    d = "".join(f"M{x} {y}h1v1h-1z" for y, l in enumerate(m) for x, v in enumerate(l) if v)
    return f'<svg viewBox="0 0 {len(m)} {len(m)}" shape-rendering="crispEdges"><path d="{d}"/></svg>'

def cartaz():
    from playwright.sync_api import sync_playwright
    import base64
    d = fitz.open(CARTAZ_ANTIGO)
    xref = max(d[0].get_images(), key=lambda i: i[2])[0]
    img = d.extract_image(xref)
    fundo = f'data:image/{img["ext"]};base64,' + base64.b64encode(img["image"]).decode()
    lg = "data:image/svg+xml;base64," + base64.b64encode((OUT / "img/logo.svg").read_bytes()).decode()
    nomes = "".join(f"<p>{letreiro(x)}</p>" for x in ("MENU",))
    linguas = "<i></i>".join(f"<span>{v['nome']}</span>" for v in T.values())
    doc = f"""<!DOCTYPE html><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@600&display=swap"><title>Spesso Adesso · Cardápio</title><style>
@page{{size:210mm 297mm;margin:0}}*{{box-sizing:border-box;margin:0}}
body{{width:210mm;height:297mm;position:relative;overflow:hidden;color:{AZUL};background:#fff}}
.fundo{{position:absolute;inset:0;width:210mm;height:297mm}}
.col{{position:absolute;left:78mm;right:8mm;top:0;bottom:0;display:flex;flex-direction:column;align-items:center}}
.logo{{width:104mm;margin-top:36mm}}
.nomes{{margin-top:12mm}}.nomes p{{display:flex;justify-content:center}}
.let{{height:30mm;display:block}}
.q{{width:92mm;height:92mm;border:.8mm solid {AZUL};padding:9mm;margin-top:7mm;background:#fff}}.q svg{{width:100%;height:100%;display:block}}
.linguas{{display:flex;align-items:center;gap:3.5mm;margin-top:8mm;font:600 5.4mm Montserrat,sans-serif}}.linguas i{{width:1.3mm;height:1.3mm;border-radius:50%;background:{AZUL}}}
</style><img class="fundo" src="{fundo}"><div class="col"><img class="logo" src="{lg}"><div class="nomes">{nomes}</div><div class="q">{qr_svg(BASE)}</div><div class="linguas">{linguas}</div></div>"""
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.set_content(doc, wait_until="networkidle")
        pg.evaluate("document.fonts.ready")
        pg.pdf(path=str(CARTAZ_NOVO), width="210mm", height="297mm", print_background=True, prefer_css_page_size=True)
        b.close()
    print("cartaz:", CARTAZ_NOVO, len(fitz.open(CARTAZ_NOVO)), "página(s)")


if __name__ == "__main__":
    docs = {k: fitz.open(acha(p)) for k, p in PDFS.items()}
    dados = {k: (prato_do_dia(d[1]), secoes(d)) for k, d in docs.items()}
    # Trava: os 3 idiomas têm de ter as mesmas seções, itens, preços e selos, na mesma ordem.
    forma = {k: [dia["preco"], len(dia["opcoes"])] + [[(i["preco"], bool(i["veg"]), len(i["det"])) for i in s["itens"]] for s in secs]
             for k, (dia, secs) in dados.items()}
    for k in ("en", "es"):
        if forma[k] != forma["pt"]:
            for a, b, s in zip(forma["pt"], forma[k], [0, 0] + dados["pt"][1]):
                if a != b:
                    print("DIFERENTE", k, s and s["t"], "\n pt", a, "\n", k, b)
            sys.exit("Os idiomas não batem: nada foi gravado.")
    print("itens por idioma:", sum(len(s["itens"]) for s in dados["pt"][1]), "· seções:", [s["t"] for s in dados["pt"][1]])
    for k, (dia, secs) in dados.items():
        (OUT / k).mkdir(parents=True, exist_ok=True)
        pag = pagina(k, dia, secs)
        confere(k, docs[k], pag)
        (OUT / k / "index.html").write_text(pag, encoding="utf-8")
    (OUT / "index.html").write_text(entrada(), encoding="utf-8")
    imagens(docs["pt"])
    logo()
    for k, d in docs.items():
        pdf_leve(k, d)
    cartaz()
