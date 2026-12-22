"""Catálogo de modelos de fator de segurança (FS) para simulação (Fases 4 e 5).

Cada :class:`Modelo` descreve as entradas (nome, unidade, valor de partida, limites físicos), as opções de cálculo, as
verificações com o FS mínimo de norma e a função que calcula tudo. O app, os testes e a memória usam o mesmo catálogo.
Os valores de partida são ilustrativos e não representam nenhum terreno.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import capacidade_estacas as ce
from . import muros, sapatas, taludes, tubuloes

# Faixas de coeficiente de variação (CV) da literatura: (mínimo, máximo, sugestão, texto da fonte)
FAIXAS = {
    "gama": (.03, .20, .07, "3% a 20%, média de 9%, em solos finos; Phoon e Kulhawy (1999), citados por Jones, Kramer e Arduino (2002)"),
    "phi": (.04, .12, .10, "4% a 12% em argila e silte, 5% a 11% em areia; Phoon e Kulhawy (1999), citados por Jones, Kramer e Arduino (2002)"),
    "c": (.10, .70, .30, "10% a 70%; Cherubini (2000), citado por Youssef Abdel Massih, Soubra e Low (2008)"),
    "nspt": (.25, .50, .30, "25% a 50% para leituras isoladas; Phoon e Kulhawy, citados por Jones, Kramer e Arduino (2002). A média de uma camada varia menos"),
    "G": (.07, .07, .07, "7%, valor usual do curso de Zhang, capítulo 8.1"),
    "Q": (.29, .29, .29, "29%, valor usual do curso de Zhang, capítulo 8.1"),
    "vies": (.17, .39, .30, "17% a 39% nos bancos de provas de carga da Fase 3"),
}
FONTE_CORRELACAO = ("c' e φ' costumam ter correlação negativa: de -0,24 a -0,70 na literatura (Lumb, 1970; Yucemen et al., 1973; Wolff, 1985; "
                    "Cherubini, 2000, citados por Youssef Abdel Massih, Soubra e Low, 2008)")


@dataclass(frozen=True)
class Entrada:
    """Uma entrada numérica do modelo. ``cv`` 0 significa valor fixo de partida."""
    chave: str
    simbolo: str
    nome: str
    unidade: str
    media: float
    cv: float = 0.0
    tipo: str = "lognormal"
    grupo: str = "solo"                 # solo, água, carga, geometria ou método
    faixa: str | None = None
    minimo: float | None = 0.0
    maximo: float | None = None
    quando: tuple | None = None         # (opção, valores em que a entrada aparece)
    ajuda: str = ""


@dataclass(frozen=True)
class Opcao:
    chave: str
    nome: str
    valores: tuple
    padrao: str
    ajuda: str = ""


@dataclass(frozen=True)
class Modelo:
    """Modelo de fator de segurança (FS)."""
    chave: str
    nome: str
    descricao: str
    opcoes: tuple
    entradas: tuple
    saidas: tuple                       # (verificação, FS mínimo, origem)
    funcao: object                      # (valores, opções) -> dict com uma chave por verificação
    correlacao: dict = field(default_factory=dict)
    cenarios: tuple = ()
    limitacoes: tuple = ()

    def ativas(self, opcoes: dict) -> list[Entrada]:
        """Entradas usadas com as opções escolhidas."""
        return [e for e in self.entradas if not e.quando or opcoes.get(e.quando[0]) in e.quando[1]]

    def opcoes_padrao(self) -> dict:
        return {o.chave: o.padrao for o in self.opcoes}

    def calcular(self, valores: dict, opcoes: dict) -> dict:
        """Todos os valores intermediários e os FS."""
        return self.funcao(valores, {**self.opcoes_padrao(), **opcoes})


E = Entrada
_ZW = "Profundidade a partir da superfície do terreno."
_VIES = E("M", "M", "Viés do método", "", 1, 0, grupo="método", minimo=.05, ajuda="Resistência real dividida pela calculada. Dê um coeficiente de variação (CV) se tiver provas de carga em placa ou banco de dados.")
_CARGAS = (E("G", "G", "Carga permanente", "kN", 900, .07, "normal", "carga", "G", ajuda="Inclua o peso próprio da fundação e do solo sobre ela."),
           E("Q", "Q", "Carga variável", "kN", 300, .29, "gumbel", "carga", "Q"))


def _cargas(G, Q):
    return (E("G", "G", "Carga permanente", "kN", G, .07, "normal", "carga", "G"), E("Q", "Q", "Carga variável", "kN", Q, .29, "gumbel", "carga", "Q"))


def _sapata(v, o):
    d = sapatas.fs_sapata(v["c"], v["phi"], v["gama"], v["gama_sat"], v["zw"], v["B"], v["L"], v["D"], v["G"], v["Q"], o["metodo"], o["ruptura"])
    return {**d, "Capacidade de carga": v["M"] * d["FS"]}


def _tubulao(v, o):
    d = tubuloes.fs_tubulao(v["Db"], v["H"], v["G"], v["Q"], v.get("N"), v.get("c"), v.get("phi"), v.get("gama"), v.get("gama_sat"), v.get("zw"),
                            v.get("Df", 0), v.get("fs", 0), v.get("Lf", 0), o["metodo"], o["fuste"])
    return {**d, "Capacidade de carga": v["M"] * d["FS"]}


def _estaca(v, o):
    est = ce.Estaca(o["tipo"], float(v["d"]), "circular")
    d = ce.capacidade_parametrica(est, o["metodo"], [(v["N1"], v["L1"], o["solo1"]), (v["N2"], v["L2"], o["solo2"])], v["Np"], o["solo_p"],
                                  {"sim": True, "não": False}[o["limitar"]])
    S = v["G"] + v["Q"]
    return {**d, "S": S, "Capacidade de carga": v["M"] * d["R"] / S}


def _talude(v, o):
    d = taludes.fs_talude_infinito(v["c"], v["phi"], v["gama"], v["gama_sat"], v["z"], v["i"], v["m"], v["qs"])
    return {**d, "Deslizamento do talude": d["FS"]}


def _muro(v, o):
    return muros.fs_muro(**{k: v[k] for k in ("H", "B", "bp", "bt", "bb", "hb", "D", "gama_c", "gama1", "gama1_sat", "phi1", "q", "hw", "c2", "phi2",
                                              "gama2", "kd", "kc")}, passivo=o["passivo"])


NBR6122_RASA = "NBR 6122, fundação rasa, métodos analíticos e semiempíricos"
NBR11682 = "NBR 11682, muros de gravidade e de flexão"
_SOLO_OP = tuple(ce.SOLOS)
_ALONSO, _VESIC = tubuloes.METODOS_TUBULAO
_TEO, _COM = ("metodo", (_VESIC,)), ("fuste", (tubuloes.FUSTE[1],))

MODELOS = {m.chave: m for m in (
    Modelo(
        "sapata", "Sapata", "Capacidade de carga de sapata retangular com carga vertical centrada, em tensões efetivas.",
        (Opcao("metodo", "Método", sapatas.METODOS_SAPATA, "Vesić", "O método do curso é o de sapata corrida sem fatores de forma, para comparar com o capítulo 7."),
         Opcao("ruptura", "Tipo de ruptura", sapatas.RUPTURAS, "geral", "Na ruptura local, a coesão e a tangente do ângulo de atrito são reduzidas a dois terços (Terzaghi).")),
        (E("c", "c'", "Coesão efetiva", "kPa", 15, .30, faixa="c"),
         E("phi", "φ'", "Ângulo de atrito efetivo", "graus", 28, .10, faixa="phi", maximo=50),
         E("gama", "γ", "Peso específico natural", "kN/m³", 18, .07, "normal", faixa="gama", minimo=10, maximo=26),
         E("gama_sat", "γsat", "Peso específico saturado", "kN/m³", 19.5, minimo=11, maximo=26),
         E("zw", "zw", "Profundidade do nível d'água", "m", 6, grupo="água", ajuda=_ZW),
         E("B", "B", "Largura (menor lado)", "m", 1.7, grupo="geometria", minimo=.1), E("L", "L", "Comprimento (maior lado)", "m", 1.7, grupo="geometria", minimo=.1),
         E("D", "D", "Profundidade de assentamento", "m", 1.5, grupo="geometria"), _VIES, *_CARGAS),
        (("Capacidade de carga", 3.0, NBR6122_RASA),), _sapata, {("c", "phi"): -.5},
        (("Nível d'água alto", (("zw", "fixar", 0),)), ("Carga máxima", (("G", "vezes", 1.1), ("Q", "vezes", 1.5))),
         ("Solo pessimista", (("c", "vezes", .7), ("phi", "vezes", .9))), ("Escavação ao lado", (("D", "fixar", .3),))),
        ("Carga vertical e centrada, sem momentos nem forças horizontais.", "Recalques não são avaliados e muitas vezes governam o projeto da sapata.",
         "No cenário de escavação ao lado, só a perda do embutimento é considerada, sem a proximidade do talude escavado.")),
    Modelo(
        "estaca", "Estaca", "Estaca isolada à compressão, com até duas camadas ao longo do fuste e os métodos da Fase 3.",
        (Opcao("metodo", "Método", ce.METODOS, "Aoki-Velloso"), Opcao("tipo", "Tipo de estaca", ce.TIPOS_ESTACA, "hélice contínua"),
         Opcao("solo1", "Solo da camada 1", _SOLO_OP, "argila siltosa"), Opcao("solo2", "Solo da camada 2", _SOLO_OP, "silte arenoso"),
         Opcao("solo_p", "Solo da ponta", _SOLO_OP, "silte arenoso"),
         Opcao("limitar", "Limitar a ponta à resistência lateral", ("sim", "não"), "sim", "Critério da NBR 6122 para estacas não cravadas.")),
        (E("N1", "N1", "N_SPT médio da camada 1", "golpes", 8, .20, faixa="nspt"), E("L1", "L1", "Espessura da camada 1", "m", 8, grupo="geometria"),
         E("N2", "N2", "N_SPT médio da camada 2", "golpes", 18, .20, faixa="nspt"), E("L2", "L2", "Espessura da camada 2", "m", 8, grupo="geometria", ajuda="Use zero se houver uma camada só."),
         E("Np", "Np", "N_SPT na ponta", "golpes", 28, .30, faixa="nspt", ajuda="Já com a média pedida pelo método."),
         E("M", "M", "Viés do método", "", 1, .39, grupo="método", faixa="vies", ajuda="Resistência medida em prova de carga dividida pela prevista."),
         E("d", "d", "Diâmetro", "m", .40, grupo="geometria", minimo=.1), *_cargas(300, 90)),
        (("Capacidade de carga", 2.0, "NBR 6122, fundação profunda, método semiempírico"),), _estaca, {("N2", "Np"): .5},
        (("Carga máxima", (("G", "vezes", 1.1), ("Q", "vezes", 1.5))), ("Solo pessimista", (("N1", "vezes", .75), ("N2", "vezes", .75), ("Np", "vezes", .75))),
         ("Escavação ao lado", (("L1", "vezes", .5),)), ("Com prova de carga na obra", (("M", "cv", .10),))),
        ("Estaca isolada, sem efeito de grupo, atrito negativo nem momentos.", "O viés e a variação do solo são tratados como independentes, o que é conservador.",
         "O diâmetro é sempre valor fixo.", "No cenário com prova de carga, a redução do coeficiente de variação (CV) do viés é ilustrativa.")),
    Modelo(
        "tubulao", "Tubulão", "Tubulão com base alargada circular, pela sondagem à percussão (SPT) ou pela teoria.",
        (Opcao("metodo", "Resistência da base", tubuloes.METODOS_TUBULAO, _ALONSO, "Alonso usa a tensão admissível N/30 (MPa), com N até 18. O programa a multiplica por 3 para chegar à ruptura."),
         Opcao("fuste", "Fuste", tubuloes.FUSTE, tubuloes.FUSTE[0], "Na prática, o atrito e o peso próprio costumam ser desprezados juntos, porque quase se compensam.")),
        (E("N", "N", "N_SPT médio no bulbo da base", "golpes", 15, .25, faixa="nspt", quando=("metodo", (_ALONSO,)), ajuda="Média até duas vezes o diâmetro da base abaixo dela."),
         E("c", "c'", "Coesão efetiva na base", "kPa", 25, .30, faixa="c", quando=_TEO), E("phi", "φ'", "Ângulo de atrito efetivo na base", "graus", 25, .10, faixa="phi", maximo=50, quando=_TEO),
         E("gama", "γ", "Peso específico natural", "kN/m³", 17, .07, "normal", faixa="gama", minimo=10, maximo=26, quando=_TEO),
         E("gama_sat", "γsat", "Peso específico saturado", "kN/m³", 19, minimo=11, maximo=26, quando=_TEO),
         E("zw", "zw", "Profundidade do nível d'água", "m", 12, grupo="água", ajuda=_ZW, quando=_TEO),
         E("fs", "fs", "Atrito lateral unitário de ruptura", "kPa", 25, .30, quando=_COM),
         E("Lf", "Lf", "Comprimento de fuste com atrito", "m", 5, grupo="geometria", quando=_COM, ajuda="Desconte a base alargada e o trecho de um diâmetro de base acima dela."),
         E("Df", "Df", "Diâmetro do fuste", "m", .8, grupo="geometria", minimo=.1, quando=_COM),
         E("Db", "Db", "Diâmetro da base", "m", 2, grupo="geometria", minimo=.1), E("H", "H", "Profundidade da base", "m", 8, grupo="geometria", minimo=.1), _VIES, *_cargas(1000, 300)),
        (("Capacidade de carga", 3.0, NBR6122_RASA + ", aplicada à base do tubulão"),), _tubulao, {("c", "phi"): -.5},
        (("Carga máxima", (("G", "vezes", 1.1), ("Q", "vezes", 1.5))), ("Solo pessimista", (("N", "vezes", .75), ("c", "vezes", .7), ("phi", "vezes", .9))),
         ("Nível d'água alto", (("zw", "fixar", 0),)), ("Base 10% menor na execução", (("Db", "vezes", .9),))),
        ("A tensão de ruptura pelo N_SPT supõe fator de segurança (FS) de 3 embutido na fórmula de Alonso.", "O recalque da base não é avaliado e pode governar o projeto.",
         "O colapso do solo por inundação não é considerado.")),
    Modelo(
        "muro", "Muro de arrimo", "Muro de gravidade ou de flexão com três verificações: tombamento, deslizamento e capacidade de carga da base.",
        (Opcao("passivo", "Empuxo passivo na frente", tuple(muros.PASSIVO), "desprezar", "O solo da frente pode ser escavado. Desprezar é o usual."),),
        (E("phi1", "φ1", "Ângulo de atrito efetivo do aterro", "graus", 32, .08, faixa="phi", minimo=5, maximo=50),
         E("gama1", "γ1", "Peso específico do aterro", "kN/m³", 18, .05, "normal", faixa="gama", minimo=10, maximo=26),
         E("gama1_sat", "γ1sat", "Peso específico saturado do aterro", "kN/m³", 20, minimo=11, maximo=26),
         E("c2", "c2", "Coesão efetiva da fundação", "kPa", 10, .30, faixa="c"), E("phi2", "φ2", "Ângulo de atrito efetivo da fundação", "graus", 30, .10, faixa="phi", maximo=50),
         E("gama2", "γ2", "Peso específico efetivo da fundação", "kN/m³", 18, minimo=1, maximo=26, ajuda="Use o submerso se a base estiver abaixo da água."),
         E("q", "q", "Sobrecarga no terrapleno", "kPa", 10, .29, "gumbel", "carga", "Q"),
         E("hw", "hw", "Altura de água atrás do muro", "m", 0, grupo="água", ajuda="Medida da base do muro para cima. Zero com drenagem funcionando."),
         E("H", "H", "Altura total", "m", 4, grupo="geometria", minimo=.5), E("B", "B", "Largura da base", "m", 3.4, grupo="geometria", minimo=.2),
         E("bp", "bp", "Comprimento da ponta", "m", .8, grupo="geometria"), E("bt", "bt", "Espessura do fuste no topo", "m", .25, grupo="geometria", minimo=.05),
         E("bb", "bb", "Espessura do fuste na base", "m", .4, grupo="geometria", minimo=.05), E("hb", "hb", "Espessura da base", "m", .4, grupo="geometria", minimo=.05),
         E("D", "D", "Embutimento na frente", "m", .8, grupo="geometria"), E("gama_c", "γc", "Peso específico do muro", "kN/m³", 25, grupo="geometria", minimo=15, maximo=30),
         E("kd", "kδ", "Fração de φ2 no contato da base", "", .667, grupo="método", maximo=1, ajuda="Dois terços é o usual."),
         E("kc", "kc", "Fração de c2 no contato da base", "", .5, grupo="método", maximo=1)),
        ((muros.MODOS[0], 2.0, NBR11682), (muros.MODOS[1], 1.5, NBR11682), (muros.MODOS[2], 3.0, NBR11682)), _muro, {("c2", "phi2"): -.5},
        (("Drenagem obstruída", (("hw", "fixar", 1.5),)), ("Sobrecarga máxima", (("q", "vezes", 2),)),
         ("Solo pessimista", (("phi1", "vezes", .9), ("c2", "vezes", .7), ("phi2", "vezes", .9))), ("Escavação na frente", (("D", "fixar", 0),))),
        ("A ruptura global do maciço, que passa por baixo do muro, não é verificada.", "A resistência estrutural do muro não é verificada.",
         "Seção por metro, com terrapleno horizontal e sem atrito entre o solo e o muro.")),
    Modelo(
        "talude", "Talude infinito", "Ruptura rasa e paralela à superfície, com percolação paralela ao talude.", (),
        (E("c", "c'", "Coesão efetiva", "kPa", 8, .30, faixa="c"), E("phi", "φ'", "Ângulo de atrito efetivo", "graus", 30, .10, faixa="phi", maximo=50),
         E("gama", "γ", "Peso específico natural", "kN/m³", 18, .07, "normal", faixa="gama", minimo=10, maximo=26),
         E("gama_sat", "γsat", "Peso específico saturado", "kN/m³", 19.5, minimo=11, maximo=26),
         E("z", "z", "Profundidade da superfície de ruptura", "m", 3, grupo="geometria", minimo=.1, ajuda="Medida na vertical."),
         E("i", "i", "Inclinação do talude", "graus", 25, grupo="geometria", minimo=1, maximo=80),
         E("m", "m", "Fração da espessura com água", "", .2, grupo="água", maximo=1, ajuda="Zero é seco. Um é nível d'água na superfície."),
         E("qs", "qs", "Sobrecarga na superfície", "kPa", 0, grupo="carga")),
        (("Deslizamento do talude", 1.5, "NBR 11682, nível de segurança alto; depende dos danos possíveis"),), _talude, {("c", "phi"): -.5},
        (("Chuva intensa", (("m", "fixar", 1),)), ("Solo pessimista", (("c", "vezes", .7), ("phi", "vezes", .9))), ("Sobrecarga no topo", (("qs", "fixar", 10),)),
         ("Drenagem profunda", (("m", "fixar", 0),))),
        ("Vale para rupturas rasas e longas. Rupturas profundas pedem equilíbrio limite ou elementos finitos.",)),
)}
