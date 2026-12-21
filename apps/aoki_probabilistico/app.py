"""App da Fase 3: fator de segurança probabilístico de Aoki.

Rode na raiz do repositório:  streamlit run apps/aoki_probabilistico/app.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from scipy import stats

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
for p in (str(AQUI), str(RAIZ)):
    if p not in sys.path:
        sys.path.insert(0, p)

import graficos_aoki as gr  # noqa: E402
from relatorio_aoki import gerar_pdf  # noqa: E402

from geotecnia import estaqueamento as eq  # noqa: E402
from geotecnia.capacidade_estacas import METODOS, SOLOS, TIPOS_ESTACA, Estaca, SondagemCurta  # noqa: E402
from nucleo import Variavel, analisar, beta_fs, decompor_fs, fs_para_beta, pf_fs  # noqa: E402

num, fpf = gr.num, gr.fpf
EXEMPLO = RAIZ / "dados" / "exemplo_aoki"
DISTS = ("lognormal", "normal")
PUBLICADOS = [("Barros et al. (2010), solução 1", 2.08, .117, .081),
              ("Barros et al. (2010), solução 2", 2.00, .197, .081),
              ("Batista, Rubatino e Duarte (2022)", 3.37, .215, .117)]

st.set_page_config("Fator de segurança probabilístico de Aoki", layout="wide")
st.title("Fator de segurança probabilístico de Aoki")
st.caption("Índice de confiabilidade (β) e probabilidade de falha (pf) de um estaqueamento.")


@st.cache_data(show_spinner=False)
def exemplo(nome):
    return (EXEMPLO / f"{nome}.csv").read_bytes()


@st.cache_data(show_spinner="Simulando...")
def simular(_res, chave):
    r = eq.monte_carlo_estaqueamento(_res)
    r["fs"] = r["fs"][:0]
    return r


@st.cache_data(show_spinner="Testando a aderência...")
def aderencia(_res, chave):
    return eq.ajuste_resistencia(_res)


@st.cache_data(show_spinner="Variando o comprimento...")
def varrer(_furos, _est, _car, _op, chave):
    fim = max(f.prof[-1] for f in _furos)
    return eq.varrer_comprimentos(_furos, _est, _car, _op, np.arange(3, fim + 5, 1.0))


# ------------------------------------------------------------------ entrada
with st.sidebar:
    st.header("Dados")
    fonte = st.radio("Origem dos dados", ["Exemplo fictício", "Meus arquivos"])
    modo = st.radio("Fonte da resistência", ["Sondagens (projeto)", "Diário de cravação (obra executada)"])
    cravacao = modo.startswith("Diário")
    nomes = ["estacas", "cargas", "cravacao"] if cravacao else ["sondagens", "estacas", "cargas"]
    rotulo = {"sondagens": "Sondagens", "estacas": "Estacas", "cargas": "Cargas por pilar", "cravacao": "Diário de cravação"}
    brutos = {}
    if fonte == "Exemplo fictício":
        brutos = {n: exemplo(n) for n in nomes}
    else:
        with st.expander("Modelos de arquivo"):
            st.caption("Coordenadas, cotas e comprimentos em m; cargas e pesos em kN; nega em mm para 10 golpes.")
            for n in nomes:
                st.download_button(f"{rotulo[n]} (CSV)", exemplo(n), f"modelo_{n}.csv", key=f"m_{n}")
        for n in nomes:
            a = st.file_uploader(f"{rotulo[n]} (CSV)", type=["csv", "txt"], key=f"u_{n}")
            if a:
                brutos[n] = a.getvalue()

    st.header("Estaca")
    tipos = [t for t in TIPOS_ESTACA if t in ("pré-moldada", "metálica", "franki")] if cravacao else list(TIPOS_ESTACA)
    tipo = st.selectbox("Tipo", tipos, index=0 if cravacao else tipos.index("hélice contínua"))
    if cravacao:
        formula = st.selectbox("Fórmula dinâmica", ["Brix", "Holandeses"])
        equiv = st.checkbox("Converter para resistência estática equivalente", True,
                            help="Multiplica a carga dinâmica por 2,0 e divide pelo fator de segurança (FS) recomendado: "
                                 "5 para Brix e 10 para Holandeses. Sem a conversão, a fórmula superestima a resistência.")
        estaca, metodo, L, cota, limitar, tres = Estaca(tipo, .3), formula, 12.0, 0.0, None, False
    else:
        secao = st.selectbox("Seção", ["circular", "quadrada"]) if tipo == "pré-moldada" else "circular"
        dim = st.number_input("Diâmetro ou lado (m)", .10, 3.0, .40, .05)
        area = per = None
        if tipo in ("metálica", "franki"):
            st.caption("Informe a área real da ponta (e o perímetro do perfil metálico). Zero usa o círculo.")
            area = st.number_input("Área da ponta (m²)", 0.0, 10.0, 0.0, .01, format="%.4f") or None
            per = st.number_input("Perímetro do fuste (m)", 0.0, 15.0, 0.0, .1) or None
        estaca = Estaca(tipo, dim, secao, area, per)
        metodo = st.selectbox("Método semiempírico", METODOS)
        L = st.number_input("Comprimento (m)", 2.0, 80.0, 16.0, .5,
                            help="A coluna opcional 'comprimento' da tabela de estacas tem prioridade.")
        cota = st.number_input("Cota de arrasamento (m)", value=99.0 if fonte == "Exemplo fictício" else 0.0, step=.5)
        tres = st.checkbox("Três valores por estaca", True,
                           help="N_SPT da cota de apoio, de 1 m acima e de 1 m abaixo (Barros et al., 2010).")
        limitar = st.checkbox("Limitar a resistência de ponta à lateral", tipo not in ("pré-moldada", "metálica", "franki"),
                              key=f"lim_{tipo}", help="Critério do item 8.2.1.2 da NBR 6122 para métodos semiempíricos.")

    st.header("Incertezas")
    creditar = False if cravacao else st.checkbox("Aceitar viés médio maior que 1", False,
                                                  help="Os bancos de dados disponíveis são regionais. Marque só se o terreno for parecido.")
    vm, vc, vfonte = (1.0, .30, "Valor de partida sem calibração, a substituir na Fase 8") if cravacao \
        else eq.vies_sugerido(tipo, metodo, creditar)
    k = f"{tipo}{metodo}{creditar}"
    vies_m = st.number_input("Viés do método: média", .2, 3.0, float(vm), .05, key="vm" + k,
                             help="Razão entre a resistência medida e a prevista.")
    vies_v = st.number_input("Viés do método: coeficiente de variação (CV)", 0.0, 1.0, float(vc), .01, key="vc" + k)
    st.caption(f"Fonte: {vfonte}.")
    cvd = st.number_input("Coeficiente de variação (CV) da carga permanente", 0.0, 1.0, .07, .01)
    cvl = st.number_input("Coeficiente de variação (CV) da carga variável", 0.0, 1.0, .29, .01)

    st.header("Critério de aceitação")
    alvo_nome = st.selectbox("Índice de confiabilidade (β) alvo", list(eq.BETA_ALVO) + ["Probabilidade de falha (pf) própria"], index=1)
    if alvo_nome in eq.BETA_ALVO:
        beta_alvo, periodo = eq.BETA_ALVO[alvo_nome]
    else:
        inv = st.number_input("Uma falha a cada quantas estacas", 10, 100_000_000, 1000)
        beta_alvo, periodo = float(-stats.norm.ppf(1 / inv)), st.text_input("Período de referência", "vida útil")
    pf_alvo = float(stats.norm.sf(beta_alvo))
    st.caption(f"β alvo {num(beta_alvo)}, pf {fpf(pf_alvo)}. Período de referência: {periodo}.")

faltam = [rotulo[n] for n in nomes if n not in brutos]
if faltam:
    st.info(f"Envie na barra lateral: {', '.join(faltam)}. Os modelos de arquivo estão no mesmo lugar.")
    st.stop()

try:
    T = {n: eq.validar(eq.ler_csv(b), n) for n, b in brutos.items()}
    op = eq.Opcoes(estaca, metodo if not cravacao else "Aoki-Velloso", L, cota, tres, vies_m, vies_v, cvd, cvl, limitar)
    if cravacao:
        furos = []
        res = eq.analisar_cravacao(T["estacas"], T["cargas"], T["cravacao"], op, formula, equiv)
    else:
        furos = eq.montar_sondagens(T["sondagens"])
        res = eq.analisar_projeto(furos, T["estacas"], T["cargas"], op)
except SondagemCurta as e:
    st.error(f"{e} Reduza o comprimento ou use uma sondagem mais profunda.")
    st.stop()
except (ValueError, pd.errors.ParserError) as e:
    st.error(str(e))
    st.stop()

chave = repr((op, modo, metodo, cravacao and equiv, [hash(b) for b in brutos.values()]))
ajuste = aderencia(res, chave)
nbr = eq.verificar_nbr6122(res)
mc = simular(res, chave)
varredura = None if cravacao else varrer(furos, T["estacas"], T["cargas"], op, chave)
d = res.estacas
contradiz = bool(ajuste and ajuste["lognormal"].ad_p is not None and ajuste["lognormal"].ad_p < .05
                 and ajuste["normal"].ad_p >= .05)

if fonte == "Exemplo fictício":
    st.info("Terreno, cargas e diário de cravação fictícios, só para demonstração.")
dist = st.segmented_control("Distribuição de referência", DISTS, default="normal" if contradiz else "lognormal",
                            format_func=str.capitalize,
                            help="As duas aparecem sempre nos resultados. Esta escolha define os mapas, os gráficos e a conclusão.") or "lognormal"

# ------------------------------------------------------------------ alertas e conclusão
avisos = list(res.avisos)
if res.v_solo < .15 and not cravacao:
    avisos.append(f"O coeficiente de variação (CV) da resistência vindo do solo é {num(res.v_solo, 3)}, baixo. Confira se as "
                  f"sondagens ({len(furos)}) representam o terreno todo, porque a pf pode estar otimista.")
if vies_v == 0:
    avisos.append("Sem a incerteza do método, a previsão semiempírica é tratada como verdadeira e a pf fica otimista.")
if cravacao and not equiv:
    avisos.append("A carga dinâmica de ruptura foi usada sem conversão. O fator de segurança (FS) não é comparável com 2,0.")
if contradiz:
    avisos.append("Os dados contradizem a lognormal (Anderson-Darling, 5%). A referência inicial passou a ser a normal.")

n_ruim = int((d[f"pf_{dist}"] > pf_alvo).sum())
ok = res.beta(dist) >= beta_alvo
conclusao = [
    f"O fator de segurança (FS) médio previsto é {num(res.fs_previsto)}. Com a distribuição {dist}, o índice de confiabilidade (β) "
    f"é {num(res.beta(dist))} e a probabilidade de falha (pf) é {fpf(res.pf(dist))}. "
    f"O projeto {'atende' if ok else 'não atende'} ao β alvo de {num(beta_alvo)}.",
    f"{n_ruim} de {len(d)} estacas ficam acima da pf alvo. A estaca com maior pf é a {d.estaca[d[f'pf_{dist}'].idxmax()]}.",
    f"Pela NBR 6122, sem prova de carga, {'todas as estacas atendem' if nbr['sem_prova']['atende'] else str(nbr['sem_prova']['nao_atendem']) + ' estaca(s) não atendem'} "
    "ao fator de segurança (FS) global de 2,0."]
necess = fs_para_beta(beta_alvo, res.v_R, res.v_S, dist)
conclusao.append(f"Com estes coeficientes de variação, o β alvo pede FS médio, com o viés do método, de {num(necess)}." if np.isfinite(necess)
                 else "Com estes coeficientes de variação e a distribuição normal, nenhum FS atinge o β alvo.")

abas = st.tabs(["Resultado", "Planta", "Curvas", "Norma", "Distribuição", "Comparar soluções", "Calculadora", "Dados", "Relatório", "Método"])

with abas[0]:
    c = st.columns(4)
    c[0].metric("Fator de segurança (FS)", num(res.fs_previsto), help="Média da resistência prevista dividida pela média da solicitação.")
    c[1].metric("FS com o viés do método", num(res.fs))
    c[2].metric("β com lognormal", num(res.beta("lognormal")))
    c[3].metric("β com normal", num(res.beta("normal")))
    (st.success if ok else st.warning)(conclusao[0])
    for t in conclusao[1:]:
        st.write(t)
    st.dataframe(pd.DataFrame({
        "Indicador": ["Índice de confiabilidade (β)", "Probabilidade de falha (pf) global", "Média da pf das estacas"],
        **{n.capitalize(): [num(res.beta(n)), fpf(res.pf(n)), fpf(d[f"pf_{n}"].mean())] for n in DISTS}}), hide_index=True)
    ic = " a ".join(f"{100 * v:.3g}%".replace(".", ",") for v in mc["ic"])
    st.write("Monte Carlo do estaqueamento, com um milhão de simulações: "
             f"{fpf(mc['pf']) if mc['falhas'] else 'nenhuma falha'}. Intervalo de 95%: {ic}.")
    st.caption("A simulação sorteia a estaca, a resistência do furo dela, o viés e as cargas, sem usar a curva global ajustada.")
    st.plotly_chart(gr.densidades(res, dist), key="dens")
    for a in avisos:
        st.warning(a)
    st.dataframe(pd.DataFrame([
        ("Resistência média, com o viés (kN)", num(res.mu_R, 0)), ("Solicitação média (kN)", num(res.mu_S, 0)),
        ("Coeficiente de variação (CV) da resistência, só solo", num(res.v_solo, 3)),
        ("Coeficiente de variação (CV) da resistência, com o método", num(res.v_R, 3)),
        ("Coeficiente de variação (CV) da carga entre estacas", num(res.v_pop, 3)),
        ("Coeficiente de variação (CV) da solicitação, total", num(res.v_S, 3))], columns=["Grandeza", "Valor"]), hide_index=True)

with abas[1]:
    st.plotly_chart(gr.mapa(d, furos, dist, pf_alvo), key="mapa")
    st.caption("Cada estaca usa o furo mais próximo; as linhas são os polígonos de Voronoi. A pf por estaca não inclui a incerteza da distância até o furo."
               if furos else "Resistência de cada estaca pela nega.")
    cols = {"estaca": "Estaca", "pilar": "Pilar", "furo": "Furo", "distancia": "Distância ao furo (m)", "comprimento": "Comprimento (m)",
            "S": "Solicitação (kN)", "R_previsto": "Resistência prevista (kN)", "FS_previsto": "FS previsto", "FS": "FS com viés",
            "beta_lognormal": "β lognormal", "beta_normal": "β normal", "pf_lognormal": "pf lognormal", "pf_normal": "pf normal"}
    t = d[[c for c in cols if c in d]].sort_values(f"pf_{dist}", ascending=False).rename(columns=cols)
    st.dataframe(t, hide_index=True, column_config={
        **{c: st.column_config.NumberColumn(format="%.2e") for c in t if c.startswith("pf")},
        **{c: st.column_config.NumberColumn(format="%.2f") for c in t if c.startswith(("β", "FS"))},
        **{c: st.column_config.NumberColumn(format="%.0f") for c in t if c.endswith("(kN)")},
        **{c: st.column_config.NumberColumn(format="%.1f") for c in t if c.endswith("(m)")}})
    st.download_button("Baixar tabela (CSV)", t.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"), "estacas_resultado.csv")

with abas[2]:
    st.subheader("Probabilidade de falha (pf) em função do fator de segurança (FS)")
    st.plotly_chart(gr.curvas_pf(res.fs, res.v_R, res.v_S, dist, pf_alvo), key="curvas")
    st.caption(f"Curvas para o coeficiente de variação (CV) da solicitação do projeto, {num(res.v_S, 3)}. "
               f"O da resistência do projeto é {num(res.v_R, 3)}.")
    if varredura is not None:
        st.subheader("Probabilidade de falha (pf) em função do comprimento")
        if len(varredura):
            st.plotly_chart(gr.pf_comprimento(varredura, pf_alvo, float(d.comprimento.median())), key="compr")
            bons = varredura[varredura[f"beta_{dist}"] >= beta_alvo]
            st.write(f"Menor comprimento que atinge o β alvo: {num(bons.comprimento.iloc[0], 1)} m." if len(bons) else
                     f"Nenhum comprimento até {num(varredura.comprimento.max(), 1)} m, limite das sondagens, atinge o β alvo.")
            with st.expander("Tabela"):
                st.dataframe(varredura, hide_index=True)
        else:
            st.write("As sondagens não permitem variar o comprimento.")

with abas[3]:
    linhas = [("FS global, sem prova de carga", "FS ≥ 2,0 em cada estaca", f"FS mínimo {num(nbr['fs_min'])} ({nbr['estaca_critica']})", nbr["sem_prova"]),
              ("FS global, com provas de carga na fase de projeto", "FS ≥ 1,6 em cada estaca", f"FS mínimo {num(nbr['fs_min'])} ({nbr['estaca_critica']})", nbr["com_prova"])]
    if "caracteristica" in nbr:
        q = nbr["caracteristica"]
        linhas.append((f"Resistência característica, {q['n']} furos (ξ1 = {num(q['xi1'])}; ξ2 = {num(q['xi2'])})",
                       f"S ≤ Rk/1,4 = {num(q['Padm'], 0)} kN", f"S máxima {num(q['S_max'], 0)} kN", q))
    tab = [(a, b, c, "Atende" if s["atende"] else f"Não atende: {s['nao_atendem']} estaca(s)") for a, b, c, s in linhas]
    tab += [(f"Confiabilidade, {n}", f"pf ≤ {fpf(pf_alvo)}", f"pf {fpf(res.pf(n))}", "Atende" if res.pf(n) <= pf_alvo else "Não atende") for n in DISTS]
    st.subheader("NBR 6122 e probabilidade de falha (pf) lado a lado")
    st.dataframe(pd.DataFrame(tab, columns=["Critério", "Exigido", "Obtido", "Situação"]), hide_index=True)
    st.caption("A norma é verificada com a resistência prevista, sem o viés do método. Confira os fatores na edição vigente antes de assinar.")
    st.subheader("Decomposição do fator de segurança (FS)")
    dc = decompor_fs(res.fs_previsto, res.v_solo, res.v_S)
    st.latex(r"FS = (\gamma_S\,\gamma_R)(\gamma_f\,\gamma_m) = " + f"({num(dc.gama_S)} \\times {num(dc.gama_R)})({num(dc.gama_f_gama_m)}) = {num(dc.fs)}".replace(",", "{,}"))
    st.write(f"O produto γf·γm, {num(dc.gama_f_gama_m)}, é também o fator de segurança característico (Rk/Sk). "
             "É o que sobra do FS depois de coberta a dispersão dos dados, com quantis de 5%.")
    st.caption("Como em Barros et al. (2010), usa só a variação do solo, com distribuição normal. Este Rk é um quantil e difere do Rk da norma, que vem de ξ1 e ξ2.")

with abas[4]:
    if ajuste:
        st.dataframe(pd.DataFrame([{"Distribuição": n.capitalize(), "Kolmogorov-Smirnov (KS)": num(a.ks, 3), "valor-p (KS)": num(a.ks_p, 3),
                                    "Anderson-Darling (AD)": num(a.ad, 3), "valor-p (AD)": num(a.ad_p, 3),
                                    "Critério de Akaike (AIC)": num(a.aic, 1)} for n, a in ajuste.items()]), hide_index=True)
        ps = {n: a.ad_p >= .05 for n, a in ajuste.items()}
        st.write("Os dados não rejeitam nenhuma das duas distribuições a 5%. A escolha é uma decisão de modelagem." if all(ps.values()) else
                 "Os dados rejeitam as duas distribuições a 5%. Pode haver mais de uma população no terreno." if not any(ps.values()) else
                 f"A 5%, os dados rejeitam só a {'normal' if ps['lognormal'] else 'lognormal'}.")
        st.plotly_chart(gr.grafico_probabilidade(ajuste, res.amostra_unica), key="qq")
        st.caption(f"{len(res.amostra_unica)} valores, sem repetir estacas que usam o mesmo furo. Valores-p por bootstrap. "
                   "Os três valores de um mesmo furo são correlacionados, o que deixa os testes aproximados.")
    else:
        st.write("São necessários pelo menos cinco valores distintos de resistência para testar a aderência.")

with abas[5]:
    st.write("Soluções com o mesmo fator de segurança (FS) podem ter probabilidades de falha (pf) muito diferentes.")
    st.session_state.setdefault("solucoes", [])
    c = st.columns([3, 1, 1, 1], vertical_alignment="bottom")
    nome = c[0].text_input("Nome da solução atual", f"{metodo}, {tipo}" + ("" if cravacao else f" {num(estaca.dimensao)} m, {num(L, 1)} m"))
    if c[1].button("Guardar"):
        st.session_state.solucoes.append((nome, res.fs, res.v_R, res.v_S))
    if c[2].button("Casos publicados"):
        st.session_state.solucoes += [p for p in PUBLICADOS if p not in st.session_state.solucoes]
    if c[3].button("Limpar"):
        st.session_state.solucoes = []
    if st.session_state.solucoes:
        st.dataframe(pd.DataFrame([{"Solução": n, "FS médio": num(f), "CV da resistência": num(r, 3), "CV da solicitação": num(s, 3),
                                    "β normal": num(float(beta_fs(f, r, s, "normal"))), "pf normal": fpf(float(pf_fs(f, r, s, "normal"))),
                                    "β lognormal": num(float(beta_fs(f, r, s))), "pf lognormal": fpf(float(pf_fs(f, r, s)))}
                                   for n, f, r, s in st.session_state.solucoes]), hide_index=True)
        st.caption("Os casos publicados não incluem o viés do método. Para comparar em pé de igualdade, use viés com média 1 e CV zero.")

with abas[6]:
    st.write("Cálculo direto a partir do fator de segurança (FS) e dos coeficientes de variação (CV), como nos artigos.")
    c = st.columns(4)
    f0 = c[0].number_input("Fator de segurança (FS) médio", 1.0, 20.0, 2.08, .01)
    r0 = c[1].number_input("CV da resistência", .01, 1.0, .117, .001, format="%.3f")
    s0 = c[2].number_input("CV da solicitação", 0.0, 1.0, .081, .001, format="%.3f")
    b0 = c[3].number_input("β desejado", 0.0, 8.0, 3.0, .1)
    cols = st.columns(2)
    for col, n in zip(cols, DISTS):
        col.metric(f"β com {n}", num(float(beta_fs(f0, r0, s0, n))))
        col.write(f"pf: {fpf(float(pf_fs(f0, r0, s0, n)))}")
        fn = fs_para_beta(b0, r0, s0, n)
        col.write(f"FS para β = {num(b0)}: {num(fn) if np.isfinite(fn) else 'nenhum FS atinge'}")
    if st.button("Conferir com a biblioteca da Fase 1") and s0 > 0:
        for n in DISTS:
            r = analisar(lambda R, S: R - S, {"R": Variavel(n, f0, r0), "S": Variavel(n, 1.0, s0)},
                         metodos=["form", "importancia"], semente=1, opcoes={"importancia": {"n": 100_000}})
            st.write(f"{n.capitalize()}: método de primeira ordem (FORM) β = {num(r['form'].beta)}; amostragem por importância β = {num(r['importancia'].beta)}.")

with abas[7]:
    for n in nomes:
        st.subheader(rotulo[n])
        st.dataframe(T[n], hide_index=True)
    if furos:
        st.subheader("N_SPT por solo")
        g = T["sondagens"].assign(solo=T["sondagens"].solo.str.lower()).groupby("solo").nspt.agg(["count", "mean", "std"])
        g["cv"] = g["std"] / g["mean"]
        st.dataframe(g.rename(columns={"count": "Leituras", "mean": "Média", "std": "Desvio padrão", "cv": "Coeficiente de variação (CV)"}).round(2))
        st.caption("Sem remover a tendência com a profundidade, que fica para a Fase 2. Por isso o CV tende a sair maior.")

with abas[8]:
    titulo = st.text_input("Obra", "Estaqueamento de demonstração" if fonte == "Exemplo fictício" else "")
    resp = st.text_input("Responsável técnico", "")
    if st.button("Gerar relatório", type="primary"):
        entradas = [["Fonte da resistência", modo], ["Tipo de estaca", tipo]]
        entradas += ([["Fórmula dinâmica", formula + (", convertida em resistência estática equivalente" if equiv else ", carga dinâmica de ruptura")]]
                     if cravacao else [["Seção", f"{secao}, {num(dim)} m; ponta {num(estaca.Ap, 4)} m²; perímetro {num(estaca.U)} m"],
                                       ["Método semiempírico", metodo],
                                       ["Comprimento", f"{num(d.comprimento.min(), 1)} m" if d.comprimento.nunique() == 1 else f"{num(d.comprimento.min(), 1)} a {num(d.comprimento.max(), 1)} m"],
                                       ["Cota de arrasamento", f"{num(cota)} m"], ["Sondagens", ", ".join(f.nome for f in furos)],
                                       ["Valores de resistência por estaca", "3 (Barros et al., 2010)" if tres else "1"],
                                       ["Ponta limitada à resistência lateral", "sim" if limitar else "não"]])
        entradas += [["Estacas e pilares", f"{len(d)} estacas em {d.pilar.nunique()} pilares"],
                     ["Carga permanente e variável totais", f"{num(d.G.sum(), 0)} kN e {num(d.Q.sum(), 0)} kN"],
                     ["Viés do método", f"média {num(vies_m)}; coeficiente de variação (CV) {num(vies_v)}"],
                     ["Fonte do viés", vfonte if (vies_m, vies_v) == (vm, vc) else "informado pelo usuário"],
                     ["Coeficiente de variação (CV) das cargas", f"permanente {num(cvd)}; variável {num(cvl)}"]]
        limites = avisos + [
            "A carga do pilar é dividida igualmente entre as estacas, sem momentos, atrito negativo nem efeito de grupo.",
            "A pf é a de uma estaca isolada. O comportamento do bloco como sistema fica para a Fase 7.",
            "A pf por estaca não inclui a incerteza da distância até o furo.",
            "A escolha entre normal e lognormal muda a pf em ordens de grandeza; por isso as duas são apresentadas."]
        with st.spinner("Montando o PDF..."):
            st.session_state.pdf = (chave + repr((dist, alvo_nome, beta_alvo, titulo, resp)),
                                    gerar_pdf(titulo or "Estaqueamento", resp, entradas, res, furos, varredura, nbr, mc,
                                              (alvo_nome, beta_alvo, periodo, float(np.log10(pf_alvo))), dist, conclusao, limites,
                                              fonte == "Exemplo fictício"))
    pdf = st.session_state.get("pdf")
    if pdf and pdf[0] == chave + repr((dist, alvo_nome, beta_alvo, titulo, resp)):
        st.download_button("Baixar relatório (PDF)", pdf[1], "relatorio_aoki.pdf", "application/pdf")
    elif pdf:
        st.write("Os dados mudaram desde o último relatório. Gere de novo.")

with abas[9]:
    st.latex(r"\beta_{lognormal} = \frac{\ln\left(FS\sqrt{\dfrac{1+v_S^2}{1+v_R^2}}\right)}{\sqrt{\ln\left[(1+v_R^2)(1+v_S^2)\right]}} \qquad "
             r"\beta_{normal} = \frac{1 - 1/FS}{\sqrt{v_R^2 + (v_S/FS)^2}} \qquad p_f = \Phi(-\beta)")
    st.markdown((RAIZ / "docs" / "fase3" / "app_aoki.md").read_text(encoding="utf-8"))
    st.write("Solos aceitos na coluna 'solo': " + ", ".join(SOLOS) + ".")
