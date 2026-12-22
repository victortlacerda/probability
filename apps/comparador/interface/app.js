// Interface do comparador: problema, variáveis, correlação, comparação, animação do ponto de projeto e exportação.
"use strict";
let ESQ, P, R = null, PL = null, aba = "Comparação", calculada = "", links = null, pedidoAtual = 0, quadro = 0, relogio = null;
const $ = (s) => document.querySelector(s);
const por = (e, attrs, filhos) => {
  for (const [k, v] of Object.entries(attrs)) {
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v === true) e.setAttribute(k, ""); else if (v !== false && v != null) e.setAttribute(k, v);
  }
  e.append(...filhos.flat(Infinity).filter((f) => f != null && f !== false && f !== ""));
  return e;
};
const el = (tag, attrs = {}, ...filhos) => por(document.createElement(tag), attrs, filhos);
const sv = (tag, attrs = {}, ...filhos) => por(document.createElementNS("http://www.w3.org/2000/svg", tag), attrs, filhos);
async function api(url, corpo) {
  let r;
  try {
    r = await fetch(url, corpo === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) });
  } catch { throw new Error("O programa não respondeu. Confira se a janela preta continua aberta."); }
  const d = await r.json();
  if (d?.erro) throw new Error(d.erro);
  return d;
}
const br = (v) => typeof v === "number" ? String(v).replace(".", ",") : String(v ?? "");
const nf = (v, c) => (Math.abs(v) < .5 * 10 ** -c ? 0 : v).toLocaleString("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c });
const opcoes = (ops) => ops.map(([v, t]) => el("option", { value: v }, t));
const escolha = (id, valor, ops, muda, extra = {}) => { const s = el("select", { id, onchange: () => muda(s.value), ...extra }, opcoes(ops)); s.value = valor; return s; };

// ------------------------------------------------------------------ problema atual
const propria = () => P.modelo === ESQ.propria.chave;
const modelo = () => propria() ? ESQ.propria : ESQ.modelos.find((m) => m.chave === P.modelo);
const rotulo = (e) => e.nome === e.simbolo ? e.nome : `${e.nome} (${e.simbolo})`;
function entradas() {
  if (propria()) return (P.variaveis || Object.keys(P.entradas)).map((k) => ({ chave: k, simbolo: k, nome: P.rotulos[k]?.nome || k, unidade: P.rotulos[k]?.unidade || "", grupo: "", ajuda: "", faixa: "", sugestao: null }));
  return modelo().entradas.filter((e) => !e.quando || e.quando[1].includes(P.opcoes[e.quando[0]]));
}
const disp = (d) => d.modo === "desvio" ? d.desvio : d.cv;
const aleatorias = () => entradas().filter((e) => { const d = P.entradas[e.chave]; return d && d.tipo !== "fixo" && String(disp(d)).replace(",", ".") > 0; });
const projeto = () => { const { variaveis, ...p } = P; return p; };

// ------------------------------------------------------------------ formulário
const abertos = new Set(["Problema", "Variáveis"]);
function grupo(nome, ...corpo) {
  const d = el("details", { class: "grupo", open: abertos.has(nome) }, el("summary", {}, nome), el("div", { class: "corpo" }, corpo));
  d.addEventListener("toggle", () => abertos[d.open ? "add" : "delete"](nome));
  return d;
}
const campo = (id, rot, controle, un = "", ajuda = "", largo = false) =>
  el("div", { class: "campo" + (largo ? " largo" : "") }, el("label", { for: id }, rot), controle, el("span", { class: "un" }, un), ajuda && el("div", { class: "ajuda" }, ajuda));
const texto = (k, rot, largo, un, ajuda) => campo("f_" + k, rot, el("input", { id: "f_" + k, value: br(P[k]), oninput: (e) => { P[k] = e.target.value; marcar(); } }), un, ajuda, largo);

function gProblema() {
  const atual = P.exemplo && propria() ? "curso:" + P.exemplo : P.modelo;
  const lista = [["Exemplos do curso", ESQ.exemplos.map((x) => ["curso:" + x.chave, x.nome, x])], ["Modelos da Fase 4", ESQ.modelos.map((x) => [x.chave, x.nome, x])], ["Livre", [[ESQ.propria.chave, ESQ.propria.nome, ESQ.propria]]]];
  const s = el("select", { id: "f_modelo", onchange: () => {
    const novo = structuredClone(lista.flatMap((x) => x[1]).find((x) => x[0] === s.value)[2].projeto);
    for (const k of ["empresa", "autor", "local", "tolerancia", "tempo", "algoritmo"]) novo[k] = P[k];
    abrir(novo);
  } }, lista.map(([g, itens]) => el("optgroup", { label: g }, opcoes(itens))));
  s.value = atual;
  const m = lista.flatMap((x) => x[1]).find((x) => x[0] === atual)[2];
  const itens = [campo("f_modelo", "O que analisar", s, "", m.descricao + " Ao trocar, entram os valores do exemplo.", true)];
  if (!propria() && m.verificacoes.length > 1) itens.push(campo("f_verif", "Verificação", escolha("f_verif", P.verificacao || m.verificacoes.at(-1), m.verificacoes.map((v) => [v, v]), (v) => { P.verificacao = v; marcar(); }), "", "", true));
  if (!propria()) for (const o of m.opcoes) itens.push(campo("o_" + o.chave, o.nome, escolha("o_" + o.chave, P.opcoes[o.chave], o.valores.map((v) => [v, v]), (v) => { P.opcoes[o.chave] = v; marcar(); formulario(); document.getElementById("o_" + o.chave).focus(); }), "", o.ajuda, true));
  if (propria()) {
    const err = el("p", { class: "nok" }), t = el("textarea", { id: "f_formula", rows: 6, spellcheck: "false", oninput: () => { P.formula = t.value; marcar(); } });
    t.value = P.formula;
    itens.push(campo("f_tipo", "O que a fórmula calcula", escolha("f_tipo", P.tipo_g, Object.entries(ESQ.formatos), (v) => { P.tipo_g = v; marcar(); }), "", "", true),
      el("div", { style: "padding:8px 0" }, el("label", { for: "f_formula", style: "font-weight:500" }, "Função de desempenho"), t,
        el("p", { class: "dica" }, `Uma conta por linha; a última dá o resultado. Use ponto decimal, ^ para potência e estas funções: ${ESQ.funcoes.join(", ")}. As funções sen, cos e tan recebem radianos; escreva tan(rad(phi)) para ângulo em graus.`), err,
        el("button", { class: "sec peq", onclick: async () => { try { await lerFormula(); formulario(); } catch (e) { err.textContent = e.message; } } }, "Reconhecer variáveis")));
  }
  return grupo("Problema", itens);
}
async function lerFormula() {
  const { variaveis } = await api("/api/formula", { formula: P.formula });
  P.variaveis = variaveis;
  for (const v of variaveis) P.entradas[v] ??= { tipo: "fixo", media: 1, cv: 0 };
  for (const v of Object.keys(P.entradas)) if (!variaveis.includes(v)) { delete P.entradas[v]; delete P.rotulos[v]; delete P.nominais[v]; }
  P.correlacao = P.correlacao.filter(([a, b]) => variaveis.includes(a) && variaveis.includes(b));
}

const GRUPOS = { solo: "Solo", "água": "Água", carga: "Cargas", "método": "Método de cálculo", geometria: "Geometria" };
function linhaVariavel(d, nome, rot, apoio, refaz) {
  const inp = (k, r) => el("input", { value: br(d[k]), "aria-label": `${r} de ${rot}`, inputmode: "decimal", oninput: (x) => { d[k] = x.target.value; marcar(); }, onchange: () => { if (k !== "media") correlacao(); } });
  const modo = d.modo === "desvio" ? "desvio" : "cv";
  return el("tr", {}, el("td", { class: "nome" }, nome),
    el("td", {}, escolha(null, d.tipo, Object.entries(ESQ.tipos), (v) => { d.tipo = v; if (v !== "fixo" && !(String(disp(d)).replace(",", ".") > 0)) { d.modo = "cv"; d.cv = apoio?.sugestao ?? .1; } marcar(); refaz(); }, { "aria-label": `Distribuição de ${rot}` })),
    el("td", {}, inp("media", "Média ou valor")),
    el("td", {}, d.tipo === "fixo" ? el("span", { class: "dica" }, "–") : el("div", { class: "dispersao" }, inp(modo, modo === "cv" ? "Coeficiente de variação" : "Desvio padrão"),
      escolha(null, modo, [["cv", "CV"], ["desvio", "Desvio padrão"]], (v) => {
        const m = +String(d.media).replace(",", "."), x = +String(disp(d)).replace(",", ".");
        if (m && isFinite(x)) { if (v === "desvio") d.desvio = +(x * Math.abs(m)).toPrecision(6); else d.cv = +(x / Math.abs(m)).toPrecision(6); }
        d.modo = v; marcar(); refaz();
      }, { "aria-label": `Como informar a dispersão de ${rot}` })),
      apoio?.faixa ? el("div", { class: "sub-linha" }, el("button", { class: "sec peq", title: apoio.faixa, onclick: () => { if (d.tipo === "fixo") d.tipo = "lognormal"; d.modo = "cv"; d.cv = apoio.sugestao; marcar(); refaz(); } }, `Usar CV ${br(apoio.sugestao)}`)) : null));
}
const CAB_VAR = ["Entrada", "Comportamento", "Média ou valor", "Dispersão"];
function gVariaveis() {
  const corpo = el("tbody"), todas = entradas();
  const linha = (e) => {
    const nome = propria()
      ? [el("b", {}, e.simbolo), el("input", { value: P.rotulos[e.chave]?.nome || "", placeholder: "nome", "aria-label": `Nome de ${e.chave}`, oninput: (x) => { (P.rotulos[e.chave] ??= {}).nome = x.target.value; marcar(); } }),
        el("input", { value: P.rotulos[e.chave]?.unidade || "", placeholder: "unidade", "aria-label": `Unidade de ${e.chave}`, oninput: (x) => { (P.rotulos[e.chave] ??= {}).unidade = x.target.value; marcar(); } })]
      : [el("b", {}, rotulo(e)), el("span", {}, [e.unidade, e.ajuda].filter(Boolean).join(". "))];
    return linhaVariavel(P.entradas[e.chave] ??= { tipo: "fixo", media: 1, cv: 0 }, nome, e.nome, e, formulario);
  };
  if (propria()) corpo.append(...todas.map(linha));
  else for (const [g, n] of Object.entries(GRUPOS)) { const l = todas.filter((e) => e.grupo === g); if (l.length) corpo.append(el("tr", { class: "grupo-var" }, el("td", { colspan: 4 }, n)), ...l.map(linha)); }
  const arq = el("input", { type: "file", accept: ".csv,.txt", hidden: true, onchange: async () => {
    if (!arq.files[0]) return;
    try {
      const r = (await api("/api/importar", { conteudo: await arq.files[0].text() })).entradas;
      let n = 0; for (const [k, v] of Object.entries(r)) { const c = todas.find((e) => e.chave === k || e.simbolo === k); if (c) { P.entradas[c.chave] = v; n++; } }
      P.ficticio = false; marcar(); formulario(); estado(n ? `${n} de ${Object.keys(r).length} variáveis importadas.` : "Nenhuma variável do arquivo existe neste problema. Use os símbolos da tela.", !n);
    } catch (e) { estado(e.message, true); }
  } });
  return grupo("Variáveis", el("p", { class: "texto-grupo" }, "Valor fixo é certo. As outras opções são distribuições. A dispersão pode ser o coeficiente de variação (CV), que é o desvio padrão dividido pela média, ou o próprio desvio padrão."),
    el("div", { class: "rol" }, el("table", { class: "tab vars" }, el("thead", {}, el("tr", {}, CAB_VAR.map((t) => el("th", {}, t)))), corpo)),
    el("div", { class: "barra-tab" }, arq, el("button", { class: "sec peq", title: "Colunas: variavel; media; cv; distribuicao", onclick: () => arq.click() }, "Importar variáveis (CSV)")));
}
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
function formulario() {
  const y = scrollY;
  const demo = el("tbody", {}, linhaVariavel(P.demo.R, [el("b", {}, "Resistência (R)")], "resistência da demonstração", null, formulario), linhaVariavel(P.demo.S, [el("b", {}, "Solicitação (S)")], "solicitação da demonstração", null, formulario));
  $("#formulario").replaceChildren(gProblema(), gVariaveis(),
    grupo("Correlação entre variáveis", el("p", { class: "texto-grupo" }, "De -1 a 1. Zero significa que uma variável não diz nada sobre a outra. " + ESQ.correlacao + "."), el("div", { id: "correlacao" })),
    grupo("Valores nominais (fatores parciais)", el("p", { class: "texto-grupo" }, "Valor característico ou nominal que o projeto usaria em cada variável. Em branco, vale a média."),
      aleatorias().map((e) => campo("n_" + e.chave, rotulo(e), el("input", { id: "n_" + e.chave, value: br(P.nominais[e.chave] ?? ""), placeholder: "média: " + br(P.entradas[e.chave].media), oninput: (x) => { P.nominais[e.chave] = x.target.value; marcar(); } }), e.unidade))),
    grupo("Demonstração R e S (invariância)", el("p", { class: "texto-grupo" }, "Resistência e solicitação usadas na aba Invariância. Os valores de partida são os do curso, seção 5.1."),
      el("div", { class: "rol" }, el("table", { class: "tab vars" }, el("thead", {}, el("tr", {}, CAB_VAR.map((t) => el("th", {}, t)))), demo))),
    grupo("Critérios", texto("tolerancia", "Diferença aceita no índice de confiabilidade (β)", false, "", "Até esta diferença para a referência, o método é chamado de suficiente. É uma escolha sua, não um valor de norma."),
      texto("tempo", "Tempo de cada avaliação da função", false, "minutos", "Para estimar o custo se cada conta fosse uma rodada do Slide ou do PLAXIS. Aqui a fórmula leva milésimos de segundo."),
      campo("f_alg", "Algoritmo do ponto de projeto", escolha("f_alg", P.algoritmo, Object.entries(ESQ.algoritmos), (v) => { P.algoritmo = v; marcar(); }), "", "Se o clássico não convergir, o programa passa para o melhorado e avisa.", true),
      texto("cv_ref", "Precisão da referência", false, "", "Coeficiente de variação (CV) da probabilidade de falha (pf) na simulação. O valor 0,02 é um erro padrão de 2%."),
      texto("n_max", "Máximo de simulações", false, "", "Se não bastar, a referência passa para a amostragem por importância, que concentra os sorteios perto da falha."),
      texto("semente", "Semente", false, "", "Número que inicia os sorteios. O mesmo número repete exatamente a mesma análise.")),
    grupo("Projeto", texto("obra", "Título ou obra", true), texto("empresa", "Empresa", true), texto("autor", "Responsável técnico", true), texto("local", "Cidade", true),
      campo("f_ficticio", "Dados fictícios", el("input", { id: "f_ficticio", type: "checkbox", checked: P.ficticio, onchange: (e) => { P.ficticio = e.target.checked; marcar(); } }), "", "Marcado, a memória avisa que os dados são só para demonstração.")));
  correlacao();
  scrollTo(0, y);
}
function baixar(nome, txt) { const a = el("a", { href: URL.createObjectURL(new Blob([txt])), download: nome }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); }
function estado(t, erro) { const s = $("#estado"); s.textContent = t; s.className = erro ? "nok" : "dica"; }
const mudou = () => JSON.stringify(projeto()) !== calculada;
function marcar() { if (R && mudou()) estado("Os dados mudaram. Compare de novo."); }

// ------------------------------------------------------------------ animação do ponto de projeto
const COR = { azul: "#1566d1", laranja: "#c8650a", tinta: "#1f2937", cinza: "#9ca3af" };
function desenharPlano() {
  const q = PL.quadros[quadro], L = PL.alcance, T = 560, M = 46, e = (T - M - 12) / (2 * L), X = (v) => M + (v + L) * e, Y = (v) => 12 + (L - v) * e;
  const pts = (p) => p.map(([a, b]) => `${X(a).toFixed(1)},${Y(b).toFixed(1)}`).join(" "), g = sv("g", { "clip-path": "url(#janela)" }), fim = q.fase === "fim";
  g.append(sv("path", { d: PL.areas.map((a) => a.map((r) => "M" + pts(r) + "Z").join("")).join(""), fill: COR.laranja, "fill-opacity": .16, "fill-rule": "evenodd" }));
  for (let r = 1; r <= L * 1.42; r++) g.append(sv("circle", { cx: X(0), cy: Y(0), r: r * e, fill: "none", stroke: COR.cinza, "stroke-width": .7, opacity: .7 }));
  g.append(sv("path", { d: `M${X(-L)},${Y(0)}H${X(L)}M${X(0)},${Y(-L)}V${Y(L)}`, stroke: COR.cinza }));
  PL.linhas.forEach((l) => g.append(sv("polyline", { points: pts(l), fill: "none", stroke: COR.laranja, "stroke-width": 3 })));
  if (!PL.corte && !fim) {
    const p = PL.trilha[q.fase === "reta" ? q.k : q.k - 1], [a, b] = p.grad, n = a * a + b * b;
    if (n > 0) {
      const s = (a * p.u[0] + b * p.u[1] - p.G) / n, m = 4 * L / Math.sqrt(n), x = a * s, y = b * s;
      if (Math.hypot(x, y) < 20 * L) {
        g.append(sv("line", { x1: X(x - b * m), y1: Y(y + a * m), x2: X(x + b * m), y2: Y(y - a * m), stroke: COR.tinta, "stroke-width": 1.8, "stroke-dasharray": "8 5" }));
        if (q.fase === "passo") g.append(sv("line", { x1: X(0), y1: Y(0), x2: X(x), y2: Y(y), stroke: COR.tinta, "stroke-width": 1, "stroke-dasharray": "2 4" }));
      }
    }
  }
  const c = PL.trilha.slice(0, q.k + 1).map((t) => t.u);
  g.append(sv("polyline", { points: pts(c), fill: "none", stroke: COR.azul, "stroke-width": 1.8, opacity: .8 }), ...c.map(([a, b]) => sv("circle", { cx: X(a), cy: Y(b), r: 4, fill: COR.azul })));
  if (fim) {
    const [a, b] = PL.estrela, d = Math.hypot(a, b) || 1, sx = a >= 0 ? 1 : -1;
    g.append(sv("circle", { cx: X(0), cy: Y(0), r: PL.raio * e, fill: "none", stroke: COR.azul, "stroke-width": 1.8, "stroke-dasharray": "7 5" }),
      sv("line", { x1: X(0), y1: Y(0), x2: X(a), y2: Y(b), stroke: COR.tinta, "stroke-width": 2.6 }), sv("circle", { cx: X(a), cy: Y(b), r: 8, fill: COR.azul, stroke: "#fff", "stroke-width": 2 }));
    const t = PL.corte ? `distância no corte = ${nf(PL.raio, 3)}` : `β = ${nf(PL.raio, 3)}`;
    const nx = -b / d, ny = a / d, up = ny >= 0 ? 1 : -1;
    g.append(sv("text", { x: X(a / 2) + 14 * nx * up, y: Y(b / 2) - 16 * ny * up, "text-anchor": Math.abs(ny) > .5 ? "middle" : nx * up > 0 ? "start" : "end", "font-size": 16, "font-weight": 700, fill: COR.tinta, stroke: "#fff", "stroke-width": 5, "paint-order": "stroke", "dominant-baseline": "middle" }, t));
  } else { const [a, b] = c.at(-1); g.append(sv("circle", { cx: X(a), cy: Y(b), r: 8, fill: COR.azul, stroke: "#fff", "stroke-width": 2 })); }
  const passo = L > 12 ? 4 : L > 6 ? 2 : 1, marcas = []; for (let v = -Math.floor(L / passo) * passo; v <= L; v += passo) marcas.push(v);
  const eixo = (i) => PL.residuo[i] ? `u de ${PL.simbolos[i]}, sem a parte explicada pela correlação` : `u de ${PL.simbolos[i]} (normal padrão)`;
  const s = sv("svg", { id: "plano", viewBox: `0 0 ${T} ${T + 6}`, role: "img", "aria-label": q.texto }, sv("defs", {}, sv("clipPath", { id: "janela" }, sv("rect", { x: X(-L), y: Y(L), width: 2 * L * e, height: 2 * L * e }))),
    sv("rect", { x: X(-L), y: Y(L), width: 2 * L * e, height: 2 * L * e, fill: "#fff", stroke: "#d5dce6" }), g,
    marcas.map((v) => [sv("text", { x: X(v), y: Y(-L) + 15, "text-anchor": "middle", "font-size": 11.5, fill: "#5b6573" }, String(v)), sv("text", { x: M - 6, y: Y(v) + 4, "text-anchor": "end", "font-size": 11.5, fill: "#5b6573" }, String(v))]),
    sv("text", { x: X(0), y: T + 1, "text-anchor": "middle", "font-size": 13, fill: COR.tinta }, eixo(0)), sv("text", { transform: `translate(13 ${Y(0)}) rotate(-90)`, "text-anchor": "middle", "font-size": 13, fill: COR.tinta }, eixo(1)));
  $("#palco").replaceChildren(s); $("#legenda-quadro").textContent = q.texto; $("#quadro").value = quadro; $("#conta-quadro").textContent = `${quadro + 1} de ${PL.quadros.length}`;
}
function parar() { clearInterval(relogio); relogio = null; const b = $("#tocar"); if (b) b.textContent = "Tocar"; }
function ir(k) { quadro = Math.max(0, Math.min(PL.quadros.length - 1, k)); desenharPlano(); }
function tocar() {
  if (relogio) return parar();
  if (quadro >= PL.quadros.length - 1) ir(0);
  $("#tocar").textContent = "Pausar";
  relogio = setInterval(() => { if (!$("#palco") || quadro >= PL.quadros.length - 1) return parar(); ir(quadro + 1); }, 1900);
}
function painelPlano() {
  if (!PL) return t(R.variaveis.length < 2 ? "Com uma só variável aleatória, não há plano a desenhar. O ponto de projeto está na tabela." : "O ponto de projeto não foi encontrado, e não há animação.");
  const troca = (i, v) => { const par = [...PL.par]; if (par[1 - i] === v) par[1 - i] = par[i]; par[i] = v; plano(par); };
  return [PL.corte && [t("Há mais de duas variáveis. A figura é um corte que passa pelo ponto de projeto, com as outras variáveis fixas nele. Os pontos das iterações são projeções nesse corte."),
      el("div", { class: "vista" }, ["Eixo horizontal", "Eixo vertical"].map((n, i) => el("label", {}, n, escolha("par" + i, PL.par[i], R.variaveis, (v) => troca(i, v)))))],
    el("div", { id: "palco" }), el("div", { class: "chaves" }, el("span", {}, el("i", { style: `border-color:${COR.laranja}` }), "Superfície de falha; a área sombreada é falha"), !PL.corte && el("span", {}, el("i", { style: "border-top:2px dashed #1f2937" }), "Reta no ponto da iteração"), el("span", {}, el("i", { style: `border-color:${COR.azul}` }), "Iterações")),
    el("div", { class: "tocador" }, el("button", { id: "tocar", onclick: tocar }, "Tocar"), el("button", { class: "sec peq", onclick: () => { parar(); ir(quadro - 1); } }, "Anterior"), el("button", { class: "sec peq", onclick: () => { parar(); ir(quadro + 1); } }, "Próximo"),
      el("input", { id: "quadro", type: "range", min: 0, max: PL.quadros.length - 1, "aria-label": "Quadro da animação", oninput: (e) => { parar(); ir(+e.target.value); } }), el("span", { id: "conta-quadro", class: "dica" })),
    el("p", { id: "legenda-quadro" }),
    el("div", { class: "botoes", style: "justify-content:center" }, el("button", { class: "sec", onclick: (e) => exportar(e, "animacao") }, "Gerar animação (GIF)"), links?.gif && el("span", { class: "links" }, el("a", { href: links.gif, target: "_blank" }, "Abrir GIF")))];
}
async function plano(par) {
  if (mudou()) return estado("Os dados mudaram. Compare de novo para trocar os eixos.", true);
  try { PL = await api("/api/plano", { projeto: projeto(), a: par[0], b: par[1] }); quadro = PL.quadros.length - 1; if (links) delete links.gif; desenhar(); } catch (e) { estado(e.message, true); }
}

// ------------------------------------------------------------------ resultados
const ABAS = ["Comparação", "Ponto de projeto", "Sensibilidade", "Invariância", "Fatores parciais", "Memória e exportação", "Siglas"];
const CEL = { Suficiente: "ok-cel", Insuficiente: "nok-cel" };
const tab = (cab, linhas) => el("div", { class: "rol" }, el("table", { class: "tab" }, el("tr", {}, cab.map((c) => el("th", {}, c))), linhas.map((l) => el("tr", {}, l.map((c) => el("td", { class: CEL[c] }, String(c)))))));
const LEG = { comparacao: "À esquerda, o índice de confiabilidade (β) de cada método; a faixa azul é a diferença aceita. À direita, o custo; o traço vertical marca o mínimo de simulações para um erro padrão de 10% na probabilidade de falha (pf).",
  convergencia: "Distância da origem a cada ponto visitado pelo algoritmo.", pesos: "Parcela da incerteza que vem de cada variável.", invariancia: "Índice de confiabilidade (β) da mesma falha escrita de três modos. A linha tracejada é o valor exato.",
  formas: "O mesmo teste no seu problema. A linha tracejada é a referência." };
const figura = (k) => { if (!R.figuras[k]) return null; const e = el("figure"); e.innerHTML = R.figuras[k]; e.firstChild.setAttribute("role", "img"); e.firstChild.setAttribute("aria-label", LEG[k]); e.append(el("figcaption", {}, LEG[k])); return e; };
const t = (s) => el("p", {}, s), h = (s) => el("h3", {}, s);
const FORMAS = ["Forma da função", "Primeira ordem pela média (FOSM)", "Estimativas pontuais (PEM)", "Avançado de primeira ordem (FORM)"];
const CORPO = {
  "Comparação": () => [R.conclusao.map(t), R.avisos.map((a) => el("p", { class: "aviso" }, a)),
    tab(["Método", "Índice de confiabilidade (β)", "Probabilidade de falha (pf)", "Erro no β", "Erro na pf", "Avaliações da função", `Tempo, a ${br(P.tempo)} min cada`, "Situação"], R.tabela), R.observacoes.map((x) => el("p", { class: "dica" }, x)),
    figura("comparacao"), R.curso && [h("Conferência com o curso"), tab(["Método", "β do slide", "β conferido na Fase 0", "β deste app"], R.curso.linhas), R.curso.nota && t(R.curso.nota)],
    R.parcelas.length ? [h("De onde vem o erro do FOSM"), tab(["Origem", "Efeito no índice de confiabilidade (β)"], R.parcelas), el("p", { class: "dica" }, "Para separar as parcelas, o FORM é repetido com todas as variáveis normais, de mesma média e mesmo desvio padrão.")] : null,
    h("Referência"), tab(["Grandeza", "Valor"], R.referencia)],
  "Ponto de projeto": () => [painelPlano(), R.ponto.length ? [h("Ponto de projeto"), tab(["Variável", "Média", "Valor no ponto de projeto", "Coordenada u", "Unidade"], R.ponto), h("Iterações do algoritmo"), tab(R.iteracoes.cab, R.iteracoes.linhas), figura("convergencia")] : null],
  "Sensibilidade": () => R.sensibilidade.length ? [t("Cada variável responde por uma parte da incerteza, e as partes somam 100%. Reduzir a dispersão da primeira da lista é o que mais aumenta a confiabilidade."), figura("pesos"),
    tab(["Variável", "Papel", "α²", ...(R.correlacionado ? ["γ²"] : []), "Parcela pelo FOSM"], R.sensibilidade),
    R.correlacionado && el("p", { class: "dica" }, "Com variáveis correlacionadas, α² depende da ordem delas. Use γ², que não tem esse problema. No FOSM, a parcela pode ficar negativa ou passar de 100%.")] : t("O ponto de projeto não foi encontrado, e não há fatores de sensibilidade."),
  "Invariância": () => [t("Falhar quando R - S é negativo é o mesmo que falhar quando R/S - 1 é negativo. Um método coerente dá o mesmo índice de confiabilidade (β) nos dois casos."), h("Demonstração com R e S"), t(R.demo_texto), figura("invariancia"),
    tab(FORMAS, R.demo), el("p", { class: "dica" }, `Valor exato, por integração numérica: ${R.demo_exato}. Mude R e S no grupo Demonstração R e S.`),
    R.formas ? [h("No seu problema"), t(R.formas_texto), figura("formas"), tab(FORMAS, R.formas)] : el("p", { class: "dica" }, "O teste no seu problema aparece quando a função é um fator de segurança (FS).")],
  "Fatores parciais": () => [t("O fator parcial é o valor da variável no ponto de projeto dividido pelo valor nominal. É a base para calibrar fatores de norma, na Fase 8."),
    R.fatores.length ? tab(["Variável", "Papel", "Valor nominal", "Valor no ponto de projeto", "Fator que multiplica o nominal", "Fator que divide a resistência"], R.fatores) : null, R.fatores_nota.map(t)],
  "Memória e exportação": () => [t("A memória de cálculo sai em PDF, Word e HTML, no padrão da Associação Brasileira de Normas Técnicas (ABNT), com os quatro métodos resolvidos passo a passo."),
    el("button", { onclick: (e) => exportar(e, "memoria") }, "Gerar memória de cálculo"),
    links?.pdf ? [el("p", { class: "links" }, [["pdf", "Abrir PDF"], ["docx", "Baixar Word"], ["html", "Abrir HTML"]].map(([f, n]) => el("a", { href: links[f], target: "_blank" }, n))), el("p", { class: "dica" }, "Ao abrir o Word, aceite atualizar os campos para montar o sumário.")] : null,
    el("hr"), t("Os resultados saem em uma tabela que o Excel abre. A configuração repete a análise: use Abrir projeto. A animação fica na aba Ponto de projeto."), el("button", { onclick: (e) => exportar(e, "dados") }, "Exportar resultados e configuração"),
    links?.csv ? el("p", { class: "links" }, el("a", { href: links.csv }, "Resultados (CSV)"), el("a", { href: links.configuracao }, "Configuração (JSON)")) : null],
};
function desenhar() {
  parar();
  $("#abas").replaceChildren(...ABAS.map((a) => el("button", { role: "tab", "aria-selected": String(a === aba), onclick: () => { aba = a; desenhar(); } }, a)));
  const c = $("#conteudo");
  if (aba === "Siglas") return c.replaceChildren(h("Abreviaturas e siglas"), tab(["Sigla", "Nome", "O que é"], ESQ.siglas), h("Símbolos"), tab(["Símbolo", "Nome", "O que é"], ESQ.simbolos));
  if (!R) return c.replaceChildren(el("p", { class: "dica" }, "Preencha os dados e clique em Comparar."));
  c.replaceChildren(...[CORPO[aba]()].flat(Infinity).filter(Boolean));
  if (aba === "Ponto de projeto" && PL) desenharPlano();
}
async function exportar(e, tipo) {
  if (mudou()) return estado("Os dados mudaram. Compare antes de exportar.", true);
  e.target.disabled = true; e.target.textContent = "Gerando...";
  try { links = { ...links, ...await api("/api/exportar", { projeto: projeto(), tipo, a: PL?.par[0], b: PL?.par[1] }) }; estado("Arquivos gerados na pasta resultados."); } catch (x) { estado(x.message, true); }
  desenhar();
}
async function calcular() {
  const b = $("#bt-calcular"), n = ++pedidoAtual;
  b.disabled = true; estado("Calculando...");
  try {
    if (propria()) { const antes = JSON.stringify(P.variaveis || Object.keys(P.entradas)); await lerFormula(); if (antes !== JSON.stringify(P.variaveis)) formulario(); }
    const p = projeto(), pedido = JSON.stringify(p), r = await api("/api/calcular", { projeto: p });
    if (n !== pedidoAtual) return;
    R = r; PL = r.plano; quadro = 0; calculada = pedido; links = null; estado("Resultado atualizado."); marcar(); desenhar();
  } catch (e) {
    if (n !== pedidoAtual) return;
    R = PL = null; estado("Não foi possível calcular."); if (aba === "Siglas") aba = "Comparação";
    desenhar(); $("#conteudo").replaceChildren(el("div", { class: "erro-caixa", role: "alert" }, e.message));
  } finally { if (n === pedidoAtual) b.disabled = false; }
}
function abrir(p) { P = { ...structuredClone(ESQ.padrao), ...structuredClone(p) }; formulario(); calcular(); }

$("#bt-calcular").onclick = calcular;
$("#bt-abrir").onclick = () => $("#arq").click();
$("#arq").onchange = async (e) => { const f = e.target.files[0]; e.target.value = ""; if (!f) return;
  try { const p = JSON.parse(await f.text()); if (!p || !p.entradas || ![...ESQ.modelos, ESQ.propria].some((m) => m.chave === p.modelo)) throw 0; abrir(p); } catch { estado("Este arquivo não é um projeto deste app nem do app de cenários.", true); } };
$("#bt-salvar").onclick = () => baixar((P.obra || "projeto").replace(/[^\p{L}\p{N}]+/gu, "_") + ".json", JSON.stringify(projeto(), null, 1));
(async () => { try { ESQ = await api("/api/esquema"); abrir(ESQ.exemplos.find((x) => x.chave === ESQ.inicial).projeto); } catch (e) { estado(e.message, true); } })();
