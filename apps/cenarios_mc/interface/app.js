// Interface do Monte Carlo de cenários: modelo, variáveis, correlação, cenários, resultados e exportação.
"use strict";
let ESQ, P, RES = null, V = null, aba = "Cenários", calculada = "", links = null, vista = { verificacao: null, cenario: 0 }, pedidoAtual = 0;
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
const br = (v) => typeof v === "number" ? String(v).replace(".", ",") : String(v ?? "");
const escolha = (id, valor, ops, muda, extra = {}) => { const s = el("select", { id, onchange: () => muda(s.value), ...extra }, ops.map(([v, t]) => el("option", { value: v }, t))); s.value = valor; return s; };

// ------------------------------------------------------------------ modelo atual
const modelo = () => ESQ.modelos.find((m) => m.chave === P.modelo);
const propria = () => P.modelo === ESQ.propria;
const rotulo = (e) => e.nome === e.simbolo ? e.nome : `${e.nome} (${e.simbolo})`;
function entradas() {
  if (propria()) return (P.variaveis || Object.keys(P.entradas)).map((k) => ({ chave: k, simbolo: k, nome: P.rotulos[k]?.nome || k, unidade: P.rotulos[k]?.unidade || "", grupo: "", ajuda: "", faixa: "", sugestao: null }));
  return modelo().entradas.filter((e) => !e.quando || e.quando[1].includes(P.opcoes[e.quando[0]]));
}
const aleatorias = () => entradas().filter((e) => { const d = P.entradas[e.chave]; return d && d.tipo !== "fixo" && String(d.cv).replace(",", ".") > 0; });
const projeto = () => { const { variaveis, ...p } = P; return p; };

// ------------------------------------------------------------------ formulário
const abertos = new Set(["Modelo", "Variáveis", "Cenários"]);
function grupo(nome, ...corpo) {
  const d = el("details", { class: "grupo", open: abertos.has(nome) }, el("summary", {}, nome), el("div", { class: "corpo" }, corpo));
  d.addEventListener("toggle", () => abertos[d.open ? "add" : "delete"](nome));
  return d;
}
function campo(id, rot, controle, un = "", ajuda = "", largo = false) {
  return el("div", { class: "campo" + (largo ? " largo" : "") }, el("label", { for: id }, rot), controle, el("span", { class: "un" }, un), ajuda && el("div", { class: "ajuda" }, ajuda));
}
const texto = (k, rot, largo, un, ajuda) => campo("f_" + k, rot, el("input", { id: "f_" + k, value: br(P[k]), oninput: (e) => { P[k] = e.target.value; marcar(); } }), un, ajuda, largo);

function gModelo() {
  const m = modelo(), id = "f_modelo";
  const trocar = (v) => { const novo = structuredClone(ESQ.modelos.find((x) => x.chave === v).exemplo); if (!P.ficticio) { for (const k of ["obra", "empresa", "autor", "local"]) novo[k] = P[k]; }
    abrir(novo); };
  const itens = [campo(id, "O que analisar", escolha(id, P.modelo, ESQ.modelos.map((x) => [x.chave, x.nome]), trocar), "", m.descricao + " Ao trocar, entram os valores do exemplo.", true)];
  for (const o of m.opcoes) itens.push(campo("o_" + o.chave, o.nome, escolha("o_" + o.chave, P.opcoes[o.chave], o.valores.map((v) => [v, v]), (v) => { P.opcoes[o.chave] = v; marcar(); formulario(); document.getElementById("o_" + o.chave).focus(); }), "", o.ajuda, true));
  if (P.modelo === "estaca") itens.push(el("div", { class: "barra-tab" }, el("button", { class: "sec peq", onclick: async () => {
    try { const r = await api("/api/vies", { tipo: P.opcoes.tipo, metodo: P.opcoes.metodo }); P.entradas.M = { tipo: "lognormal", media: r.media, cv: r.cv }; marcar(); formulario(); estado(`Viés do método: média ${br(r.media)} e CV ${br(r.cv)}. Fonte: ${r.fonte}.`); } catch (e) { estado(e.message, true); } } }, "Usar o viés sugerido para esta estaca e este método")));
  if (propria()) {
    const err = el("p", { class: "nok" }), t = el("textarea", { id: "f_formula", rows: 5, spellcheck: "false", oninput: () => { P.formula = t.value; marcar(); } });
    t.value = P.formula;
    itens.push(el("div", { style: "padding:8px 0" }, el("label", { for: "f_formula", style: "font-weight:500" }, "Fórmula do fator de segurança (FS)"), t,
      el("p", { class: "dica" }, `Uma conta por linha; a última dá o FS. Use ponto decimal, ^ para potência e estas funções: ${ESQ.funcoes.join(", ")}. As funções sen, cos e tan recebem radianos; escreva tan(rad(phi)) para ângulo em graus.`), err,
      el("button", { class: "sec peq", onclick: async () => { try { await lerFormula(); formulario(); } catch (e) { err.textContent = e.message; } } }, "Reconhecer variáveis")));
  }
  return grupo("Modelo", itens);
}
async function lerFormula() {
  const { variaveis } = await api("/api/formula", { formula: P.formula });
  P.variaveis = variaveis;
  for (const v of variaveis) P.entradas[v] ??= { tipo: "fixo", media: 1, cv: 0 };
  for (const v of Object.keys(P.entradas)) if (!variaveis.includes(v)) { delete P.entradas[v]; delete P.rotulos[v]; }
  P.correlacao = P.correlacao.filter(([a, b]) => variaveis.includes(a) && variaveis.includes(b));
  for (const c of P.cenarios) c.mudancas = c.mudancas.filter(([k]) => variaveis.includes(k));
}

const GRUPOS = { solo: "Solo", "água": "Água", carga: "Cargas", "método": "Método de cálculo", geometria: "Geometria" };
function gVariaveis() {
  const corpo = el("tbody"), todas = entradas();
  const linha = (e) => {
    const d = P.entradas[e.chave] ??= { tipo: "fixo", media: 1, cv: 0 }, fixo = d.tipo === "fixo";
    const inp = (k, rot) => el("input", { value: br(d[k]), "aria-label": `${rot} de ${e.nome}`, inputmode: "decimal", oninput: (x) => { d[k] = x.target.value; marcar(); }, onchange: () => { if (k === "cv") correlacao(); } });
    const nome = propria()
      ? [el("b", {}, e.simbolo), el("input", { value: P.rotulos[e.chave]?.nome || "", placeholder: "nome", "aria-label": `Nome de ${e.chave}`, oninput: (x) => { (P.rotulos[e.chave] ??= {}).nome = x.target.value; marcar(); } }),
        el("input", { value: P.rotulos[e.chave]?.unidade || "", placeholder: "unidade", "aria-label": `Unidade de ${e.chave}`, oninput: (x) => { (P.rotulos[e.chave] ??= {}).unidade = x.target.value; marcar(); } })]
      : [el("b", {}, rotulo(e)), el("span", {}, [e.unidade, e.ajuda].filter(Boolean).join(". "))];
    return el("tr", {}, el("td", { class: "nome" }, nome),
      el("td", {}, escolha(null, d.tipo, Object.entries(ESQ.tipos), (v) => { d.tipo = v; if (v !== "fixo" && !(String(d.cv).replace(",", ".") > 0)) d.cv = e.sugestao ?? .1; marcar(); formulario(); }, { "aria-label": `Distribuição de ${e.nome}` }),
        e.grupo !== "geometria" && el("div", { class: "sub-linha" }, el("button", { class: "sec peq", title: "Calcular média e coeficiente de variação (CV) a partir de valores medidos", onclick: () => dados(e) }, "Dados medidos"))),
      el("td", {}, inp("media", "Média ou valor")),
      el("td", {}, fixo ? el("span", { class: "dica" }, "–") : inp("cv", "Coeficiente de variação"),
        e.faixa ? el("div", { class: "sub-linha" }, el("button", { class: "sec peq", title: e.faixa, onclick: () => { if (d.tipo === "fixo") d.tipo = "lognormal"; d.cv = e.sugestao; marcar(); formulario(); } }, `Usar ${br(e.sugestao)}`)) : null));
  };
  if (propria()) corpo.append(...todas.map(linha));
  else for (const [g, n] of Object.entries(GRUPOS)) { const l = todas.filter((e) => e.grupo === g); if (l.length) corpo.append(el("tr", { class: "grupo-var" }, el("td", { colspan: 4 }, n)), ...l.map(linha)); }
  const arq = el("input", { type: "file", accept: ".csv,.txt", hidden: true, onchange: async () => {
    if (!arq.files[0]) return;
    try {
      const r = (await api("/api/importar", { conteudo: await arq.files[0].text() })).entradas, sim = todas.map((e) => [e.chave, e.simbolo]);
      let n = 0; for (const [k, v] of Object.entries(r)) { const c = sim.find(([a, b]) => a === k || b === k); if (c) { P.entradas[c[0]] = v; n++; } }
      P.ficticio = false; marcar(); formulario(); estado(n ? `${n} de ${Object.keys(r).length} variáveis importadas.` : "Nenhuma variável do arquivo existe neste modelo. Use os símbolos da tela.", !n);
    } catch (e) { estado(e.message, true); }
  } });
  const faixas = todas.filter((e) => e.faixa);
  return grupo("Variáveis", el("p", { class: "texto-grupo" }, "Valor fixo é certo. As outras opções são distribuições: o valor varia em torno da média, e o coeficiente de variação (CV), desvio padrão dividido pela média, diz o quanto."),
    el("div", { class: "rol" }, el("table", { class: "tab vars" }, el("thead", {}, el("tr", {}, ["Entrada", "Comportamento", "Média ou valor", "Coeficiente de variação (CV)"].map((t) => el("th", {}, t)))), corpo)),
    el("div", { class: "barra-tab" }, arq, el("button", { class: "sec peq", onclick: () => arq.click() }, "Importar variáveis (CSV)"),
      el("button", { class: "sec peq", onclick: () => baixar("variaveis.csv", "\ufeffvariavel;media;cv;distribuicao\n" + todas.map((e) => { const d = P.entradas[e.chave]; return [e.chave, br(d.media), d.tipo === "fixo" ? 0 : br(d.cv), d.tipo].join(";"); }).join("\n")) }, "Baixar variáveis (CSV)")),
    faixas.length ? el("details", { style: "margin-bottom:10px" }, el("summary", { class: "dica" }, "Faixas de coeficiente de variação (CV) da literatura"), tab(["Entrada", "Faixa e fonte"], faixas.map((e) => [rotulo(e), e.faixa]))) : null);
}
let alvoDados = null;
function dados(e) { alvoDados = e; $("#dados-titulo").textContent = `Dados medidos: ${e.nome}`; $("#dados-texto").value = ""; $("#dados-erro").textContent = ""; $("#dados").showModal(); $("#dados-texto").focus(); }

function correlacao() {
  const alvo = $("#correlacao"); if (!alvo) return;
  const a = aleatorias();
  if (a.length < 2) return alvo.replaceChildren(el("p", { class: "dica" }, "Defina pelo menos duas variáveis aleatórias."));
  const acha = (x, y) => P.correlacao.find(([i, j]) => i === x && j === y || i === y && j === x);
  const muda = (x, y, v) => { const c = acha(x, y); if (c) c[2] = v; else P.correlacao.push([x, y, v]); P.correlacao = P.correlacao.filter((k) => String(k[2]).trim() !== "" && k[2] !== "0"); marcar(); };
  alvo.replaceChildren(el("div", { class: "rol" }, el("table", { class: "tab cor" }, el("tr", {}, el("th", {}, ""), a.slice(0, -1).map((e) => el("th", { title: e.nome }, e.simbolo))),
    a.slice(1).map((l, i) => el("tr", {}, el("th", { title: l.nome }, l.simbolo), a.slice(0, -1).map((c, j) => j <= i
      ? el("td", {}, el("input", { value: br(acha(l.chave, c.chave)?.[2] ?? 0), "aria-label": `Correlação entre ${l.nome} e ${c.nome}`, oninput: (x) => muda(c.chave, l.chave, x.target.value) })) : el("td", { class: "vazio" })))))));
}
function gCorrelacao() {
  const g = grupo("Correlação entre variáveis", el("p", { class: "texto-grupo" }, "De -1 a 1. Zero significa que uma variável não diz nada sobre a outra. " + ESQ.correlacao + "."), el("div", { id: "correlacao" }));
  return g;
}

function gCenarios() {
  const ents = entradas(), chaves = new Set(ents.map((e) => e.chave));
  const caixa = (c) => {
    const lin = (m) => el("div", { class: "mudanca" }, escolha(null, m[0], ents.map((e) => [e.chave, rotulo(e)]), (v) => { m[0] = v; marcar(); }, { "aria-label": "Entrada" }),
      escolha(null, m[1], Object.entries(ESQ.acoes), (v) => { m[1] = v; marcar(); }, { "aria-label": "Mudança" }), el("input", { value: br(m[2]), "aria-label": "Valor", oninput: (e) => { m[2] = e.target.value; marcar(); } }),
      el("button", { class: "sec peq", "aria-label": "Remover mudança", title: "Remover mudança", onclick: () => { c.mudancas.splice(c.mudancas.indexOf(m), 1); marcar(); formulario(); } }, "×"));
    return el("div", { class: "cenario" }, el("div", { class: "topo" }, el("input", { value: c.nome, "aria-label": "Nome do cenário", oninput: (e) => { c.nome = e.target.value; marcar(); } }),
      el("button", { class: "sec peq", onclick: () => { P.cenarios.splice(P.cenarios.indexOf(c), 1); marcar(); formulario(); } }, "Excluir")),
      c.mudancas.filter((m) => chaves.has(m[0])).map(lin), el("button", { class: "sec peq", onclick: () => { c.mudancas.push([ents[0].chave, "vezes", 1]); marcar(); formulario(); } }, "Adicionar mudança"));
  };
  return grupo("Cenários", el("p", { class: "texto-grupo" }, "Cada cenário muda uma ou mais entradas do caso base. Todos usam os mesmos sorteios, para a diferença vir só do cenário."), P.cenarios.map(caixa),
    el("div", { class: "barra-tab" }, el("button", { class: "sec", disabled: P.cenarios.length >= ESQ.max_cenarios, onclick: () => { let n = P.cenarios.length + 1; while (P.cenarios.some((c) => c.nome === `Cenário ${n}`)) n++; P.cenarios.push({ nome: `Cenário ${n}`, mudancas: [[ents[0].chave, "vezes", 1]] }); marcar(); formulario(); } }, "Adicionar cenário"),
      P.cenarios.length >= ESQ.max_cenarios && el("span", { class: "dica" }, `Máximo de ${ESQ.max_cenarios} cenários.`)));
}
function formulario() {
  const y = scrollY, m = modelo();
  $("#formulario").replaceChildren(gModelo(), gVariaveis(), gCorrelacao(), gCenarios(),
    grupo("Critérios e simulação", m.saidas.map((s) => campo("m_" + s.nome, `FS mínimo: ${s.nome.toLowerCase()}`, el("input", { id: "m_" + s.nome, value: br(P.fs_min[s.nome] ?? s.min), oninput: (e) => { P.fs_min[s.nome] = e.target.value; marcar(); } }), "", s.norma + ".")),
      texto("beta_alvo", "Índice de confiabilidade (β) alvo", false, "", "Distância entre o projeto e a falha, em desvios padrão. O valor 3,0 equivale a uma falha em cada 740 casos."),
      texto("n_inicial", "Simulações iniciais"), texto("n_max", "Máximo de simulações por cenário", false, "", "Se não bastar, o programa troca para a amostragem por importância, que concentra os sorteios perto da falha."),
      texto("cv_alvo", "Erro aceito na probabilidade de falha (pf)", false, "", "Coeficiente de variação (CV) da estimativa. As simulações aumentam até ficar abaixo dele. O usual é 0,10."),
      texto("semente", "Semente", false, "", "Número que inicia os sorteios. O mesmo número repete exatamente a mesma análise.")),
    grupo("Projeto", texto("obra", "Obra", true), texto("empresa", "Empresa", true), texto("autor", "Responsável técnico", true), texto("local", "Cidade", true),
      campo("f_ficticio", "Dados fictícios", el("input", { id: "f_ficticio", type: "checkbox", checked: P.ficticio, onchange: (e) => { P.ficticio = e.target.checked; marcar(); } }), "", "Marcado, a memória avisa que os dados são só para demonstração. Desmarque ao usar dados reais.")));
  correlacao();
  scrollTo(0, y);
}
function baixar(nome, txt) { const a = el("a", { href: URL.createObjectURL(new Blob([txt])), download: nome }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); }
function estado(t, erro) { const s = $("#estado"); s.textContent = t; s.className = erro ? "nok" : "dica"; }
const mudou = () => JSON.stringify(projeto()) !== calculada;
function marcar() { if (RES && mudou()) estado("Os dados mudaram. Simule de novo."); }

// ------------------------------------------------------------------ resultados
const ABAS = ["Cenários", "Distribuição", "Sensibilidade", "Convergência", "Memória e exportação", "Siglas"];
const tab = (cab, linhas, atual = -1) => el("div", { class: "rol" }, el("table", { class: "tab" }, el("tr", {}, cab.map((c) => el("th", {}, c))), linhas.map((l, i) => el("tr", { class: i === atual ? "linha-atual" : null }, l.map((c) => el("td", {}, String(c)))))));
const LEG = { acumuladas: "Curvas acumuladas do fator de segurança (FS) por cenário. Quanto mais à esquerda, menos seguro.", betas: "Índice de confiabilidade (β) de cada cenário e o alvo.",
  histograma: "Distribuição do fator de segurança (FS) nas simulações.", acumulada: "Porcentagem de simulações com fator de segurança (FS) até cada valor.", tornado: "Tornado: fator de segurança (FS) quando cada entrada vai do quantil de 10% ao de 90%, com as outras na média.",
  postos: "Correlação de postos entre cada entrada e o fator de segurança (FS). Perto de 1 ou de -1, a entrada comanda o resultado.", convergencia: "A estimativa da probabilidade de falha (pf) se estabiliza com mais simulações." };
const figura = (k) => { if (!V.figuras[k]) return null; const e = el("figure"); e.innerHTML = V.figuras[k]; e.firstChild.setAttribute("role", "img"); e.firstChild.setAttribute("aria-label", LEG[k]); e.append(el("figcaption", {}, LEG[k])); return e; };
const t = (s) => el("p", {}, s), h = (s) => el("h3", {}, s);

function seletores(comCenario) {
  const varias = RES.verificacoes.length > 1;
  if (!varias && !comCenario) return null;
  return el("div", { class: "vista" }, varias && el("label", {}, "Verificação", escolha("v_verif", V.verif, RES.verificacoes.map((v) => [v, v]), (v) => ver({ verificacao: v }))),
    comCenario && el("label", {}, "Cenário", escolha("v_cen", String(V.cenario), RES.cenarios.map((c, i) => [String(i), c]), (v) => ver({ cenario: +v }))));
}
async function ver(muda) {
  Object.assign(vista, muda);
  if (mudou()) return estado("Os dados mudaram. Simule de novo para trocar a vista.", true);
  try { const r = await api("/api/calcular", { projeto: projeto(), ...vista }); V = r.vista; desenhar(); } catch (e) { estado(e.message, true); }
}
function desenhar() {
  $("#abas").replaceChildren(...ABAS.map((a) => el("button", { role: "tab", "aria-selected": String(a === aba), onclick: () => { aba = a; desenhar(); } }, a)));
  const c = $("#conteudo");
  if (aba === "Siglas") return c.replaceChildren(h("Abreviaturas e siglas"), tab(["Sigla", "Nome", "O que é"], ESQ.siglas), h("Símbolos"), tab(["Símbolo", "Nome", "O que é"], ESQ.simbolos));
  if (!RES) return c.replaceChildren(el("p", { class: "dica" }, "Preencha os dados e clique em Simular."));
  const corpo = {
    "Cenários": () => [seletores(false), V.conclusao.map(t), RES.avisos.map((a) => el("p", { class: "aviso" }, a)),
      tab(["Cenário", "FS com as médias", "FS médio", "Quantil de 5%", "Quantil de 95%", "Chance de FS menor que o mínimo", "Probabilidade de falha (pf)", "Índice de confiabilidade (β)", "Alvo"], V.comparacao),
      el("p", { class: "dica" }, `FS é o fator de segurança. FS mínimo: ${V.min}.`), figura("acumuladas"), figura("betas"),
      RES.mudancas.length ? [h("O que muda em cada cenário"), tab(["Cenário", "Mudança em relação ao caso base"], RES.mudancas)] : null],
    "Distribuição": () => [seletores(true), el("div", { class: "numeros" }, V.numeros.map(([v, x]) => el("div", {}, el("b", {}, v), el("span", {}, x)))),
      el("p", { class: V.atende ? "ok" : "nok" }, V.atende ? "Atende ao alvo de confiabilidade." : "Não atende ao alvo de confiabilidade."),
      el("p", { class: V.norma_ok ? "ok" : "nok" }, V.norma_ok ? "O FS com os valores médios atende ao mínimo." : "O FS com os valores médios fica abaixo do mínimo."), figura("histograma"), figura("acumulada"),
      h("Estatísticas"), tab(["Grandeza", "Valor"], V.estatisticas), V.todas.length > 1 ? [h("Todas as verificações deste cenário"), tab(["Verificação", "FS com as médias", "FS médio", "Probabilidade de falha (pf)", "Índice de confiabilidade (β)", "Chance de FS menor que o mínimo"], V.todas)] : null],
    "Sensibilidade": () => [seletores(true), V.investigar && t(V.investigar), figura("tornado"), figura("postos"), tab(["Entrada", "FS no quantil de 10%", "FS no quantil de 90%", "Variação do FS", "Correlação de postos"], V.sensibilidade)],
    "Convergência": () => [seletores(true), tab(["Grandeza", "Valor"], V.estatisticas.slice(5)), figura("convergencia") || t("Nenhuma falha apareceu na simulação direta, e por isso não há curva. A probabilidade de falha (pf) veio da amostragem por importância, que concentra os sorteios perto da falha.")],
    "Memória e exportação": () => [t("A memória de cálculo sai em PDF, Word e HTML, no padrão da Associação Brasileira de Normas Técnicas (ABNT). O caso base é calculado passo a passo e os cenários são comparados."), seletores(false),
      el("button", { onclick: (e) => exportar(e, "memoria") }, "Gerar memória de cálculo"),
      links?.pdf ? [el("p", { class: "links" }, [["pdf", "Abrir PDF"], ["docx", "Baixar Word"], ["html", "Abrir HTML"]].map(([f, n]) => el("a", { href: links[f], target: "_blank" }, n))), el("p", { class: "dica" }, "Ao abrir o Word, aceite atualizar os campos para montar o sumário.")] : null,
      el("hr"), t("As amostras são os valores sorteados e o fator de segurança (FS) de cada simulação, em tabelas que o Excel abre. A configuração repete a análise: use Abrir projeto."),
      el("button", { onclick: (e) => exportar(e, "dados") }, "Exportar amostras, resumo e configuração"),
      links?.resumo ? [el("p", { class: "links" }, el("a", { href: links.resumo }, "Resumo (CSV)"), el("a", { href: links.configuracao }, "Configuração (JSON)")),
        el("p", { class: "links" }, links.amostras.map(([n, u]) => el("a", { href: u, style: "margin-bottom:8px" }, `${n} (CSV)`))),
        links.amostras.some(([, , a, b]) => a < b) ? el("p", { class: "dica" }, "Cada arquivo traz até 100 mil simulações. O resumo usa todas.") : null] : null],
  }[aba]();
  c.replaceChildren(...corpo.flat(Infinity).filter(Boolean));
}
async function exportar(e, tipo) {
  if (mudou()) return estado("Os dados mudaram. Simule antes de exportar.", true);
  e.target.disabled = true; e.target.textContent = "Gerando...";
  try { links = { ...links, ...await api("/api/exportar", { projeto: projeto(), tipo, ...vista }) }; estado("Arquivos gerados na pasta resultados."); } catch (x) { estado(x.message, true); }
  desenhar();
}
async function calcular() {
  const b = $("#bt-calcular"), n = ++pedidoAtual;
  b.disabled = true; estado("Simulando...");
  try {
    if (propria()) { const antes = JSON.stringify(P.variaveis || Object.keys(P.entradas)); await lerFormula(); if (antes !== JSON.stringify(P.variaveis)) formulario(); }
    const p = projeto(), pedido = JSON.stringify(p), r = await api("/api/calcular", { projeto: p, ...vista });
    if (n !== pedidoAtual) return;
    RES = r; V = r.vista; vista = { verificacao: V.verif, cenario: V.cenario }; calculada = pedido; links = null; estado("Resultado atualizado."); marcar(); desenhar();
  } catch (e) {
    if (n !== pedidoAtual) return;
    RES = V = null; estado("Não foi possível simular."); if (aba === "Siglas") aba = "Cenários";
    desenhar(); $("#conteudo").replaceChildren(el("div", { class: "erro-caixa", role: "alert" }, e.message));
  } finally { if (n === pedidoAtual) b.disabled = false; }
}
function abrir(p) { P = { ...structuredClone(ESQ.padrao), ...structuredClone(p) }; vista = { verificacao: null, cenario: 0 }; formulario(); calcular(); }

$("#bt-calcular").onclick = calcular;
$("#bt-abrir").onclick = () => $("#arq").click();
$("#arq").onchange = async (e) => { const f = e.target.files[0]; e.target.value = ""; if (!f) return;
  try { const p = JSON.parse(await f.text()); if (!p || !p.entradas || !ESQ.modelos.some((m) => m.chave === p.modelo)) throw 0; abrir(p); } catch { estado("Este arquivo não é um projeto deste app.", true); } };
$("#bt-salvar").onclick = () => baixar((P.obra || "projeto").replace(/[^\p{L}\p{N}]+/gu, "_") + ".json", JSON.stringify(projeto(), null, 1));
$("#dados-cancelar").onclick = () => $("#dados").close();
$("#dados-ok").onclick = async () => {
  try { const r = await api("/api/dados", { valores: $("#dados-texto").value }); P.entradas[alvoDados.chave] = { tipo: r.tipo, media: r.media, cv: r.cv }; $("#dados").close(); marcar(); formulario(); estado(`${alvoDados.nome}: média ${br(r.media)}, CV ${br(r.cv)}, ${r.n} valores. ${r.obs}`); }
  catch (e) { $("#dados-erro").textContent = e.message; }
};
(async () => { try { ESQ = await api("/api/esquema"); abrir(ESQ.modelos[0].exemplo); } catch (e) { estado(e.message, true); } })();
