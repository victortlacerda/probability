"""Relatório em PDF do app de Aoki."""
from __future__ import annotations

import io
from datetime import date

from graficos_aoki import figuras_pdf, fpf, num
from matplotlib import font_manager
from matplotlib.figure import Figure
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

AZUL = colors.Color(21 / 255, 102 / 255, 209 / 255)
EQUACOES = [
    r"$R = M \cdot R_{previsto} \qquad v_R=\sqrt{(1+v_{solo}^2)(1+v_M^2)-1} \qquad FS=\mu_R/\mu_S$",
    r"$\beta_{lognormal}=\frac{\ln\left(FS\,\sqrt{(1+v_S^2)/(1+v_R^2)}\right)}{\sqrt{\ln[(1+v_R^2)(1+v_S^2)]}}"
    r"\qquad \beta_{normal}=\frac{1-1/FS}{\sqrt{v_R^2+(v_S/FS)^2}} \qquad p_f=\Phi(-\beta)$",
    r"$FS=(\gamma_S\,\gamma_R)(\gamma_f\,\gamma_m) \qquad S_k=S_m+1{,}645\,\sigma_S \qquad R_k=R_m-1{,}645\,\sigma_R$",
]
REFERENCIAS = [
    "ABNT. NBR 6122:2022. Projeto e execução de fundações.",
    "Aoki, N.; Velloso, D. A. (1975). An approximate method to estimate the bearing capacity of piles. V Congresso Panamericano de Mecânica dos Solos.",
    "Décourt, L.; Quaresma, A. R. (1978). Capacidade de carga de estacas a partir de valores de SPT. VI COBRAMSEG.",
    "Teixeira, A. H. (1996). Projeto e execução de fundações. 3º SEFE.",
    "Barros, R. et al. (2010). Determinação do índice de confiabilidade e da probabilidade de ruína de fundações em estacas: estudo de caso. XXXIV Jornadas Sul-Americanas de Engenharia Estrutural.",
    "Batista, S. H.; Rubatino, F. S.; Duarte, L. N. (2022). Probabilidade de ruína: aplicação dos métodos de Aoki e Monte Carlo. XX COBRAMSEG.",
    "Whitman, R. V. (1984). Evaluating calculated risk in geotechnical engineering. Journal of Geotechnical Engineering, 110(2).",
    "EN 1990:2002. Eurocode: Basis of structural design.",
    "Zhang, J. Probability Analysis in Civil Engineering, capítulo 8. Universidade de Tongji.",
]


def _fontes():
    if "DV" not in pdfmetrics.getRegisteredFontNames():
        for nome, peso in (("DV", "normal"), ("DVB", "bold")):
            pdfmetrics.registerFont(TTFont(nome, font_manager.findfont(
                font_manager.FontProperties(family="DejaVu Sans", weight=peso))))
        pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")


def _imagem(fig, largura=16.5 * cm, **kw):
    b = io.BytesIO()
    fig.savefig(b, format="png", **kw)
    b.seek(0)
    im = Image(b)
    k = largura / im.imageWidth
    im.drawWidth, im.drawHeight = largura, im.imageHeight * k
    return im


def _equacao(tex):
    f = Figure(figsize=(7.2, .62), dpi=220)
    f.text(.5, .5, tex, ha="center", va="center", fontsize=11)
    return _imagem(f)


def gerar_pdf(titulo, responsavel, entradas, res, furos, varredura, nbr, mc, alvo, dist, conclusao,
              avisos, ficticio=False) -> bytes:
    """Monta o PDF. ``entradas`` é uma lista de (nome, valor); ``alvo`` é (nome, β, período)."""
    _fontes()
    P = ParagraphStyle("p", fontName="DV", fontSize=9, leading=13, spaceAfter=5)
    H = ParagraphStyle("h", parent=P, fontName="DVB", fontSize=12, leading=16, textColor=AZUL, spaceBefore=10, keepWithNext=1)
    T = ParagraphStyle("t", parent=H, fontSize=16, leading=21)
    C = ParagraphStyle("c", parent=P, fontSize=7.5, leading=10, spaceAfter=0)
    CB = ParagraphStyle("cb", parent=C, fontName="DVB", textColor=colors.white)
    esc = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def tabela(cab, linhas, larg):
        t = Table([[Paragraph(esc(c), CB) for c in cab]] + [[Paragraph(esc(c), C) for c in l] for l in linhas],
                  colWidths=[w * cm for w in larg], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), AZUL), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("LINEBELOW", (0, 1), (-1, -1), .4, colors.HexColor("#D1D5DB")),
                               ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        return t

    h = [Paragraph(esc(titulo), T),
         Paragraph("Fator de segurança probabilístico de Aoki em fundação por estacas", P),
         Paragraph(f"Responsável: {esc(responsavel or 'não informado')}. Data: {date.today():%d/%m/%Y}.", P)]
    if ficticio:
        h.append(Paragraph("<b>Dados fictícios de demonstração. Não usar em projeto.</b>", P))
    h += [Paragraph("Conclusão", H)] + [Paragraph(esc(c), P) for c in conclusao]
    h += [Paragraph("Dados de entrada", H), tabela(["Item", "Valor"], entradas, [7.5, 9])]
    h += [Paragraph("Método", H), Paragraph(
        "A resistência (R) e a solicitação (S) das estacas são duas populações estatísticas. M é o viés do método, "
        "razão entre a resistência medida e a prevista; v é o coeficiente de variação (CV); FS é o fator de "
        "segurança; β é o índice de confiabilidade; pf é a probabilidade de falha.", P)]
    h += [_equacao(e) for e in EQUACOES]
    h += [Paragraph("Resultados globais", H), tabela(
        ["Indicador", "Lognormal", "Normal"],
        [["Índice de confiabilidade (β)", num(res.beta("lognormal")), num(res.beta("normal"))],
         ["Probabilidade de falha (pf)", fpf(res.pf("lognormal")), fpf(res.pf("normal"))],
         ["Média da pf das estacas", fpf(res.estacas.pf_lognormal.mean()), fpf(res.estacas.pf_normal.mean())]], [6.5, 5, 5]),
        Spacer(1, 6), tabela(["Grandeza", "Valor"], [
            ["Fator de segurança (FS) médio, com o viés do método", num(res.fs)],
            ["Fator de segurança (FS) médio previsto, sem o viés", num(res.fs_previsto)],
            ["Resistência média (kN)", num(res.mu_R, 0)], ["Solicitação média (kN)", num(res.mu_S, 0)],
            ["Coeficiente de variação (CV) da resistência: solo / com o método", f"{num(res.v_solo, 3)} / {num(res.v_R, 3)}"],
            ["Coeficiente de variação (CV) da solicitação: entre estacas / total", f"{num(res.v_pop, 3)} / {num(res.v_S, 3)}"],
            [f"Monte Carlo do estaqueamento ({num(mc['n'], 0)} simulações)",
             (f"{fpf(mc['pf'])}; " if mc["falhas"] else "nenhuma falha; ")
             + f"intervalo de 95%: {100 * mc['ic'][0]:.3g}% a {100 * mc['ic'][1]:.3g}%".replace(".", ",")]], [10, 6.5])]

    linhas = [[f"Fator de segurança (FS) global, {txt}", num(nbr[k]["exigido"], 1),
               f"{num(nbr['fs_min'])} (estaca {nbr['estaca_critica']})",
               "Atende" if nbr[k]["atende"] else f"Não atende: {nbr[k]['nao_atendem']} estaca(s)"]
              for k, txt in (("sem_prova", "sem prova de carga"), ("com_prova", "com provas de carga na fase de projeto"))]
    if "caracteristica" in nbr:
        c = nbr["caracteristica"]
        linhas.append([f"Resistência característica, ξ1 = {num(c['xi1'])} e ξ2 = {num(c['xi2'])} ({c['n']} furos)",
                       f"S ≤ {num(c['Padm'], 0)} kN", f"S máxima = {num(c['S_max'], 0)} kN",
                       "Atende" if c["atende"] else f"Não atende: {c['nao_atendem']} estaca(s)"])
    linhas.append([f"Confiabilidade: {alvo[0]} (referência: {alvo[2]})", f"β ≥ {num(alvo[1])}",
                   f"β = {num(res.beta(dist))} ({dist})", "Atende" if res.beta(dist) >= alvo[1] else "Não atende"])
    h += [Paragraph("Verificação normativa e probabilística", H),
          tabela(["Critério", "Exigido", "Obtido", "Situação"], linhas, [6.5, 2.8, 3.9, 3.3]),
          Paragraph("Os critérios da NBR 6122 usam a resistência prevista sem o viés do método.", P)]
    h.append(Paragraph("Gráficos", H))
    for i, (nome, fig) in enumerate(figuras_pdf(res, furos, varredura, dist, 10 ** alvo[3]), 1):
        h.append(KeepTogether([_imagem(fig), Paragraph(f"Figura {i}. {esc(nome)}.", P), Spacer(1, 6)]))
    d = res.estacas.sort_values(f"pf_{dist}", ascending=False)
    tem = "furo" in d
    h += [Paragraph("Resultados por estaca", H), Paragraph(f"Da maior para a menor probabilidade de falha (pf), distribuição {dist}.", P),
          tabela(["Estaca", "Pilar"] + (["Furo", "Compr. (m)"] if tem else []) + ["S (kN)", "R prevista (kN)", "FS previsto", "β", "pf"],
                 [[r.estaca, r.pilar] + ([r.furo, num(r.comprimento, 1)] if tem else [])
                  + [num(r.S, 0), num(r.R_previsto, 0), num(r.FS_previsto), num(getattr(r, f"beta_{dist}")), fpf(getattr(r, f"pf_{dist}"))]
                  for r in d.itertuples()],
                 [1.5, 1.4, 1.6, 1.6, 1.6, 2.1, 1.7, 1.2, 3.8] if tem else [2, 2, 2, 2.5, 2, 1.5, 4.5])]
    h.append(Paragraph("Limitações", H))
    h += [Paragraph("• " + esc(a), P) for a in avisos]
    h += [Paragraph("Referências", H)] + [Paragraph(esc(r), C) for r in REFERENCIAS]

    def rodape(c, doc):
        c.saveState()
        c.setFont("DV", 7.5)
        c.setFillColor(colors.HexColor("#6B7280"))
        c.drawString(2.2 * cm, 1.1 * cm, titulo[:80])
        c.drawRightString(A4[0] - 2.2 * cm, 1.1 * cm, f"Página {doc.page}")
        c.restoreState()

    b = io.BytesIO()
    SimpleDocTemplate(b, pagesize=A4, leftMargin=2.2 * cm, rightMargin=2.2 * cm, topMargin=1.8 * cm,
                      bottomMargin=1.9 * cm, title=titulo, author=responsavel or "").build(h, onFirstPage=rodape, onLaterPages=rodape)
    return b.getvalue()
