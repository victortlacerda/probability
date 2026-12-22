"""Conta por extenso do fator de segurança (FS) de cada modelo, para a memória de cálculo.

Cada função recebe o documento, os valores das entradas, as opções e os valores intermediários calculados pelo modelo.
"""
from __future__ import annotations

from geotecnia.muros import MODOS
from geotecnia.sapatas import GAMA_W
from geotecnia.tubuloes import FUSTE, METODOS_TUBULAO

from ..comum.formato import num


def t(v, casas=2):
    """Número para dentro da equação; usa mais casas quando o valor é pequeno."""
    v = float(v)
    if v and abs(v) < .1 and casas < 4:
        casas = 4
    return num(v, casas).replace(",", "{,}")


KN, KPA, M = r"\ \mathrm{kN}", r"\ \mathrm{kPa}", r"\ \mathrm{m}"


def _tensao_base(doc, v, d, D, B, Bn):
    zw = v["zw"]
    doc.p("A tensão efetiva na cota da base (q0) é o peso do solo acima dela, descontada a água. O peso específico do solo abaixo da base (γ2) também depende do nível d'água.")
    if zw >= D:
        doc.eq(rf"q_0 = \gamma\, D = {t(v['gama'])} \times {t(D)} = {t(d['q0'])}{KPA}")
    else:
        doc.eq(rf"q_0 = \gamma\, z_w + (\gamma_{{sat}} - \gamma_w)(D - z_w) = {t(v['gama'])} \times {t(zw)} + ({t(v['gama_sat'])} - {t(GAMA_W)}) \times ({t(D)} - {t(zw)}) = {t(d['q0'])}{KPA}")
    if zw >= D + B:
        doc.p(f"O nível d'água está abaixo da zona de ruptura, a mais de uma largura {Bn} sob a base. Vale o peso específico natural: γ2 = {num(d['g2'])} kN/m³.")
    else:
        doc.eq(rf"\gamma_2 = (\gamma_{{sat}} - \gamma_w) + \frac{{z_w - D}}{{{Bn}}}\,[\gamma - (\gamma_{{sat}} - \gamma_w)] = {t(d['g2'])}\ \mathrm{{kN/m^3}}"
               if zw > D else rf"\gamma_2 = \gamma_{{sat}} - \gamma_w = {t(v['gama_sat'])} - {t(GAMA_W)} = {t(d['g2'])}\ \mathrm{{kN/m^3}}")


def _ruptura(doc, v, o, d, D, B, L, Bn, Ln, Dn):
    """Fatores e tensão de ruptura, comum a sapata e tubulão."""
    met = o["metodo"]
    c, f = d["c"], t(d["phi"])
    if o.get("ruptura") == "local":
        doc.p("Na ruptura local, a coesão e a tangente do ângulo de atrito são reduzidas a dois terços:")
        doc.eq(rf"c^* = \frac{{2}}{{3}} \times {t(v['c'])} = {t(c)}{KPA} \qquad \phi^* = \arctan\left(\frac{{2}}{{3}}\tan {t(v['phi'])}^\circ\right) = {f}^\circ")
    doc.p("Os fatores de capacidade de carga dependem só do ângulo de atrito:")
    if met == "Terzaghi":
        doc.eq(rf"N_q = \frac{{e^{{2(3\pi/4 - \phi/2)\tan\phi}}}}{{2\cos^2(45^\circ + \phi/2)}} = {t(d['Nq'])}")
    else:
        doc.eq(rf"N_q = e^{{\pi\tan\phi}}\,\tan^2\left(45^\circ + \frac{{\phi}}{{2}}\right) = e^{{\pi\tan {f}^\circ}}\,\tan^2\left(45^\circ + \frac{{{f}^\circ}}{{2}}\right) = {t(d['Nq'])}")
    doc.eq(rf"N_c = \frac{{N_q - 1}}{{\tan\phi}} = \frac{{{t(d['Nq'])} - 1}}{{\tan {f}^\circ}} = {t(d['Nc'])}")
    doc.eq({"Terzaghi": rf"N_\gamma \approx \frac{{2(N_q+1)\tan\phi}}{{1 + 0{{,}}4\,\mathrm{{sen}}\,4\phi}} = {t(d['Ng'])}", "Meyerhof": rf"N_\gamma = (N_q - 1)\tan(1{{,}}4\phi) = {t(d['Ng'])}",
            "Curso (Brinch Hansen)": rf"N_\gamma = 1{{,}}8\,(N_q - 1)\tan\phi = {t(d['Ng'])}"}.get(met, rf"N_\gamma = 2(N_q + 1)\tan\phi = 2 \times ({t(d['Nq'])} + 1) \times \tan {f}^\circ = {t(d['Ng'])}"))
    s = lambda k: t(d[k], 3)
    if met == "Terzaghi":
        doc.p("Os fatores de forma ajustam a fórmula, deduzida para uma sapata muito comprida:")
        doc.eq(rf"s_c = 1 + 0{{,}}3\,\frac{{B}}{{L}} = {s('sc')} \qquad s_\gamma = 1 - 0{{,}}2\,\frac{{B}}{{L}} = {s('sg')}")
    elif met == "Meyerhof":
        doc.p("Os fatores de forma (s) e de profundidade (d) usam o coeficiente de empuxo passivo Kp. Para ângulo de atrito de até 10 graus, os de índices q e γ valem 1.")
        doc.eq(rf"K_p = \tan^2\left(45^\circ + \frac{{\phi}}{{2}}\right) \qquad s_c = 1 + 0{{,}}2\,K_p\frac{{B}}{{L}} = {s('sc')} \qquad s_q = s_\gamma = 1 + 0{{,}}1\,K_p\frac{{B}}{{L}} = {s('sq')}")
        doc.eq(rf"d_c = 1 + 0{{,}}2\sqrt{{K_p}}\,\frac{{D}}{{B}} = {s('dc')} \qquad d_q = d_\gamma = 1 + 0{{,}}1\sqrt{{K_p}}\,\frac{{D}}{{B}} = {s('dq')}")
    elif met != "Curso (Brinch Hansen)":
        doc.p("Os fatores de forma (s) corrigem a fórmula, deduzida para uma fundação muito comprida. Os de profundidade (d) consideram a resistência do solo acima da base.")
        if Bn == Ln:
            doc.eq(rf"s_c = 1 + \frac{{N_q}}{{N_c}} = {s('sc')} \qquad s_q = 1 + \tan\phi = {s('sq')} \qquad s_\gamma = 1 - 0{{,}}4 = {s('sg')}")
        else:
            doc.eq(rf"s_c = 1 + \frac{{N_q}}{{N_c}}\frac{{B}}{{L}} = {s('sc')} \qquad s_q = 1 + \frac{{B}}{{L}}\tan\phi = {s('sq')} \qquad s_\gamma = 1 - 0{{,}}4\frac{{B}}{{L}} = {s('sg')}")
        k = rf"k = \arctan\frac{{{Dn}}}{{{Bn}}}" if D > B else rf"k = \frac{{{Dn}}}{{{Bn}}}"
        doc.eq(rf"{k} \qquad d_q = 1 + 2\tan\phi\,(1 - \mathrm{{sen}}\,\phi)^2\,k = {s('dq')} \qquad d_c = d_q - \frac{{1 - d_q}}{{N_c\tan\phi}} = {s('dc')} \qquad d_\gamma = 1")
    doc.p("A tensão de ruptura (qu) soma as parcelas da coesão, da sobrecarga e do peso do solo:")
    doc.eq(rf"q_u = c\,N_c\,s_c\,d_c + q_0\,N_q\,s_q\,d_q + \frac{{1}}{{2}}\,\gamma_2\,{Bn}\,N_\gamma\,s_\gamma\,d_\gamma")
    doc.eq(rf"q_u = {t(d['pc'], 1)} + {t(d['pq'], 1)} + {t(d['pg'], 1)} = {t(d['qu'], 1)}{KPA}")


def sapata(doc, v, o, d):
    _tensao_base(doc, v, d, v["D"], v["B"], "B")
    _ruptura(doc, v, o, d, v["D"], v["B"], v["L"], "B", "L", "D")
    doc.p("A tensão aplicada (q) é a carga dividida pela área, e o fator de segurança (FS) compara as duas tensões. M é o viés do método:")
    doc.eq(rf"q = \frac{{G + Q}}{{B\,L}} = \frac{{{t(v['G'], 1)} + {t(v['Q'], 1)}}}{{{t(v['B'])} \times {t(v['L'])}}} = {t(d['q'], 1)}{KPA}")
    doc.eq(rf"FS = M\,\frac{{q_u}}{{q}} = {t(v['M'])} \times \frac{{{t(d['qu'], 1)}}}{{{t(d['q'], 1)}}} = {t(d['Capacidade de carga'])}")


def tubulao(doc, v, o, d):
    doc.eq(rf"A_b = \frac{{\pi D_b^2}}{{4}} = \frac{{\pi \times {t(v['Db'])}^2}}{{4}} = {t(d['Ab'], 3)}\ \mathrm{{m^2}}")
    if o["metodo"] == METODOS_TUBULAO[0]:
        doc.p("Alonso (1983) dá a tensão admissível da base, em MPa, como o N_SPT médio dividido por 30, com N até 18. Este programa supõe que a fórmula já contém fator de segurança (FS) de 3 "
              "e o retira, para chegar à tensão de ruptura (σr):")
        doc.eq(rf"\sigma_r = 3 \times \frac{{1000\,N}}{{30}} = 100\,N = 100 \times {t(d['Nl'], 1)} = {t(d['sr'], 0)}{KPA}")
    else:
        _tensao_base(doc, v, d, v["H"], v["Db"], "D_b")
        _ruptura(doc, v, o, d, v["H"], v["Db"], v["Db"], "D_b", "D_b", "H")
    doc.eq(rf"R_b = \sigma_r\,A_b = {t(d['sr'], 1)} \times {t(d['Ab'], 3)} = {t(d['Rb'], 1)}{KN}")
    if o["fuste"] == FUSTE[1]:
        doc.p("O atrito lateral do fuste (Rl) entra na resistência, e o peso próprio (W), na solicitação:")
        doc.eq(rf"R_l = \pi D_f L_f f_s = \pi \times {t(v['Df'])} \times {t(v['Lf'])} \times {t(v['fs'], 1)} = {t(d['Rl'], 1)}{KN} \qquad W = 25\,\frac{{\pi D_f^2}}{{4}}\,H = {t(d['W'], 1)}{KN}")
        doc.eq(rf"FS = M\,\frac{{R_b + R_l}}{{G + Q + W}} = {t(v['M'])} \times \frac{{{t(d['Rb'], 1)} + {t(d['Rl'], 1)}}}{{{t(d['S'], 1)}}} = {t(d['Capacidade de carga'])}")
    else:
        doc.p("O atrito do fuste e o peso próprio são desprezados juntos, porque quase se compensam. M é o viés do método:")
        doc.eq(rf"FS = M\,\frac{{R_b}}{{G + Q}} = {t(v['M'])} \times \frac{{{t(d['Rb'], 1)}}}{{{t(v['G'], 1)} + {t(v['Q'], 1)}}} = {t(d['Capacidade de carga'])}")


def estaca(doc, v, o, d):
    met, tr = o["metodo"], d["trechos"]
    doc.eq(rf"A_P = \frac{{\pi d^2}}{{4}} = {t(d['Ap'], 4)}\ \mathrm{{m^2}} \qquad U = \pi d = {t(d['U'], 3)}{M}")
    doc.p("em que AP é a área da ponta e U é o perímetro do fuste.")
    if met == "Aoki-Velloso":
        doc.p(f"A resistência lateral soma as camadas, com o coeficiente K e a razão de atrito α de cada solo. Para estaca do tipo {o['tipo']}, F1 é {num(d['F1'])} e F2 é {num(d['F2'])}.")
        doc.eq(r"R_L = U \sum \frac{\alpha\, K\, N}{F_2}\, \Delta z")
        cab, lin = ["Solo", "N", "K (kPa)", "α (%)", "Δz (m)", "Parcela de RL (kN)"], [[x["solo"], num(x["N"], 1), num(x["K"], 0), num(100 * x["alfa"], 1), num(x["dz"]), num(x["Rl"], 1)] for x in tr]
        rp = rf"R_P = \frac{{K\,N_P}}{{F_1}}\,A_P = \frac{{{t(d['K'], 0)} \times {t(d['Np'], 1)}}}{{{t(d['F1'])}}} \times {t(d['Ap'], 4)} = {t(d['Rp_calc'], 1)}{KN}"
    elif met == "Décourt-Quaresma":
        doc.p(f"A resistência lateral usa a média do N_SPT no fuste (NL), de {num(d['NL'])}, e um coeficiente β que depende do tipo de estaca e do solo. Não é o índice de confiabilidade.")
        doc.eq(r"R_L = U \cdot 10\left(\frac{N_L}{3} + 1\right) \sum \beta\,\Delta z")
        cab, lin = ["Solo", "N", "Coeficiente β", "Δz (m)", "Parcela de RL (kN)"], [[x["solo"], num(x["N"], 1), num(x["beta"]), num(x["dz"]), num(x["Rl"], 1)] for x in tr]
        rp = rf"R_P = \alpha\,C\,N_P\,A_P = {t(d['alfa'])} \times {t(d['C'], 0)} \times {t(d['Np'], 1)} \times {t(d['Ap'], 4)} = {t(d['Rp_calc'], 1)}{KN}"
    else:
        doc.p("A resistência lateral usa um coeficiente β que depende do tipo de estaca. Não é o índice de confiabilidade.")
        doc.eq(rf"R_L = \beta\,U \sum N\,\Delta z \qquad \beta = {t(d['beta'], 0)}{KPA}")
        cab, lin = ["Solo", "N", "Δz (m)", "Parcela de RL (kN)"], [[x["solo"], num(x["N"], 1), num(x["dz"]), num(x["Rl"], 1)] for x in tr]
        rp = rf"R_P = \alpha\,N_P\,A_P = {t(d['alfa'], 0)} \times {t(d['Np'], 1)} \times {t(d['Ap'], 4)} = {t(d['Rp_calc'], 1)}{KN}"
    doc.tab(cab, lin, "Resistência lateral por camada, com os valores médios", "N é o índice de resistência à penetração, com os limites do método. Δz é a espessura da camada.")
    doc.eq(rf"R_L = {' + '.join(t(x['Rl'], 1) for x in tr)} = {t(d['Rl'], 1)}{KN}")
    doc.p(f"Na ponta há {o['solo_p']}:")
    doc.eq(rp)
    if d["limitar"]:
        doc.p(f"A resistência de ponta não pode passar da lateral. O limite {'governa' if d['Rp'] < d['Rp_calc'] else 'não altera o valor'}: RP = {num(d['Rp'], 1)} kN.")
    doc.p("O fator de segurança (FS) divide a resistência total (R), corrigida pelo viés do método (M), pela carga:")
    doc.eq(rf"FS = \frac{{M\,(R_L + R_P)}}{{G + Q}} = \frac{{{t(v['M'])} \times ({t(d['Rl'], 1)} + {t(d['Rp'], 1)})}}{{{t(v['G'], 1)} + {t(v['Q'], 1)}}} = {t(d['Capacidade de carga'])}")


def talude(doc, v, o, d):
    i = rf"{t(v['i'])}^\circ"
    doc.p("Considera-se uma fatia de solo de largura unitária. O peso por área (W) soma a parte seca, a saturada e a sobrecarga (qs):")
    doc.eq(rf"W = [\gamma(1 - m) + \gamma_{{sat}}\,m]\,z + q_s = [{t(v['gama'])} \times (1 - {t(v['m'])}) + {t(v['gama_sat'])} \times {t(v['m'])}] \times {t(v['z'])} + {t(v['qs'])} = {t(d['W'])}{KPA}")
    doc.p("Na superfície de ruptura atuam a tensão normal (σ), a tensão cisalhante (τ) e a poropressão (u):")
    doc.eq(rf"\sigma = W\cos^2 i = {t(d['sigma'])}{KPA} \qquad \tau = W\,\mathrm{{sen}}\,i\,\cos i = {t(d['tau'])}{KPA} \qquad i = {i}")
    doc.eq(rf"u = \gamma_w\,m\,z\cos^2 i = {t(GAMA_W)} \times {t(v['m'])} \times {t(v['z'])} \times \cos^2 {i} = {t(d['u'])}{KPA}")
    doc.p("A resistência ao cisalhamento (s) segue o critério de Mohr-Coulomb:")
    doc.eq(rf"s = c' + (\sigma - u)\tan\phi' = {t(v['c'])} + ({t(d['sigma'])} - {t(d['u'])}) \times \tan {t(v['phi'])}^\circ = {t(d['s'])}{KPA}")
    doc.eq(rf"FS = \frac{{s}}{{\tau}} = \frac{{{t(d['s'])}}}{{{t(d['tau'])}}} = {t(d['Deslizamento do talude'])}")


def muro(doc, v, o, d):
    doc.p("As contas são feitas por metro de muro, com momentos em relação à extremidade da ponta.")
    doc.h(3, "Pesos e momento estabilizante")
    doc.tab(["Parcela", "Peso (kN/m)", "Braço (m)", "Momento (kN·m/m)"], [[k, num(p), num(x), num(p * x)] for k, (p, x) in d["P"].items()] + [["**Total**", f"**{num(d['W'])}**", "", f"**{num(d['Me'])}**"]],
            "Pesos e momentos estabilizantes, com os valores médios")
    doc.h(3, "Empuxos e momento de tombamento")
    doc.p("O empuxo ativo é o de Rankine, com o coeficiente Ka:")
    doc.eq(rf"K_a = \tan^2\left(45^\circ - \frac{{\phi_1}}{{2}}\right) = \tan^2\left(45^\circ - \frac{{{t(v['phi1'])}^\circ}}{{2}}\right) = {t(d['Ka'], 3)}")
    lin = [[k, num(e), num(y), num(e * y)] for k, (e, y) in d["E"].items() if e > 0]
    if d["U"] > 0:
        lin.append(["subpressão na base (vertical)", num(d["U"]), num(d["xU"]), num(d["U"] * d["xU"])])
    doc.tab(["Parcela", "Força (kN/m)", "Braço (m)", "Momento (kN·m/m)"], lin + [["**Total horizontal e momento**", f"**{num(d['Eh'])}**", "", f"**{num(d['Mt'])}**"]], "Empuxos e momentos de tombamento, com os valores médios")
    doc.h(3, "Tombamento")
    doc.eq(rf"FS_{{tomb}} = \frac{{M_{{est}}}}{{M_{{tomb}}}} = \frac{{{t(d['Me'])}}}{{{t(d['Mt'])}}} = {t(d[MODOS[0]])}")
    doc.h(3, "Deslizamento")
    doc.p("Resistem ao deslizamento o atrito e a adesão na base" + (" e o empuxo passivo na frente do muro (Ep)" if d["Ep"] > 0 else ". O empuxo passivo na frente é desprezado") + ". N é o peso menos a subpressão.")
    ep = (r" + E_p", f" + {t(d['Ep'])}") if d["Ep"] > 0 else ("", "")
    doc.eq(rf"T = N\tan(k_\delta\,\phi_2) + k_c\,c_2\,B{ep[0]} = {t(d['N'])} \times \tan({t(v['kd'], 3)} \times {t(v['phi2'])}^\circ) + {t(v['kc'])} \times {t(v['c2'])} \times {t(v['B'])}{ep[1]} = {t(d['T'])}\ \mathrm{{kN/m}}")
    doc.eq(rf"FS_{{desl}} = \frac{{T}}{{E_h}} = \frac{{{t(d['T'])}}}{{{t(d['Eh'])}}} = {t(d[MODOS[1]])}")
    doc.h(3, "Capacidade de carga da base")
    doc.p(f"Aqui entra também o peso da sobrecarga sobre o talão, de {num(d['Wq'])} kN/m. A excentricidade (e) da resultante reduz a base a uma largura efetiva (B').")
    doc.eq(rf"V = N + W_q = {t(d['V'])}\ \mathrm{{kN/m}} \qquad e = \frac{{B}}{{2}} - x_R = \frac{{{t(v['B'])}}}{{2}} - {t(d['x'])} = {t(d['e'])}{M} \qquad B' = B - 2|e| = {t(d['Bef'])}{M}")
    doc.p("Os fatores de inclinação de Vesić reduzem a capacidade de carga por causa da força horizontal:")
    doc.eq(rf"i_q = \left(1 - \frac{{E_h}}{{V + B'\,c_2\cot\phi_2}}\right)^2 = {t(d['iq'], 3)} \qquad i_\gamma = {t(d['ig'], 3)} \qquad i_c = i_q - \frac{{1 - i_q}}{{N_c\tan\phi_2}} = {t(d['ic'], 3)}")
    doc.eq(rf"N_c = {t(d['Nc'])} \qquad N_q = {t(d['Nq'])} \qquad N_\gamma = {t(d['Ng'])} \qquad q_0 = \gamma_2\,D = {t(d['q0'])}{KPA}")
    doc.eq(rf"q_u = c_2 N_c i_c + q_0 N_q i_q + \frac{{1}}{{2}}\gamma_2 B' N_\gamma i_\gamma = {t(d['qu'], 1)}{KPA}")
    doc.eq(rf"FS_{{cap}} = \frac{{q_u\,B'}}{{V}} = \frac{{{t(d['qu'], 1)} \times {t(d['Bef'])}}}{{{t(d['V'])}}} = {t(d[MODOS[2]])}")
    ok = abs(float(d["e"])) <= v["B"] / 6
    doc.p(f"A resultante passa {'dentro' if ok else 'fora'} do terço central da base (limite de excentricidade de {num(v['B'] / 6)} m).")


def propria(doc, v, o, d):
    linhas = [x.strip() for x in o["_formula"].splitlines() if x.strip()]
    doc.p("A fórmula informada pelo usuário é avaliada linha a linha, com os valores médios:")
    nomes = [x.split("=")[0].strip() if "=" in x and not any(s in x for s in "<>") else "FS" for x in linhas]
    doc.tab(["Expressão", "Resultado"], [[x, num(float(d[n]), 4)] for x, n in zip(linhas, nomes)], "Avaliação da fórmula com os valores médios", larguras=[10, 4])


PASSOS = {"sapata": sapata, "tubulao": tubulao, "estaca": estaca, "talude": talude, "muro": muro, "propria": propria}
