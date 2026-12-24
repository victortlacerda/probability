r"""Documento neutro e três renderizadores (HTML, PDF e Word) no padrão da ABNT.

Baseado no gerador de memórias do repositório victortlacerda/solo-grampeado. Mudanças: o PDF sai direto do Python
(ReportLab), com número de página no sumário, sem LaTeX, navegador ou internet; entram folha de rosto, resumo e
listas de siglas e de símbolos com a explicação de cada um.

Regras seguidas (NBR 10719, relatório técnico; NBR 14724, NBR 6024, NBR 6027, NBR 6028, NBR 10520 e NBR 6023):

- A4, margens superior e esquerda de 3 cm, inferior e direita de 2 cm; Times New Roman 12, espaço 1,5, justificado,
  recuo de 1,25 cm; número da página no canto superior direito, contado da folha de rosto e visível a partir da introdução;
- seções numeradas em até três níveis, primárias em maiúsculas e negrito;
- identificação de tabelas e figuras acima e fonte abaixo, em corpo 10; tabelas só com traços horizontais;
- equações numeradas à direita; referências em ordem alfabética, à esquerda e em espaço simples.

As equações usam o subconjunto de LaTeX do mathtext (Matplotlib), para sair iguais nos três formatos.
"""
from __future__ import annotations

import base64
import html
import io
import re
from functools import lru_cache
from pathlib import Path

FONTE_PADRAO = "elaborada pelo programa"


class Documento:
    """Conteúdo do relatório, sem formatação.

    ``meta`` aceita empresa, autor, obra, local, data, ano e natureza (texto da folha de rosto).
    ``artigo``: preenchido com ``titulo_en``, ``abstract`` e ``keywords``, troca a capa e as listas pela abertura de
    artigo da NBR 6022 (título, autor, resumo e abstract na primeira página).
    """

    def __init__(self, titulo, subtitulo="", meta=None):
        self.titulo, self.subtitulo, self.meta = titulo, subtitulo, dict(meta or {})
        self.blocos, self.refs, self.siglas, self.simbolos = [], [], [], []
        self.resumo, self.palavras = "", []
        self.artigo: dict | None = None

    def h(self, nivel, texto):
        """Título de seção; a numeração é automática."""
        self.blocos.append(("h", nivel, texto))

    def apendice(self, texto):
        """Apêndice com letra automática."""
        self.blocos.append(("ap", texto))

    def p(self, texto):
        """Parágrafo; ``**negrito**`` é aceito."""
        self.blocos.append(("p", texto))

    def eq(self, latex):
        """Equação numerada."""
        self.blocos.append(("eq", latex))

    def lista(self, itens):
        """Lista com marcadores."""
        self.blocos.append(("lista", list(itens)))

    def tab(self, cab, linhas, titulo, nota=None, fonte=None, larguras=None):
        """Tabela: ``titulo`` vai acima; ``fonte`` e ``nota``, abaixo. ``larguras`` são proporções."""
        self.blocos.append(("tab", list(cab), [[str(c) for c in l] for l in linhas], titulo, nota,
                            fonte or FONTE_PADRAO, larguras))

    def img(self, png: bytes, legenda, fonte=None):
        """Figura em PNG."""
        self.blocos.append(("img", png, legenda, fonte or FONTE_PADRAO))


def _estrutura(doc):
    cont, n = [0, 0, 0], {"tab": 0, "img": 0, "eq": 0, "ap": 0}
    saida, sumario, figs, tabs = [], [], [], []
    for b in doc.blocos:
        if b[0] == "h":
            nv = min(b[1], 3)
            cont[nv - 1] += 1
            cont[nv:] = [0] * (3 - nv)
            num = ".".join(map(str, cont[:nv]))
            sumario.append((nv, num, b[2]))
            saida.append(("h", nv, num, b[2]))
            continue
        if b[0] in n:
            n[b[0]] += 1
        if b[0] == "ap":
            t = f"APÊNDICE {chr(64 + n['ap'])} – {b[1]}"
            sumario.append((1, "", t))
            saida.append(("ap", t))
        elif b[0] == "tab":
            tabs.append((n["tab"], b[3]))
            saida.append(("tab", n["tab"], *b[1:]))
        elif b[0] == "img":
            figs.append((n["img"], b[2]))
            saida.append(("img", n["img"], *b[1:]))
        elif b[0] == "eq":
            saida.append(("eq", n["eq"], b[1]))
        else:
            saida.append(b)
    # as referências vêm antes dos apêndices
    corte = next((i for i, b in enumerate(saida) if b[0] == "ap"), len(saida))
    saida.insert(corte, ("refs", sorted(doc.refs, key=lambda r: r.replace("*", "").lower())))
    k = next((i for i, s in enumerate(sumario) if s[2].startswith("APÊNDICE")), len(sumario))
    sumario.insert(k, (1, "", "REFERÊNCIAS"))
    return saida, sumario, figs, tabs


def _colunas_de_texto(linhas):
    """Colunas com frases, que ficam alinhadas à esquerda; as de números ficam centradas."""
    return {i for l in linhas for i, c in enumerate(l) if len(c) > 38} | {0}


def _abertura(doc):
    """Blocos da abertura de artigo: (estilo, texto)."""
    a, m = doc.artigo, doc.meta
    b = [("titulo", doc.titulo.upper()), ("centro", doc.subtitulo), ("centro", m.get("autor")), ("centro", ", ".join(x for x in (m.get("empresa"), m.get("local"), m.get("ano")) if x)),
         ("secao", "RESUMO"), ("resumo", doc.resumo), ("resumo", f"**Palavras-chave**: {'; '.join(doc.palavras)}."),
         ("titulo", a["titulo_en"].upper()), ("secao", "ABSTRACT"), ("resumo", a["abstract"]), ("resumo", f"**Keywords**: {'; '.join(a['keywords'])}.")]
    return [(e, t) for e, t in b if t]


def _partes(texto):
    """Alterna trechos normais e em negrito."""
    return [(t, bool(i % 2)) for i, t in enumerate(texto.split("**")) if t]


def _marca(texto, tag="b"):
    s = "".join(f"<{tag}>{html.escape(t)}</{tag}>" if n else html.escape(t) for t, n in _partes(texto))
    return re.sub("[₀-₉]", lambda m: f"<sub>{ord(m[0]) - 0x2080}</sub>", s)  # a fonte do PDF não tem esses sinais


def _rosto(doc):
    m = doc.meta
    return m.get("natureza") or ("Relatório técnico com memória de cálculo"
                                 + (f", referente à obra {m['obra']}" if m.get("obra") else "") + ".")


@lru_cache(maxsize=512)
def equacao(latex: str, formato: str = "png", dpi: int = 300):
    """Imagem da equação em corpo 12: (bytes, largura em pt, altura em pt)."""
    from matplotlib import rc_context
    from matplotlib.figure import Figure
    latex = latex.replace(r"\frac", r"\dfrac")  # frações em tamanho normal
    with rc_context({"mathtext.fontset": "stix", "svg.fonttype": "path"}):
        f = Figure(figsize=(.01, .01))
        f.text(0, 0, f"${latex}$", fontsize=12)
        b = io.BytesIO()
        f.savefig(b, format=formato, dpi=dpi, bbox_inches="tight", pad_inches=.03)
    if formato == "png":
        from PIL import Image
        w, h = Image.open(io.BytesIO(b.getvalue())).size
        return b.getvalue(), w * 72 / dpi, h * 72 / dpi
    w, h = re.search(rb'width="([\d.]+)pt" height="([\d.]+)pt"', b.getvalue()).groups()
    return b.getvalue(), float(w), float(h)


# ------------------------------------------------------------------ HTML
CSS = """
@page { size: A4; margin: 3cm 2cm 2cm 3cm; }
body { font: 12pt/1.5 'Times New Roman', Times, serif; color: #000; background: #fff; max-width: 16cm;
       margin: 1.5cm auto; padding: 0 1cm; text-align: justify; }
.capa { min-height: 23cm; display: flex; flex-direction: column; justify-content: space-between; text-align: center;
        break-after: page; border-bottom: 1px solid #000; margin-bottom: 2cm; }
.capa .t { font-weight: bold; text-transform: uppercase; } .capa .nat { margin: 1.5cm 0 0 8cm; text-align: justify; line-height: 1; }
.prelim { break-after: page; } .prelim h1 { text-align: center; }
.prelim p, .refs p, .ident, .fonte { text-indent: 0; }
.prelim .n2 { padding-left: 1cm; } .prelim .n3 { padding-left: 2cm; } .prelim a { color: inherit; text-decoration: none; }
.prelim .item p { margin: 0; text-align: left; }
h1, h2, h3 { font-size: 12pt; margin: 1.5em 0 .75em; text-align: left; break-after: avoid; }
h1 { text-transform: uppercase; } h3 { font-weight: normal; font-style: italic; }
p { margin: 0 0 .5em; text-indent: 1.25cm; }
.ident { font-size: 10pt; text-align: center; margin: 1em 0 .2em; line-height: 1.2; break-after: avoid; }
.fonte { font-size: 10pt; margin: .2em 0 0; line-height: 1.2; text-align: left; }
.rolagem { overflow-x: auto; margin-bottom: 0; }
table { border-collapse: collapse; margin: 0 auto; font-size: 10pt; line-height: 1.2; border-top: 1.2px solid #000; border-bottom: 1.2px solid #000; }
th { border-bottom: .8px solid #000; padding: 3px 6px; vertical-align: bottom; } td { padding: 2px 6px; vertical-align: top; text-align: center; }
td:first-child, th:first-child { text-align: left; }
.siglas td { text-align: left; }
figure { margin: 1em 0; break-inside: avoid; } figure img { max-width: 100%; }
.eq { display: flex; align-items: center; margin: .6em 0; } .eq .c { flex: 1; text-align: center; } .eq img { max-width: 100%; }
.refs p { text-align: left; line-height: 1; margin: 0 0 1em; }
@media print { body { margin: 0; padding: 0; max-width: none; } .capa { border: 0; margin: 0; } }
"""


def para_html(doc: Documento) -> str:
    """HTML em um arquivo só, com figuras e equações embutidas (abre sem internet)."""
    blocos, sumario, figs, tabs = _estrutura(doc)
    e, m = html.escape, doc.meta
    out = [f"<!DOCTYPE html><html lang='pt-BR'><head><meta charset='utf-8'><title>{e(doc.titulo)}</title><style>{CSS}</style></head><body>"]
    if doc.artigo:
        tag = {"titulo": "<h1 style='text-align:center'>{}</h1>", "centro": "<p style='text-align:center;text-indent:0'>{}</p>", "secao": "<h2 style='text-align:center'>{}</h2>", "resumo": "<p style='text-indent:0;line-height:1.15'>{}</p>"}
        out += [tag[k].format(_marca(t)) for k, t in _abertura(doc)]
    rod = f"<div>{e(m.get('local') or '')}<br>{e(m.get('ano') or '')}</div>"
    tit = f"<span class=t>{e(doc.titulo)}</span>" + (f"<br>{e(doc.subtitulo)}" if doc.subtitulo else "")
    if not doc.artigo:
        out.append(f"<div class=capa><div class=t>{e(m.get('empresa') or m.get('autor') or '')}</div><div>{tit}</div>{rod}</div>")
        out.append(f"<div class=capa><div class=t>{e(m.get('autor') or '')}</div><div>{tit}<p class=nat>{e(_rosto(doc))}</p></div>{rod}</div>")
        if doc.resumo:
            out.append(f"<div class=prelim><h1>Resumo</h1><p>{_marca(doc.resumo)}</p><p><b>Palavras-chave</b>: {e('; '.join(doc.palavras))}.</p></div>")
        for nome, itens, rot in (("Lista de figuras", figs, "Figura"), ("Lista de tabelas", tabs, "Tabela")):
            if itens:
                out.append(f"<div class='prelim item'><h1>{nome}</h1>" + "".join(f"<p><a href='#{rot}{n}'>{rot} {n} – {e(t)}</a></p>" for n, t in itens) + "</div>")
        for nome, itens in (("Lista de abreviaturas e siglas", doc.siglas), ("Lista de símbolos", doc.simbolos)):
            if itens:
                out.append(f"<div class='prelim siglas'><h1>{nome}</h1><table>" + "".join(
                    f"<tr><td><b>{e(a)}</b></td><td>{e(b)}: {e(c)}.</td></tr>" for a, b, c in itens) + "</table></div>")
        out.append("<div class='prelim item'><h1>Sumário</h1>" + "".join(
            f"<p class=n{nv}><a href='#s{i}'>{num} {e(t.upper() if nv == 1 else t)}</a></p>" for i, (nv, num, t) in enumerate(sumario)) + "</div>")
    k = 0
    for b in blocos:
        if b[0] == "h":
            out.append(f"<h{b[1]} id=s{k}>{b[2]} {e(b[3])}</h{b[1]}>")
            k += 1
        elif b[0] == "ap":
            out.append(f"<h1 id=s{k} style='text-align:center'>{e(b[1])}</h1>")
            k += 1
        elif b[0] == "refs":
            out.append(f"<h1 id=s{k} style='text-align:center'>Referências</h1><div class=refs>" + "".join(f"<p>{_marca(r)}</p>" for r in b[1]) + "</div>")
            k += 1
        elif b[0] == "p":
            out.append(f"<p>{_marca(b[1])}</p>")
        elif b[0] == "lista":
            out.append("<ul>" + "".join(f"<li>{_marca(i)}</li>" for i in b[1]) + "</ul>")
        elif b[0] == "eq":
            svg, w, _ = equacao(b[2], "svg")
            out.append(f"<div class=eq><div class=c><img style='width:{w:.1f}pt' alt=\"{e(b[2], True)}\" "
                       f"src='data:image/svg+xml;base64,{base64.b64encode(svg).decode()}'></div><div>({b[1]})</div></div>")
        elif b[0] == "tab":
            _, n, cab, linhas, tit, nota, fonte, _l = b
            out.append(f"<p class=ident id=Tabela{n}>Tabela {n} – {e(tit)}</p><div class=rolagem><table><tr>" + "".join(f"<th>{e(c)}</th>" for c in cab) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td style='text-align:left'>{_marca(c)}</td>" if i in _colunas_de_texto(linhas) else f"<td>{_marca(c)}</td>" for i, c in enumerate(l)) + "</tr>" for l in linhas)
                       + f"</table></div><p class=fonte>Fonte: {e(fonte)}.</p>" + (f"<p class=fonte>Nota: {e(nota)}</p>" if nota else "") + "<p></p>")
        elif b[0] == "img":
            _, n, png, leg, fonte = b
            out.append(f"<figure id=Figura{n}><p class=ident>Figura {n} – {e(leg)}</p><img alt='{e(leg, True)}' src='data:image/png;base64,"
                       f"{base64.b64encode(png).decode()}'><p class=fonte>Fonte: {e(fonte)}.</p></figure>")
    return "\n".join(out) + "</body></html>"


# ------------------------------------------------------------------ PDF
def _fontes_pdf():
    """Times New Roman do sistema; sem ela, STIX (parecida, vem com o Matplotlib)."""
    from matplotlib import get_data_path
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    if "ABNT" in pdfmetrics.getRegisteredFontNames():
        return
    win, stix = Path("C:/Windows/Fonts"), Path(get_data_path()) / "fonts" / "ttf"
    arqs = [win / f for f in ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf")]
    if not all(a.exists() for a in arqs):
        arqs = [stix / f for f in ("STIXGeneral.ttf", "STIXGeneralBol.ttf", "STIXGeneralItalic.ttf", "STIXGeneralBolIta.ttf")]
    nomes = ("ABNT", "ABNT-B", "ABNT-I", "ABNT-BI")
    for n, a in zip(nomes, arqs):
        pdfmetrics.registerFont(TTFont(n, str(a)))
    pdfmetrics.registerFontFamily("ABNT", *nomes)


def para_pdf(doc: Documento) -> bytes:
    """PDF completo, com sumário e listas paginados."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, NextPageTemplate, PageBreak,
                                    PageTemplate, Paragraph, Spacer, Table, TableStyle)
    from reportlab.platypus.tableofcontents import TableOfContents
    _fontes_pdf()
    blocos, _, figs, tabs = _estrutura(doc)
    m, e, W = doc.meta, html.escape, 16 * cm
    S = lambda nome, **k: ParagraphStyle(nome, **{"fontName": "ABNT", "fontSize": 12, "leading": 18, **k})
    corpo = S("corpo", alignment=TA_JUSTIFY, firstLineIndent=1.25 * cm, spaceAfter=3)
    simples = S("simples", leading=14, alignment=TA_JUSTIFY)
    esq = S("esq", leading=14, spaceAfter=12)
    centro = S("centro", alignment=TA_CENTER)
    pre = S("pre", fontName="ABNT-B", alignment=TA_CENTER, spaceAfter=18)
    hs = {1: S("h1", fontName="ABNT-B", spaceBefore=18, spaceAfter=12, keepWithNext=1),
          2: S("h2", fontName="ABNT-B", spaceBefore=14, spaceAfter=8, keepWithNext=1),
          3: S("h3", fontName="ABNT-I", spaceBefore=12, spaceAfter=6, keepWithNext=1)}
    hc = S("hc", fontName="ABNT-B", alignment=TA_CENTER, spaceAfter=12, keepWithNext=1)
    ident = S("ident", fontSize=10, leading=12, alignment=TA_CENTER, spaceBefore=8, spaceAfter=3, keepWithNext=1)
    fonte = S("fonte", fontSize=10, leading=12)
    cel = S("cel", fontSize=9.5, leading=11.5)
    celc = S("celc", fontSize=9.5, leading=11.5, alignment=TA_CENTER)

    class Modelo(BaseDocTemplate):
        def afterFlowable(self, f):
            t = getattr(f, "_toc", None)
            if t:
                # só letras e números: apóstrofo ou vírgula na chave quebra o sumário do ReportLab
                chave = f"{t[0]}-{re.sub(r'[^0-9A-Za-z]+', '_', t[2])[:60]}-{self.page}"
                self.canv.bookmarkPage(chave)
                self.notify(t[0], (t[1], t[2], self.page - 1, chave))  # a capa não conta

    def pagina(c, d):
        c.setFont("ABNT", 10)
        c.drawRightString(A4[0] - 2 * cm, A4[1] - 2 * cm, str(d.page if doc.artigo else d.page - 1))

    quadro = lambda: Frame(3 * cm, 2 * cm, W, A4[1] - 5 * cm, 0, 0, 0, 0)
    b = io.BytesIO()
    d = Modelo(b, pagesize=A4, title=doc.titulo, author=m.get("autor") or "", lang="pt-BR")
    d.addPageTemplates([PageTemplate("pre", [quadro()]), PageTemplate("texto", [quadro()], onPage=pagina)])

    def marca(par, tipo, nivel, texto):
        par._toc = (tipo, nivel, texto)
        return par

    def toc(evento, niveis):
        t = TableOfContents(notifyKind=evento)
        t.levelStyles, t.dotsMinLevel = niveis, 0
        return t

    def imagem(png, w, h, larg):
        k = min(1, larg / w)
        return Image(io.BytesIO(png), w * k, h * k)

    cima = lambda txt: Paragraph(e(txt.upper()), S("cb", fontName="ABNT-B", alignment=TA_CENTER))
    titulo = [Paragraph(e(doc.titulo.upper()), S("tt", fontName="ABNT-B", fontSize=14, leading=21, alignment=TA_CENTER))]
    if doc.subtitulo:
        titulo.append(Paragraph(e(doc.subtitulo), centro))
    pe = lambda: [Paragraph(e(m.get(k) or " "), centro) for k in ("local", "ano")]

    def folha(topo, meio):
        """Capa e folha de rosto: topo, meio e rodapé distribuídos na página."""
        t = Table([[[cima(topo)]], [meio], [pe()]], colWidths=[W], rowHeights=[5 * cm, 16.5 * cm, 2.2 * cm])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (0, 0), "TOP"), ("VALIGN", (0, 1), (0, 1), "MIDDLE"), ("VALIGN", (0, 2), (0, 2), "BOTTOM"),
                               ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        return [t, PageBreak()]

    if doc.artigo:
        est = {"titulo": S("at", fontName="ABNT-B", leading=16, alignment=TA_CENTER, spaceBefore=10, spaceAfter=8), "centro": S("ac", leading=15, alignment=TA_CENTER),
               "secao": S("as", fontName="ABNT-B", alignment=TA_CENTER, spaceBefore=10, keepWithNext=1), "resumo": S("ar", fontSize=11, leading=13.5, alignment=TA_JUSTIFY, spaceAfter=5)}
        h = [Paragraph(_marca(t), est[k]) for k, t in _abertura(doc)]
        d.pageTemplates = [d.pageTemplates[1]]
    else:
        h = folha(m.get("empresa") or m.get("autor") or " ", titulo)
        h += folha(m.get("autor") or " ", titulo + [Spacer(1, 40), Paragraph(e(_rosto(doc)), S("nat", leading=14, leftIndent=8 * cm, alignment=TA_JUSTIFY))])
        if doc.resumo:
            h += [Paragraph("RESUMO", pre), Paragraph(_marca(doc.resumo), S("res", alignment=TA_JUSTIFY)), Spacer(1, 12),
                  Paragraph(f"<b>Palavras-chave</b>: {e('; '.join(doc.palavras))}.", S("pc")), PageBreak()]
        item = [S("item", leading=15, rightIndent=1 * cm, leftIndent=2.1 * cm, firstLineIndent=-2.1 * cm)]
        if figs:
            h += [Paragraph("LISTA DE FIGURAS", pre), toc("Figura", item), PageBreak()]
        if tabs:
            h += [Paragraph("LISTA DE TABELAS", pre), toc("Tabela", item), PageBreak()]
        for nome, itens in (("LISTA DE ABREVIATURAS E SIGLAS", doc.siglas), ("LISTA DE SÍMBOLOS", doc.simbolos)):
            if itens:
                t = Table([[Paragraph(f"<b>{e(a)}</b>", esq), Paragraph(f"{e(x)}: {e(y)}.", S("sg", leading=14, spaceAfter=6))] for a, x, y in itens],
                          colWidths=[3 * cm, 13 * cm])
                t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
                h += [Paragraph(nome, pre), t, PageBreak()]
        niveis = [S(f"n{i}", leading=17, rightIndent=1 * cm, leftIndent=i * .5 * cm, fontName="ABNT-B" if i == 0 else "ABNT") for i in range(3)]
        h += [Paragraph("SUMÁRIO", pre), toc("Secao", niveis), NextPageTemplate("texto"), PageBreak()]

    for x in blocos:
        if x[0] == "h":
            t = f"{x[2]} {x[3].upper() if x[1] == 1 else x[3]}"
            h += [CondPageBreak(4 * cm), marca(Paragraph(e(t), hs[x[1]]), "Secao", x[1] - 1, e(t))]
        elif x[0] in ("ap", "refs"):
            t = "REFERÊNCIAS" if x[0] == "refs" else x[1].upper()
            h += [Spacer(1, 18) if doc.artigo else PageBreak(), marca(Paragraph(e(t), hc), "Secao", 0, e(t))]
            if x[0] == "refs":
                h += [Paragraph(_marca(r), esq) for r in x[1]]
        elif x[0] == "p":
            h.append(Paragraph(_marca(x[1]), corpo))
        elif x[0] == "lista":
            h += [Paragraph(_marca(i), S("li", alignment=TA_JUSTIFY, leftIndent=1.25 * cm, bulletIndent=.7 * cm), bulletText="•") for i in x[1]]
        elif x[0] == "eq":
            t = Table([[imagem(*equacao(x[2]), 14.4 * cm), Paragraph(f"({x[1]})", S("nq", alignment=2))]], colWidths=[14.8 * cm, 1.2 * cm])
            t.setStyle(TableStyle([("ALIGN", (0, 0), (0, 0), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("RIGHTPADDING", (1, 0), (1, 0), 0)]))
            h.append(t)
        elif x[0] == "tab":
            _, n, cab, linhas, tit, nota, fnt, larg = x
            larg = larg or [1] * len(cab)
            esqs = _colunas_de_texto(linhas)
            linha = lambda l, neg=False: [Paragraph(f"<b>{e(c)}</b>" if neg else _marca(c), cel if i in esqs else celc) for i, c in enumerate(l)]
            t = Table([linha(cab, True)] + [linha(l) for l in linhas], colWidths=[W * v / sum(larg) for v in larg], repeatRows=1)
            t.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1, colors.black), ("LINEBELOW", (0, 0), (-1, 0), .6, colors.black),
                                   ("LINEBELOW", (0, "splitlast"), (-1, "splitlast"), 1, colors.black), ("LINEBELOW", (0, -1), (-1, -1), 1, colors.black),
                                   ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                                   ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]))
            leg = f"Tabela {n} – {tit}"
            pecas = [marca(Paragraph(e(leg), ident), "Tabela", 0, e(leg)), t, Paragraph(f"Fonte: {e(fnt)}.", fonte)]
            if nota:
                pecas.append(Paragraph(f"Nota: {_marca(nota)}", fonte))
            h += ([KeepTogether(pecas)] if len(linhas) <= 14 else pecas) + [Spacer(1, 10)]
        elif x[0] == "img":
            from PIL import Image as Pil
            _, n, png, leg, fnt = x
            w, a = Pil.open(io.BytesIO(png)).size
            leg = f"Figura {n} – {leg}"
            h += [KeepTogether([marca(Paragraph(e(leg), ident), "Figura", 0, e(leg)), Image(io.BytesIO(png), W, W * a / w),
                                Paragraph(f"Fonte: {e(fnt)}.", fonte)]), Spacer(1, 10)]
    d.multiBuild(h)
    return b.getvalue()


# ------------------------------------------------------------------ Word
def para_docx(doc: Documento) -> bytes:
    """Word editável. O sumário é um campo: o Word pergunta se pode atualizá-lo ao abrir."""
    from docx import Document as Docx
    from docx.enum.section import WD_SECTION
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
    from docx.enum.text import WD_TAB_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
    blocos, _, figs, tabs = _estrutura(doc)
    m, d, preto = doc.meta, Docx(), RGBColor(0, 0, 0)

    def el(nome, **attrs):
        x = OxmlElement(nome)
        for k, v in attrs.items():
            x.set(qn("w:" + k), v)
        return x

    def folha(sec):
        sec.page_height, sec.page_width = Cm(29.7), Cm(21)
        sec.top_margin, sec.left_margin, sec.bottom_margin, sec.right_margin = Cm(3), Cm(3), Cm(2), Cm(2)
        sec.header_distance = Cm(2)

    def estilo(st, negrito=None, italico=None):
        st.font.name, st.font.size, st.font.color.rgb = "Times New Roman", Pt(12), preto
        rf = st.element.get_or_add_rPr().get_or_add_rFonts()
        for a in list(rf.attrib):
            if "heme" in a:
                del rf.attrib[a]
        for a in ("ascii", "hAnsi", "cs", "eastAsia"):
            rf.set(qn("w:" + a), "Times New Roman")
        if negrito is not None:
            st.font.bold, st.font.italic = negrito, italico

    folha(d.sections[0])
    d.sections[0]._sectPr.append(el("w:pgNumType", start="1" if doc.artigo else "0"))  # a capa não conta
    d.settings.element.append(el("w:updateFields", val="true"))
    d.core_properties.title, d.core_properties.author, d.core_properties.language = doc.titulo, m.get("autor") or "", "pt-BR"
    n = d.styles["Normal"]
    estilo(n)
    n.element.get_or_add_rPr().append(el("w:lang", val="pt-BR"))
    n.paragraph_format.line_spacing, n.paragraph_format.space_after = 1.5, Pt(0)
    estilo(d.styles["List Bullet"])
    for nv in (1, 2, 3):
        s = d.styles[f"Heading {nv}"]
        estilo(s, nv < 3, nv == 3)
        s.paragraph_format.space_before, s.paragraph_format.space_after, s.paragraph_format.keep_with_next = Pt(18), Pt(12), True

    def par(texto="", al=AL.JUSTIFY, tam=None, recuo=False, neg=False, esp=None, onde=None, segue=False, estilo_=None):
        p = (onde or d).add_paragraph(style=estilo_)
        p.alignment = al
        f = p.paragraph_format
        if recuo:
            f.first_line_indent = Cm(1.25)
        if esp:
            f.line_spacing = esp
        f.keep_with_next = segue
        for t, b in _partes(texto):
            r = p.add_run(t)
            r.bold = neg or b or None
            if tam:
                r.font.size = Pt(tam)
        return p

    def campo(p, instr, texto=""):
        for x in (el("w:fldChar", fldCharType="begin"), instr, el("w:fldChar", fldCharType="separate"), texto, el("w:fldChar", fldCharType="end")):
            r = p.add_run()
            if x is instr:
                t = OxmlElement("w:instrText")
                t.set(qn("xml:space"), "preserve")
                t.text = instr
                r._r.append(t)
            elif isinstance(x, str):
                r.text = x
            else:
                r._r.append(x)
        return p

    def prelim(t):
        par(t, AL.CENTER, neg=True).paragraph_format.space_after = Pt(18)

    def celula(c, texto, al, neg=False, tam=9.5):
        p = c.paragraphs[0]
        p.alignment, p.paragraph_format.line_spacing = al, 1.0
        for t, b in _partes(texto):
            r = p.add_run(t)
            r.bold, r.font.size = neg or b, Pt(tam)

    def grade(linhas, prop, cab=None, tam=9.5):
        t = d.add_table(rows=0, cols=len(prop))
        t.alignment, t.autofit = WD_TABLE_ALIGNMENT.CENTER, False
        larg = [Cm(16 * v / sum(prop)) for v in prop]
        esqs = _colunas_de_texto(linhas)
        for k, l in enumerate(([cab] if cab else []) + linhas):
            for i, (c, txt) in enumerate(zip(t.add_row().cells, l)):
                c.width = larg[i]
                celula(c, txt, AL.LEFT if i in esqs or not cab else AL.CENTER, bool(cab) and k == 0, tam)
        for g, v in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), larg):
            g.set(qn("w:w"), str(int(v.twips)))
        if cab:
            bd = el("w:tblBorders")
            for lado in ("top", "bottom"):
                bd.append(el(f"w:{lado}", val="single", sz="8", color="000000"))
            t._tbl.tblPr.append(bd)
            for c in t.rows[0].cells:
                x = el("w:tcBorders")
                x.append(el("w:bottom", val="single", sz="6", color="000000"))
                c._tc.get_or_add_tcPr().append(x)
            t.rows[0]._tr.get_or_add_trPr().append(el("w:tblHeader", val="true"))
            for r in t.rows:
                r._tr.get_or_add_trPr().append(el("w:cantSplit", val="true"))
        return t

    if doc.artigo:
        for k, t in _abertura(doc):
            q = par(t, AL.JUSTIFY if k == "resumo" else AL.CENTER, 11 if k == "resumo" else None, neg=k in ("titulo", "secao"), esp=1.0, segue=k in ("titulo", "secao"))
            q.paragraph_format.space_before, q.paragraph_format.space_after = Pt(10 if k in ("titulo", "secao") else 0), Pt(6)
    else:
        for topo, natureza in ((m.get("empresa") or m.get("autor") or "", None), (m.get("autor") or "", _rosto(doc))):
            par(topo.upper(), AL.CENTER, neg=True).paragraph_format.space_after = Pt(200)
            par(doc.titulo.upper(), AL.CENTER, 14, neg=True)
            fim = par(doc.subtitulo, AL.CENTER)
            if natureza:
                fim.paragraph_format.space_after = Pt(30)
                fim = par(natureza, esp=1.0)
                fim.paragraph_format.left_indent = Cm(8)
            fim.paragraph_format.space_after = Pt(150 if natureza else 220)
            par(m.get("local") or "", AL.CENTER)
            par(m.get("ano") or "", AL.CENTER)
            d.add_page_break()
        if doc.resumo:
            prelim("RESUMO")
            par(doc.resumo).paragraph_format.space_after = Pt(12)
            par(f"**Palavras-chave**: {'; '.join(doc.palavras)}.")
            d.add_page_break()
        for nome, itens, rot in (("LISTA DE FIGURAS", figs, "Figura"), ("LISTA DE TABELAS", tabs, "Tabela")):
            if itens:
                prelim(nome)
                campo(par(al=AL.LEFT), f'TOC \\h \\z \\c "{rot}"', "Clique com o botão direito e escolha Atualizar campo.")
                d.add_page_break()
        for nome, itens in (("LISTA DE ABREVIATURAS E SIGLAS", doc.siglas), ("LISTA DE SÍMBOLOS", doc.simbolos)):
            if itens:
                prelim(nome)
                grade([[f"**{a}**", f"{b}: {c}."] for a, b, c in itens], [3, 13], tam=12)
                d.add_page_break()
        prelim("SUMÁRIO")
        campo(par(al=AL.LEFT), 'TOC \\o "1-3" \\h \\z \\u', "Clique com o botão direito e escolha Atualizar campo.")
    sec = d.sections[0] if doc.artigo else d.add_section(WD_SECTION.NEW_PAGE)
    folha(sec)
    for x in sec._sectPr.findall(qn("w:pgNumType")):
        sec._sectPr.remove(x)
    if not doc.artigo:
        sec.header.is_linked_to_previous = False
    cab = sec.header.paragraphs[0]
    cab.alignment = AL.RIGHT
    campo(cab, "PAGE", "1")
    for r in cab.runs:
        r.font.size = Pt(10)

    def identificacao(rot, n_, texto):
        p = par(f"{rot} ", AL.CENTER, 10, esp=1.0, segue=True)
        p.paragraph_format.space_before = Pt(8)
        campo(p, f"SEQ {rot} \\* ARABIC", str(n_))
        p.add_run(f" – {texto}")
        for r in p.runs:
            r.font.size = Pt(10)

    for x in blocos:
        if x[0] == "h":
            d.add_heading(f"{x[2]} {x[3].upper() if x[1] == 1 else x[3]}", x[1])
        elif x[0] in ("ap", "refs"):
            p = d.add_heading("REFERÊNCIAS" if x[0] == "refs" else x[1].upper(), 1)
            p.alignment, p.paragraph_format.page_break_before = AL.CENTER, not doc.artigo
            for r in x[1] if x[0] == "refs" else ():
                par(r, AL.LEFT, esp=1.0).paragraph_format.space_after = Pt(12)
        elif x[0] == "p":
            par(x[1], recuo=True)
        elif x[0] == "lista":
            for i in x[1]:
                par(i, estilo_="List Bullet")
        elif x[0] == "eq":
            png, w, _a = equacao(x[2])
            p = par("\t", AL.LEFT, esp=1.0)
            p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(7.6), WD_TAB_ALIGNMENT.CENTER)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(16), WD_TAB_ALIGNMENT.RIGHT)
            fig = p.add_run().add_picture(io.BytesIO(png), width=Pt(min(w, Cm(14.2).pt)))
            fig._inline.docPr.set("descr", x[2])
            p.add_run(f"\t({x[1]})")
        elif x[0] == "tab":
            _, n_, cabt, linhas, tit, nota, fnt, larg = x
            identificacao("Tabela", n_, tit)
            grade(linhas, larg or [1] * len(cabt), cabt)
            p = par(f"Fonte: {fnt}.", AL.LEFT, 10, esp=1.0)
            if nota:
                p = par(f"Nota: {nota}", AL.LEFT, 10, esp=1.0)
            p.paragraph_format.space_after = Pt(12)
        elif x[0] == "img":
            _, n_, png, leg, fnt = x
            identificacao("Figura", n_, leg)
            fig = par(al=AL.CENTER, esp=1.0, segue=True).add_run().add_picture(io.BytesIO(png), width=Cm(15.5))
            fig._inline.docPr.set("descr", leg)
            par(f"Fonte: {fnt}.", AL.LEFT, 10, esp=1.0).paragraph_format.space_after = Pt(12)
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def gerar(doc: Documento, pasta, nome: str = "memoria_de_calculo") -> dict:
    """Grava HTML, PDF e Word em ``pasta`` e devolve {formato: caminho}."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    saida = {}
    for ext, conteudo in (("html", para_html(doc).encode("utf-8")), ("pdf", para_pdf(doc)), ("docx", para_docx(doc))):
        saida[ext] = pasta / f"{nome}.{ext}"
        saida[ext].write_bytes(conteudo)
    return saida
