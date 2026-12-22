// Interface do app de Aoki: formulário, tabelas editáveis, resultados e memória de cálculo.
"use strict";
let ESQ, P, RES = null, aba = "Resultado", solucoes = [], calculada = "", links = null, INV = null, linksInv = null, pedidoInv = "";
// o projeto inverso não altera o resultado principal
const chave = () => { const { inverso, ...r } = P; return JSON.stringify(r); };
const $ = (s) => document.querySelector(s);
const el = (tag, attrs = {}, ...filhos) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v === true) e.setAttribute(k, ""); else if (v !== false && v != null) e.setAttribute(k, v);
  }
  e.append(...filhos.flat(Infinity).filter((f) => f != null && f !== false && f !== ""));
  return e;
};
async function api(url, corpo) {
  let r;
  try {
    r = await fetch(url, corpo === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) });
  } catch { throw new Error("O programa não respondeu. Confira se a janela preta continua aberta."); }
  const d = await r.json();
  if (d.erro) throw new Error(d.erro);
  return d;
}

// ------------------------------------------------------------------ formulário
const NOMES = { sondagens: "Sondagens", estacas: "Estacas", cargas: "Cargas dos pilares", cravacao: "Diário de cravação" };
const COL = { furo: "Furo", x: "x (m)", y: "y (m)", cota_boca: "Cota da boca (m)", profundidade: "Profundidade (m)", nspt: "N_SPT (golpes)", solo: "Solo",
  estaca: "Estaca", pilar: "Pilar", comprimento: "Comprimento (m)", carga_permanente: "Carga permanente (kN)", carga_variavel: "Carga variável (kN)",
  peso_martelo: "Peso do martelo (kN)", peso_estaca: "Peso da estaca (kN)", altura_queda: "Altura de queda (m)", nega_10_golpes: "Nega em 10 golpes (mm)" };
const solos = () => P.fonte === "sondagens", cravada = () => ESQ.cravadas.includes(P.tipo);
const GRUPOS = () => [
  ["Projeto", [
    ["obra", "Obra"], ["empresa", "Empresa", "", "Vai na capa da memória de cálculo."], ["autor", "Responsável técnico"], ["local", "Cidade"],
    ["ficticio", "Dados fictícios", "", "Marcado, a memória avisa que os dados são só para demonstração. Desmarque ao usar dados reais.", "sim"]]],
  ["Estaca e resistência", [
    ["fonte", "De onde vem a resistência", "", "", [["sondagens", "Sondagens (projeto)"], ["cravacao", "Diário de cravação (obra)"]]],
    ["tipo", "Tipo de estaca", "", "", solos() ? ESQ.tipos : ESQ.cravadas],
    solos() && P.tipo === "pré-moldada" && ["secao", "Seção", "", "", ["circular", "quadrada"]],
    solos() && ["dimensao", "Diâmetro ou lado", "m"],
    solos() && ["metálica", "franki"].includes(P.tipo) && ["area_ponta", "Área da ponta", "m²", "Área real do perfil ou da base alargada. Zero usa o diâmetro."],
    solos() && ["metálica", "franki"].includes(P.tipo) && ["perimetro", "Perímetro do fuste", "m", "Zero usa o diâmetro."],
    solos() && ["metodo", "Método de previsão", "", "Fórmula que transforma o N_SPT, número de golpes da sondagem, em resistência.", ESQ.metodos],
    solos() && ["comprimento", "Comprimento", "m", "Se a tabela de estacas tiver a coluna Comprimento, vale o da tabela."],
    solos() && ["cota_arrasamento", "Cota de arrasamento", "m", "Cota do topo da estaca, no mesmo referencial da boca das sondagens."],
    solos() && ["tres_valores", "Três valores por estaca", "", "Calcula a ponta na cota de projeto, 1 m acima e 1 m abaixo, para captar a variação do solo.", "sim"],
    solos() && ["limitar_ponta", "Limitar a ponta à resistência lateral", "", "Critério da NBR 6122 para estacas não cravadas.", "sim"],
    !solos() && ["formula", "Fórmula dinâmica", "", "Estima a resistência pela nega, o quanto a estaca penetra em dez golpes no fim da cravação.", ESQ.formulas],
    !solos() && ["equivalente", "Converter para resistência estática", "", "As fórmulas dinâmicas superestimam a resistência. A conversão usa o fator de segurança recomendado para cada uma.", "sim"]]],
  ["Incertezas", [
    ["vies_auto", "Usar o viés sugerido", "", "Viés do método: resistência medida em prova de carga dividida pela prevista. Corrige o erro da fórmula.", "sim"],
    P.vies_auto && solos() && ["creditar_vies", "Aceitar viés maior que 1", "", "Os bancos de provas de carga são regionais. Marque só se o seu terreno for parecido.", "sim"],
    !P.vies_auto && ["vies_media", "Média do viés"],
    !P.vies_auto && ["vies_cv", "Coeficiente de variação (CV) do viés", "", "CV é o desvio padrão dividido pela média: mede o quanto os valores se espalham."],
    ["cv_qd", "Coeficiente de variação (CV) da carga permanente", "", "CV é o desvio padrão dividido pela média. O usual é 0,07."],
    ["cv_ql", "Coeficiente de variação (CV) da carga variável", "", "O usual é 0,29."]]],
  ["Critério de aceitação", [
    ["alvo", "Índice de confiabilidade (β) alvo", "", "β é a distância entre o projeto e a falha, em desvios padrão. Quanto maior, mais seguro. Compare só alvos do mesmo período de referência.", ESQ.alvos],
    P.alvo === ESQ.alvos.at(-1) && ["alvo_n", "Uma falha a cada quantas estacas"],
    P.alvo === ESQ.alvos.at(-1) && ["alvo_periodo", "Período de referência"],
    ["distribuicao", "Distribuição de referência", "", "Define a conclusão, a planta e as curvas. As duas aparecem sempre nos resultados.",
      [["automática", "Automática"], ["lognormal", "Lognormal"], ["normal", "Normal"]]]]],
];
const abertos = new Set(["Estaca e resistência", "Tabelas"]);

function campo([k, rot, un = "", ajuda = "", op]) {
  let i;
  const id = "f_" + k;
  const muda = (v, refaz) => { P[k] = v; if (k === "tipo") P.limitar_ponta = !cravada();
    if (k === "fonte" && !solos() && !cravada()) P.tipo = ESQ.cravadas[0];
    marcar(); if (refaz) { formulario(); document.getElementById(id)?.focus(); } };
  if (op === "sim") i = el("input", { id, type: "checkbox", checked: P[k], onchange: () => muda(i.checked, true) });
  else if (op) {
    i = el("select", { id, onchange: () => muda(i.value, true) }, op.map((o) => { const [v, t] = Array.isArray(o) ? o : [o, o]; return el("option", { value: v }, t); }));
    i.value = P[k];
  } else i = el("input", { id, value: String(P[k]).replace(".", typeof P[k] === "number" ? "," : "."), oninput: () => muda(i.value) });
  const largo = op && op !== "sim" || ["obra", "empresa", "autor", "local"].includes(k);
  return el("div", { class: "campo" + (largo ? " largo" : "") }, el("label", { for: id }, rot), i, el("span", { class: "un" }, un), ajuda && el("div", { class: "ajuda" }, ajuda));
}
function grupo(nome, ...corpo) {
  const d = el("details", { class: "grupo", open: abertos.has(nome) }, el("summary", {}, nome), el("div", { class: "corpo" }, corpo));
  d.addEventListener("toggle", () => abertos[d.open ? "add" : "delete"](nome));
  return d;
}
function formulario() {
  const y = scrollY;
  $("#formulario").replaceChildren(...GRUPOS().map(([n, c]) => grupo(n, c.filter(Boolean).map(campo))),
    grupo("Tabelas", el("p", { class: "texto-grupo" }, "Digite, cole do Excel ou abra um CSV. Ao colar, as linhas entram a partir da célula escolhida."),
      (solos() ? ["sondagens", "estacas", "cargas"] : ["estacas", "cargas", "cravacao"]).map(tabela)));
  scrollTo(0, y);
}

function tabela(nome) {
  if (!P.tabelas[nome]) P.tabelas[nome] = [ESQ.colunas[nome].slice()];
  const T = P.tabelas[nome], cab = T[0], corpo = el("tbody");
  const linha = (l) => {
    const tr = el("tr", {}, cab.map((c, j) => el("td", {}, el("input", { value: l[j] ?? "", "aria-label": COL[c] || c, list: c === "solo" ? "solos" : null, style: c === "solo" ? "min-width:165px" : null,
      oninput: (e) => { l[j] = e.target.value; marcar(); },
      onpaste: (e) => {
        const txt = e.clipboardData.getData("text");
        if (!/[\t\n]/.test(txt.trim())) return;
        e.preventDefault();
        const i0 = T.indexOf(l);
        txt.replace(/\r/g, "").replace(/\n+$/, "").split("\n").forEach((s, di) => {
          while (T.length <= i0 + di) T.push(cab.map(() => ""));
          s.split("\t").forEach((v, dj) => { if (j + dj < cab.length) T[i0 + di][j + dj] = v.trim(); });
        });
        marcar(); formulario();
      } }))), el("td", {}, el("button", { class: "sec peq", title: "Remover linha", "aria-label": "Remover linha", onclick: () => { T.splice(T.indexOf(l), 1); tr.remove(); marcar(); } }, "×")));
    return tr;
  };
  if (T.length === 1) T.push(cab.map(() => ""));
  corpo.append(...T.slice(1).map(linha));
  const arq = el("input", { type: "file", accept: ".csv,.txt", hidden: true, onchange: async () => {
    if (!arq.files[0]) return;
    const b = new Uint8Array(await arq.files[0].arrayBuffer());
    let s = ""; for (const x of b) s += String.fromCharCode(x);
    try { P.tabelas[nome] = (await api("/api/csv", { tabela: nome, conteudo: btoa(s) })).linhas; P.ficticio = false; marcar(); formulario(); } catch (e) { estado(e.message, true); }
  } });
  const bt = (t, f) => el("button", { class: "sec peq", onclick: f }, t);
  return el("div", {}, el("h3", {}, NOMES[nome]),
    el("div", { class: "grade" }, el("table", { class: "tab" }, el("thead", {}, el("tr", {}, cab.map((c) => el("th", {}, COL[c] || c)), el("th", {}, ""))), corpo)),
    el("div", { class: "barra-tab" }, arq, bt("Adicionar linha", () => { const l = cab.map(() => ""); T.push(l); corpo.append(linha(l)); corpo.lastChild.querySelector("input").focus(); }),
      bt("Abrir CSV", () => arq.click()), bt("Baixar CSV", () => baixar(`${nome}.csv`, "\ufeff" + T.map((l) => l.join(";")).join("\n"))),
      bt("Limpar", () => { P.tabelas[nome] = [cab.slice()]; P.ficticio = false; marcar(); formulario(); }),
      nome === "estacas" && !cab.includes("comprimento") && solos() ? bt("Comprimento por estaca", () => { cab.push("comprimento"); T.slice(1).forEach((l) => l.push(P.comprimento)); marcar(); formulario(); }) : null));
}
function baixar(nome, texto) {
  const a = el("a", { href: URL.createObjectURL(new Blob([texto])), download: nome });
  a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
function estado(t, erro) { const s = $("#estado"); s.textContent = t; s.className = erro ? "nok" : "dica"; }
function marcar() { if (RES && chave() !== calculada) estado("Os dados mudaram. Calcule de novo."); }

// ------------------------------------------------------------------ resultados
const ABAS = ["Resultado", "Planta", "Curvas", "Norma", "Projeto inverso", "Comparar soluções", "Memória de cálculo", "Siglas"];
const tab = (cab, linhas) => el("div", { class: "rol" }, el("table", { class: "tab" }, el("tr", {}, cab.map((c) => el("th", {}, c))), linhas.map((l) => el("tr", {}, l.map((c) => el("td", {}, String(c)))))));
const figura = (k, de = RES) => { const f = de.figuras.find((x) => x.chave === k); if (!f) return null;
  const e = el("figure"); e.innerHTML = f.svg; e.firstChild.setAttribute("role", "img"); e.firstChild.setAttribute("aria-label", f.legenda); e.append(el("figcaption", {}, f.legenda + ".")); return e; };
const t = (s) => el("p", {}, s), h = (s) => el("h3", {}, s);

function desenhar() {
  $("#abas").replaceChildren(...ABAS.map((a) => el("button", { role: "tab", "aria-selected": String(a === aba), onclick: () => { aba = a; desenhar(); } }, a)));
  const c = $("#conteudo");
  if (aba === "Siglas") {
    const l = (x) => x.map(([a, b, d]) => [a, b, d]);
    return c.replaceChildren(h("Abreviaturas e siglas"), tab(["Sigla", "Nome", "O que é"], l(ESQ.siglas)), h("Símbolos"), tab(["Símbolo", "Nome", "O que é"], l(ESQ.simbolos)));
  }
  if (aba === "Comparar soluções") return comparar(c);
  if (!RES) return c.replaceChildren(el("p", { class: "dica" }, "Preencha os dados e clique em Calcular."));
  if (aba === "Projeto inverso") return inverso(c);
  const r = RES, i = r.dist === "lognormal" ? 1 : 2;
  const corpo = {
    "Resultado": () => [
      el("div", { class: "numeros" }, [[r.resumo[0][1], "Fator de segurança (FS) médio: resistência dividida pela carga"], [r.resumo[2][i], `Índice de confiabilidade (β), distribuição ${r.dist}: distância até a falha`],
        [r.resumo[3][i].split(" (")[0], "Probabilidade de falha (pf): chance de a carga superar a resistência"]].map(([v, x]) => el("div", {}, el("b", {}, v), el("span", {}, x)))),
      el("p", { class: r.atende ? "ok" : "nok" }, r.conclusao[1]), r.conclusao.slice(2).map(t), r.avisos.map((a) => el("p", { class: "aviso" }, a)),
      h("As duas distribuições lado a lado"), tab(["Indicador", "Lognormal", "Normal"], r.resumo), figura("densidades"),
      h("Grandezas do cálculo"), tab(["Grandeza", "Valor"], r.grandezas), el("p", { class: "dica" }, `Viés do método: média ${r.vies.media} e coeficiente de variação (CV) ${r.vies.cv}. Fonte: ${r.vies.fonte}.`)],
    "Planta": () => [figura("planta"), tab(["Estaca", "Pilar", "Furo", "Solicitação (kN)", "Resistência prevista (kN)", "Fator de segurança (FS) previsto", "Índice de confiabilidade (β), lognormal",
      "Probabilidade de falha (pf), lognormal", "Índice de confiabilidade (β), normal", "Probabilidade de falha (pf), normal"], r.estacas)],
    "Curvas": () => [figura("curvas"), figura("comprimento"), figura("aderencia")],
    "Norma": () => [t("A norma compara a resistência prevista com a carga. A confiabilidade também considera a dispersão dos dois."), tab(["Critério", "Exigido", "Obtido", "Situação"], r.norma),
      el("p", { class: "dica" }, "Os fatores da NBR 6122 vêm de fontes secundárias. Confira na edição vigente.")],
    "Memória de cálculo": () => [t("Gera a memória passo a passo no padrão da ABNT, em PDF, Word e HTML. A estaca mais crítica é calculada por extenso."),
      el("button", { onclick: memoria }, "Gerar memória de cálculo"),
      links ? el("p", { class: "links" }, ["pdf", "docx", "html"].map((f) => [f, links[f]]).map(([f, u]) => el("a", { href: u, target: "_blank" }, { pdf: "Abrir PDF", docx: "Baixar Word", html: "Abrir HTML" }[f]))) : null,
      links ? el("p", { class: "dica" }, "Ao abrir o Word, aceite atualizar os campos para montar o sumário.") : null],
  }[aba]();
  c.replaceChildren(...corpo.flat().filter(Boolean));
}

async function memoria(e) {
  if (chave() !== calculada) return estado("Os dados mudaram. Calcule antes de gerar a memória.", true);
  e.target.disabled = true; e.target.textContent = "Gerando...";
  try { links = await api("/api/memoria", P); estado("Memória gerada."); } catch (x) { estado(x.message, true); }
  desenhar();
}

// ------------------------------------------------------------------ projeto inverso (Fase 7)
const CAMPOS_INV = () => { const I = P.inverso, alvos = ESQ.inverso.alvos; return [
  ["O que procurar", [
    ["variavel", "Geometria procurada", "", "A outra dimensão fica como está nos dados da estaca.", [["comprimento", "Comprimento"], ["diametro", "Diâmetro"]]],
    ["alvo", "Alvo de confiabilidade", "", "Índice de confiabilidade (β) que a estaca deve atingir.", alvos],
    I.alvo === alvos.at(-2) && ["alvo_beta", "Índice de confiabilidade (β) alvo"],
    I.alvo === alvos.at(-1) && ["alvo_n", "Uma falha a cada quantas estacas"],
    ["carga", "Estaca de referência", "", "", [["maior", "A mais carregada"], ["media", "Carga média"]]],
    ["distribuicao", "Distribuição das variáveis", "", "", [["lognormal", "Lognormal"], ["normal", "Normal (conservadora)"]]],
    ["com_prova", "Há provas de carga na fase de projeto", "", "Reduz de 2,0 para 1,6 o fator de segurança (FS) global usado na comparação.", "sim"],
    ["de", "Buscar de", "m", "Vazio usa a faixa automática."], ["ate", "até", "m"], ["passo", "Passo", "m", "Vazio usa 0,5 m no comprimento e 0,05 m no diâmetro."]]],
  ["Custos", [
    ["custo_metro", "Custo da estaca por metro", "R$/m", I.variavel === "diametro" ? "Do diâmetro atual. Cresce com a área da seção." : ""], ["custo_bloco", "Custo do bloco por estaca", "R$"], ["custo_mobilizacao", "Mobilização da obra", "R$"],
    ["falha_reforco", "Falha: reforço", "R$"], ["falha_atraso", "Falha: atraso", "R$"], ["falha_dano", "Falha: dano", "R$", "Custos de uma estaca que falha."]]]]; };

function inverso(c) {
  if (!solos()) return c.replaceChildren(t("O projeto inverso precisa das sondagens. Em “De onde vem a resistência”, escolha Sondagens (projeto) e calcule."));
  const I = P.inverso;
  const cp = ([k, rot, un = "", ajuda = "", op]) => {
    const id = "i_" + k, muda = (v, refaz) => { I[k] = v; if (/^(custo|falha)_/.test(k)) I.custos_exemplo = false; if (refaz) { inverso(c); document.getElementById(id)?.focus(); } else aviso(); };
    let i;
    if (op === "sim") i = el("input", { id, type: "checkbox", checked: I[k], onchange: () => muda(i.checked, true) });
    else if (op) { i = el("select", { id, onchange: () => muda(i.value, true) }, op.map((o) => { const [v, x] = Array.isArray(o) ? o : [o, o]; return el("option", { value: v }, x); })); i.value = I[k]; }
    else i = el("input", { id, value: String(I[k]).replace(".", typeof I[k] === "number" ? "," : "."), oninput: () => muda(i.value) });
    return el("div", { class: "campo" + (op && op !== "sim" ? " largo" : "") }, el("label", { for: id }, rot), i, el("span", { class: "un" }, un), ajuda && el("div", { class: "ajuda" }, ajuda));
  };
  const erro = el("p", { class: "dica", role: "status" });
  const velho = () => INV && JSON.stringify(I) !== pedidoInv;
  const aviso = () => { erro.className = "dica"; erro.textContent = velho() ? "Os dados mudaram. Calcule de novo." : ""; };
  const pedir = async (e, texto, f) => {
    if (chave() !== calculada) { erro.className = "nok"; erro.textContent = "Os dados da esquerda mudaram. Clique em Calcular antes."; return; }
    const rot = e.target.textContent; e.target.disabled = true; e.target.textContent = texto;
    try { await f(); inverso(c); } catch (x) { erro.className = "nok"; erro.textContent = x.message; e.target.disabled = false; e.target.textContent = rot; }
  };
  const corpo = [t("O cálculo usual parte da estaca e chega ao índice de confiabilidade (β). Aqui é o contrário: escolha o alvo, e o app acha a menor estaca que o atinge e a de menor custo total, com o risco incluído."),
    ...CAMPOS_INV().map(([n, cs]) => el("details", { class: "grupo", open: n === "Custos" ? !INV : true }, el("summary", {}, n), el("div", { class: "corpo" }, cs.filter(Boolean).map(cp)))),
    el("div", { class: "botoes" }, el("button", { onclick: (e) => pedir(e, "Calculando...", async () => { const p = JSON.stringify(I); INV = await api("/api/inverso", { projeto: P, inverso: I }); pedidoInv = p; linksInv = null; }) }, "Calcular projeto inverso")), erro];
  if (INV) {
    const r = INV;
    const varre = tab(r.cabVarredura.concat("Marca"), r.varredura.map((l, k) => [...l, (r.marcas[k] || []).join(", ")]));
    Object.keys(r.marcas).forEach((k) => varre.querySelectorAll("tr")[+k + 1].classList.add("linha-marca"));
    corpo.push(el("div", { class: "numeros" }, r.numeros.map(([v, x]) => el("div", {}, el("b", {}, v), el("span", {}, x)))), r.conclusao.map(t), r.avisos.map((a) => el("p", { class: "aviso" }, a)),
      figura("inv_beta", r), el("p", { class: "dica" }, [r.exato, r.simulacao].join(" ")), h("Custo e risco"), figura("inv_custo", r),
      t("Estaca curta é barata, mas o risco domina. Estaca longa quase não tem risco, mas custa mais. O mínimo equilibra os dois."),
      h("Ganho em relação à norma, por sondagem"), tab(r.cabTrechos, r.trechos), el("p", { class: "dica" }, "A linha de cada sondagem não inclui a variação entre sondagens nem a incerteza da distância até a estaca."),
      h("Terreno homogêneo ou variável"), figura("inv_cv", r) || t("Nenhuma dispersão da faixa analisada atinge o alvo."), h("Todos os valores calculados"), varre,
      h("Memória de cálculo"), el("div", { class: "botoes" }, el("button", { class: "sec", onclick: (e) => velho() ? aviso() : pedir(e, "Gerando...", async () => { linksInv = await api("/api/memoria_inverso", { projeto: P, inverso: I }); }) }, "Gerar memória do projeto inverso")),
      linksInv && el("p", { class: "links" }, ["pdf", "docx", "html"].map((f) => el("a", { href: linksInv[f], target: "_blank" }, { pdf: "Abrir PDF", docx: "Baixar Word", html: "Abrir HTML" }[f]))));
  }
  c.replaceChildren(...corpo.flat().filter(Boolean)); aviso();
}

function comparar(c) {
  const v = { nome: "Solução", fs: "2,00", vR: "0,20", vS: "0,10" }, erro = el("p", { class: "nok" });
  const nomeAtual = `${solos() ? P.metodo : P.formula}, ${P.tipo}` + (solos() ? `, ${P.comprimento} m` : "");
  const soma = async (itens) => { try { solucoes.push(...await api("/api/formulas", itens)); comparar(c); } catch (e) { erro.textContent = e.message; } };
  const cp = (k, r) => el("div", { class: "campo" }, el("label", { for: "c_" + k }, r), el("input", { id: "c_" + k, value: v[k], oninput: (e) => { v[k] = e.target.value; } }), el("span"));
  c.replaceChildren(t("Soluções com o mesmo fator de segurança (FS) podem ter probabilidades de falha (pf) muito diferentes."),
    el("div", { class: "barra-tab" }, RES && el("button", { class: "sec", onclick: () => soma([{ nome: nomeAtual, ...RES.solucao }]) }, "Guardar a solução calculada"),
      el("button", { class: "sec", onclick: () => soma(ESQ.publicados.filter((p) => !solucoes.some((s) => s.nome === p.nome))) }, "Casos publicados"),
      el("button", { class: "sec", onclick: () => { solucoes = []; comparar(c); } }, "Limpar")),
    solucoes.length ? tab(["Solução", "Fator de segurança (FS)", "Coeficiente de variação (CV) da resistência", "Coeficiente de variação (CV) da solicitação", "Índice de confiabilidade (β), normal",
      "Probabilidade de falha (pf), normal", "Índice de confiabilidade (β), lognormal", "Probabilidade de falha (pf), lognormal"],
      solucoes.map((s) => [s.nome, ...[s.fs, s.vR, s.vS].map((x) => x.toLocaleString("pt-BR", { maximumFractionDigits: 3 })), s.beta_normal, s.pf_normal, s.beta_lognormal, s.pf_lognormal])) : "",
    h("Cálculo direto"), cp("nome", "Nome"), cp("fs", "Fator de segurança (FS) médio"), cp("vR", "Coeficiente de variação (CV) da resistência"), cp("vS", "Coeficiente de variação (CV) da solicitação"),
    el("div", { class: "botoes" }, el("button", { onclick: () => soma([v]) }, "Calcular e adicionar")), erro);
}

async function calcular() {
  const b = $("#bt-calcular"), pedido = chave();
  b.disabled = true; estado("Calculando...");
  try {
    RES = await api("/api/calcular", P); calculada = pedido; links = null; INV = null; linksInv = null; estado("Resultado atualizado."); marcar(); desenhar();
  } catch (e) {
    RES = null; estado("Não foi possível calcular."); if (["Siglas", "Comparar soluções"].includes(aba)) aba = "Resultado";
    desenhar(); $("#conteudo").replaceChildren(el("div", { class: "erro-caixa", role: "alert" }, e.message));
  }
  b.disabled = false;
}
function abrir(p) { P = { ...structuredClone(ESQ.padrao), ...p }; P.tabelas = { ...p.tabelas }; P.inverso = { ...ESQ.inverso.padrao, ...p.inverso }; formulario(); calcular(); }

$("#bt-calcular").onclick = calcular;
$("#bt-exemplo").onclick = async () => abrir(await api("/api/exemplo"));
$("#bt-abrir").onclick = () => $("#arq").click();
$("#arq").onchange = async (e) => { const f = e.target.files[0]; e.target.value = ""; if (!f) return;
  try { const p = JSON.parse(await f.text()); if (!p || !p.tabelas) throw 0; abrir(p); } catch { estado("Este arquivo não é um projeto deste app.", true); } };
$("#bt-salvar").onclick = () => baixar((P.obra || "projeto").replace(/[^\p{L}\p{N}]+/gu, "_") + ".json", JSON.stringify(P, null, 1));
(async () => {
  try {
    ESQ = await api("/api/esquema");
    document.body.append(el("datalist", { id: "solos" }, ESQ.solos.map((s) => el("option", { value: s }))));
    abrir(await api("/api/exemplo"));
  } catch (e) { estado(e.message, true); }
})();
