#!/usr/bin/env python3
"""Gera o painel do TCC (index.html) – Av. Carlos Cunha, sentido Centro.

Abas: Visão geral, Contagens, Diagnóstico, Erro da contagem, Simulação, Fotos e Documentos.
Todos os números seguem a versão v15 do TCC (dezembro de 2026). Dê dois cliques em
qualquer número do painel para abrir uma janelinha com a fórmula e o cálculo.

Uso:
    python gerar_painel.py      # cria/atualiza index.html na mesma pasta

Só usa a biblioteca padrão do Python. Para atualizar o site, envie index.html,
a pasta imagens/ e a pasta documentos/ para o repositório no GitHub.
"""
import json
import math
import statistics as st
from html import escape
from pathlib import Path
from urllib.parse import quote

# ==========================================================================
# DADOS DE CAMPO
# (dia, dia da semana, bloco, automóveis, motos, pesados) – pesados = ônibus + caminhões
# ==========================================================================
CONTAGENS = [
    ("27/10", "Terça", "17:30–17:45", 735, 311, 14),
    ("27/10", "Terça", "17:45–18:00", 509, 247, 10),
    ("27/10", "Terça", "18:00–18:15", 581, 230, 16),
    ("27/10", "Terça", "18:15–18:30", 871, 417, 14),
    ("28/10", "Quarta", "17:30–17:45", 576, 232, 9),
    ("28/10", "Quarta", "17:45–18:00", 917, 364, 22),
    ("28/10", "Quarta", "18:00–18:15", 1047, 413, 12),
    ("28/10", "Quarta", "18:15–18:30", 978, 415, 24),
    ("29/10", "Quinta", "17:30–17:45", 823, 314, 13),
    ("29/10", "Quinta", "17:45–18:00", 840, 305, 10),
    ("29/10", "Quinta", "18:00–18:15", 852, 364, 9),
    ("29/10", "Quinta", "18:15–18:30", 886, 319, 11),
]

# Parâmetros adotados no TCC (seções 3.1.3, 3.1.4 e 3.1.6)
CICLO, VERDE, AMARELO, VERMELHO = 148, 125, 3, 20
TP = 4                 # tempo perdido por ciclo (s), referência do HCM
FAIXAS = 3
FS = 1900              # UCP/h por faixa, valor-base do HCM (referência)
F_AUTO, F_MOTO, F_PES = 1.00, 0.33, 2.00   # CONTRAN (2022), Tabela 6.1
T95 = 2.262            # t de Student, 9 graus de liberdade
LIM_ATENCAO = 0.90

# Recontagem (bloco 28/10 17:30–17:45): C1 = contagem original; C2 = recontagem nos vídeos
C1 = {"Automóveis": 576, "Motos": 232, "Pesados": 9}
TRECHOS = [  # dia, trecho de 3 min, autos, motos, pesados, entra na comparação?
    ("27/10", "17:57–18:00", 94, 49, 4, False),
    ("28/10", "17:30–17:33", 111, 33, 1, True),
    ("28/10", "17:33–17:36", 99, 41, 2, True),
    ("28/10", "17:36–17:39", 108, 35, 1, True),
    ("28/10", "17:39–17:42", 104, 49, 1, True),
    ("28/10", "17:42–17:45", 132, 55, 5, True),
    ("29/10", "18:15–18:18", 138, 50, 4, False),
]

# ==========================================================================
# SIMULAÇÃO NO PTV VISSIM (28/10) – resultados de cada replicação
# ==========================================================================
BLOCOS_SIM = {1: "17:30–17:45", 2: "17:45–18:00", 3: "18:00–18:15", 4: "18:15–18:30"}
DEMANDA = {1: 3268, 2: 5212, 3: 5888, 4: 5668}   # veíc./h (Tabela 5)
CENARIOS = {"C0": ("Plano atual", 125), "C1": ("Verde +6 s", 131), "C2": ("Verde +12 s", 137)}
RODADAS = [  # cenário, bloco (1=17:30 … 4=18:15), rodada, fila média (m), fila máx. (m), paradas na fila, atraso (s/veíc.), paradas/veíc., velocidade (km/h)
    ('C0', 1, 1, 6.89, 91.28, 73, 3.98, 0.15, 54.72),
    ('C0', 1, 2, 6.36, 64.36, 86, 4.07, 0.15, 54.53),
    ('C0', 1, 3, 6.37, 64.49, 87, 3.67, 0.19, 55.18),
    ('C0', 1, 4, 10.66, 84.22, 116, 4.96, 0.23, 53.13),
    ('C0', 1, 5, 7.95, 84.18, 94, 4.06, 0.19, 54.4),
    ('C0', 1, 6, 8.9, 88.21, 96, 4.11, 0.18, 54.46),
    ('C0', 1, 7, 8.8, 82.47, 91, 3.9, 0.17, 54.72),
    ('C0', 1, 8, 9.27, 91.2, 103, 4.8, 0.22, 53.27),
    ('C0', 1, 9, 6.43, 60.92, 81, 3.98, 0.17, 54.64),
    ('C0', 1, 10, 5.19, 62.58, 69, 3.51, 0.14, 55.82),
    ('C0', 2, 1, 36.44, 226.97, 215, 7.13, 0.3, 49.76),
    ('C0', 2, 2, 107.48, 319.88, 417, 11.19, 0.61, 44.58),
    ('C0', 2, 3, 99.36, 319.71, 413, 13.09, 0.71, 42.39),
    ('C0', 2, 4, 115.81, 319.59, 440, 12.98, 0.68, 42.69),
    ('C0', 2, 5, 89.25, 331.72, 335, 12.9, 0.61, 42.96),
    ('C0', 2, 6, 105.18, 320.24, 374, 11.68, 0.58, 44.17),
    ('C0', 2, 7, 132.34, 317.82, 478, 18.09, 0.74, 37.81),
    ('C0', 2, 8, 56.44, 319.6, 296, 9.12, 0.44, 47.1),
    ('C0', 2, 9, 106.92, 326.35, 453, 13.5, 0.69, 41.92),
    ('C0', 2, 10, 80.91, 319.61, 345, 11.34, 0.53, 44.73),
    ('C0', 3, 1, 102.74, 319.93, 408, 18.05, 0.67, 37.55),
    ('C0', 3, 2, 141.44, 319.72, 507, 20.16, 0.75, 35.78),
    ('C0', 3, 3, 137.46, 318.69, 507, 18.73, 0.87, 36.87),
    ('C0', 3, 4, 147.68, 319.72, 511, 20.63, 0.78, 35.51),
    ('C0', 3, 5, 110.15, 318.71, 443, 17.22, 0.72, 38.25),
    ('C0', 3, 6, 133.31, 319.66, 473, 17.17, 0.72, 38.31),
    ('C0', 3, 7, 148, 319.72, 483, 21.71, 0.76, 34.55),
    ('C0', 3, 8, 142.42, 319.5, 491, 20.23, 0.75, 35.64),
    ('C0', 3, 9, 145.87, 325.52, 480, 21.29, 0.81, 34.89),
    ('C0', 3, 10, 108.25, 319.57, 427, 17.18, 0.64, 38.36),
    ('C0', 4, 1, 91.18, 319.48, 393, 13.81, 0.68, 41.85),
    ('C0', 4, 2, 133.76, 325.57, 467, 17.44, 1.06, 38.02),
    ('C0', 4, 3, 131.61, 320.23, 504, 17.06, 0.84, 38.43),
    ('C0', 4, 4, 140.38, 320, 514, 19.39, 0.79, 36.44),
    ('C0', 4, 5, 103.83, 318.38, 430, 16.65, 0.64, 39.01),
    ('C0', 4, 6, 112.49, 320.06, 418, 13.3, 0.7, 42.28),
    ('C0', 4, 7, 138.45, 319.9, 463, 20.15, 1.02, 35.76),
    ('C0', 4, 8, 129.97, 320.2, 486, 16.67, 0.86, 38.9),
    ('C0', 4, 9, 137.84, 320.18, 489, 19.12, 0.97, 36.56),
    ('C0', 4, 10, 97.19, 319.15, 407, 14.75, 0.63, 40.65),
    ('C1', 3, 1, 59.48, 320.59, 284, 8.28, 0.42, 48.23),
    ('C1', 3, 2, 117.68, 320.14, 463, 12.61, 0.61, 43.18),
    ('C1', 3, 3, 102.55, 319.4, 422, 12.78, 0.55, 42.69),
    ('C1', 3, 4, 133.55, 320.22, 494, 15.78, 0.74, 39.83),
    ('C1', 3, 5, 95.17, 318.17, 383, 12.84, 0.58, 42.96),
    ('C1', 3, 6, 94.66, 319.51, 420, 12.13, 0.59, 43.72),
    ('C1', 3, 7, 131.38, 320.03, 476, 15.94, 0.7, 39.57),
    ('C1', 3, 8, 114.01, 318.58, 445, 11.61, 0.59, 44.19),
    ('C1', 3, 9, 124.5, 319.73, 478, 14.42, 0.69, 41.01),
    ('C1', 3, 10, 65.71, 301.3, 301, 8.44, 0.41, 48.17),
    ('C1', 4, 1, 57.59, 315.47, 308, 7.87, 0.41, 48.72),
    ('C1', 4, 2, 113.42, 319, 419, 12.33, 0.84, 43.51),
    ('C1', 4, 3, 81.7, 319.67, 355, 8.85, 0.46, 47.57),
    ('C1', 4, 4, 100.78, 319.93, 407, 15.09, 0.6, 40.42),
    ('C1', 4, 5, 87.44, 319.84, 359, 11.21, 0.52, 44.89),
    ('C1', 4, 6, 58.74, 296.29, 260, 7.14, 0.36, 49.82),
    ('C1', 4, 7, 124.37, 319.96, 452, 14.56, 0.75, 41.12),
    ('C1', 4, 8, 51.37, 317.02, 259, 8.77, 0.43, 47.51),
    ('C1', 4, 9, 118.51, 319.65, 469, 12.36, 0.69, 43.11),
    ('C1', 4, 10, 76.74, 319.17, 337, 8.92, 0.48, 47.43),
    ('C2', 3, 1, 37.55, 316.97, 198, 4.95, 0.25, 53.08),
    ('C2', 3, 2, 59.4, 313.72, 256, 6.75, 0.27, 50.39),
    ('C2', 3, 3, 15.84, 189.53, 150, 6.34, 0.19, 50.96),
    ('C2', 3, 4, 74.31, 318.45, 327, 7.21, 0.38, 49.88),
    ('C2', 3, 5, 77.32, 328.75, 348, 8.41, 0.46, 48.24),
    ('C2', 3, 6, 12.02, 128.49, 120, 3.52, 0.12, 55.23),
    ('C2', 3, 7, 77.92, 319.74, 282, 9.18, 0.38, 47.22),
    ('C2', 3, 8, 39.01, 316.37, 200, 6.05, 0.24, 51.38),
    ('C2', 3, 9, 43.01, 315.98, 228, 5.92, 0.31, 51.42),
    ('C2', 3, 10, 39.78, 275.78, 185, 5.3, 0.22, 52.67),
    ('C2', 4, 1, 7.94, 107.09, 99, 4.77, 0.16, 53.33),
    ('C2', 4, 2, 39, 316.18, 167, 8.29, 0.28, 48.36),
    ('C2', 4, 3, 20.52, 211.18, 95, 4.54, 0.11, 53.74),
    ('C2', 4, 4, 36.16, 317.21, 180, 6.16, 0.24, 51.3),
    ('C2', 4, 5, 10.88, 159.79, 111, 5.27, 0.19, 52.75),
    ('C2', 4, 6, 4.56, 67.55, 79, 3.31, 0.09, 55.71),
    ('C2', 4, 7, 81.12, 320.21, 372, 9.27, 0.5, 46.99),
    ('C2', 4, 8, 39.24, 319.56, 190, 5.17, 0.3, 52.59),
    ('C2', 4, 9, 48.32, 319.97, 263, 5.94, 0.38, 51.43),
    ('C2', 4, 10, 24.95, 251.13, 155, 4.78, 0.16, 53.41),
]

# ==========================================================================
# FOTOS E DOCUMENTOS
# ==========================================================================
FOTOS_COLETA = [
    ("imagens/coleta-local.jpg", "Local da coleta",
     "(a) Quadro da filmagem da aproximação em sentido Centro; (b) trecho filmado, de 63 m, do semáforo até a barraca azul, sobre a imagem de satélite (Figura 3 do TCC)."),
    ("imagens/coleta-quadro-1.jpg", "Motos e carros parados no vermelho",
     "Quadro da gravação da câmera, feita com um tablet fixo, de dentro de um automóvel, em posição lateral à pista. O gradil e os postes ocultam parte da pista."),
    ("imagens/coleta-quadro-2.jpg", "Fila se formando no pico da tarde",
     "Outro quadro da mesma gravação: as motocicletas, de 27% a 31% do fluxo, se posicionam entre os carros e na frente da fila."),
    ("imagens/coleta-ficha.jpg", "Ficha da contagem manual",
     "Ficha preenchida na contagem pelos vídeos, bloco de 28/10 das 17:30 às 17:45: 576 automóveis, 232 motos e 9 pesados (817 veículos)."),
]
FOTOS_SIM = [
    ("imagens/vissim-modelo.jpg", "Modelo da aproximação no PTV Vissim",
     "Três faixas do sentido Centro, linha de retenção, grupo semafórico (148 s) e contador de fila a cerca de 315 m, sobre a imagem de satélite (Figura 5 do TCC, com anotações)."),
    ("imagens/vissim-tela.jpg", "Tela do PTV Vissim com a rede",
     "Rede desenhada sobre a imagem de satélite: a avenida nos dois sentidos e o acesso ao shopping. Só a aproximação em sentido Centro recebe veículos."),
    ("imagens/vissim-enlace.jpg", "Aproximação estudada selecionada",
     "O enlace da aproximação em sentido Centro (em amarelo), com 3 faixas, onde entram os volumes por classe de veículo."),
    ("imagens/vissim-cruzamento.jpg", "Detalhe do cruzamento no modelo",
     "Geometria das faixas e conectores na área do cruzamento do São Luís Shopping."),
]
DOCUMENTOS = [
    ("27/10", "Terça", "documentos/Contagem dia 27 de outubro.pdf"),
    ("28/10", "Quarta", "documentos/Contagem dia 28 de outubro.pdf"),
    ("29/10", "Quinta", "documentos/Contagem dia 29 de outubro.pdf"),
]

# ==========================================================================
# CÁLCULOS
# ==========================================================================
def fmt(n, casas=0):
    s = f"{n:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(v, casas=1, sinal=False):
    s = fmt(v * 100, casas) + "%"
    if sinal:
        s = ("+" if v > 0 else "−") + s.lstrip("-")
    return s


TVEF = VERDE + AMARELO - TP
P = TVEF / CICLO
CAP = FS * FAIXAS * TVEF / CICLO


def cap_de(verde):
    return FS * FAIXAS * (verde + AMARELO - TP) / CICLO


def ucp(c, m, h, fm=F_MOTO, fh=F_PES):
    return c * F_AUTO + m * fm + h * fh


def du(x):
    return 0.5 * CICLO * (1 - P) ** 2 / (1 - min(1.0, x) * P)


BLOCOS = []
for dia, sem, bloco, c, m, h in CONTAGENS:
    u = ucp(c, m, h)
    F = u * 4
    BLOCOS.append(dict(dia=dia, sem=sem, bloco=bloco, c=c, m=m, h=h, tot=c + m + h, ucp=u, F=F,
                       x=F / CAP, x050=ucp(c, m, h, 0.50) * 4 / CAP, x021=ucp(c, m, h, 0.21) * 4 / CAP,
                       xp3=ucp(c, m, h, F_MOTO, 3.0) * 4 / CAP, du=du(F / CAP)))
DIAS = list(dict.fromkeys(b["dia"] for b in BLOCOS))
RESUMO = []
for d in DIAS:
    bs = [b for b in BLOCOS if b["dia"] == d]
    tot = sum(b["tot"] for b in bs)
    vu = sum(b["ucp"] for b in bs)
    v15 = max(b["ucp"] for b in bs)
    RESUMO.append(dict(dia=d, sem=bs[0]["sem"], tot=tot, c=sum(b["c"] for b in bs), m=sum(b["m"] for b in bs),
                       h=sum(b["h"] for b in bs), ucp=vu, v15=v15, fhp=vu / (4 * v15),
                       xmax=max(b["x"] for b in bs), bs=bs))
TOTAL = sum(r["tot"] for r in RESUMO)
CRIT = max(BLOCOS, key=lambda b: b["x"])

C2v = {"Automóveis": 0, "Motos": 0, "Pesados": 0}
for d, t, c, m, h, ok in TRECHOS:
    if ok:
        C2v["Automóveis"] += c; C2v["Motos"] += m; C2v["Pesados"] += h
ERR = {k: abs(C1[k] - C2v[k]) / C2v[k] for k in C1}
T1, T2 = sum(C1.values()), sum(C2v.values())
ERR_TOT = abs(T1 - T2) / T2

MET = {  # índice na tupla, nome, unidade, casas
    "fm": (3, "Fila média", "m", 1), "fx": (4, "Fila máxima", "m", 1), "pf": (5, "Paradas na fila", "", 0),
    "at": (6, "Atraso médio", "s/veíc.", 1), "pv": (7, "Paradas por veículo", "", 2), "ve": (8, "Velocidade média", "km/h", 1),
}
SIM = {}
for cen in CENARIOS:
    for b in BLOCOS_SIM:
        rs = [r for r in RODADAS if r[0] == cen and r[1] == b]
        if not rs:
            continue
        d = {}
        for k, (i, *_rest) in MET.items():
            v = [r[i] for r in rs]
            mu, sd = st.mean(v), st.stdev(v)
            hw = T95 * sd / math.sqrt(len(v))
            d[k] = dict(m=mu, sd=sd, lo=mu - hw, hi=mu + hw, vals=v)
        SIM[(cen, b)] = d


def var(cen, b, k):
    a, z = SIM[(cen, b)][k], SIM[("C0", b)][k]
    sep = a["hi"] < z["lo"] or a["lo"] > z["hi"]
    return a["m"] / z["m"] - 1, sep

# ==========================================================================
# JANELINHAS (duplo clique): cada elemento com data-i="chave" abre INFO[chave]
# ==========================================================================
INFO = {}


def info(key, t, f="", c="", d="", s=""):
    INFO[key] = {"t": t, "f": f, "c": c, "d": d, "s": s}
    return f' data-i="{key}" tabindex="0"'


def bkey(b):
    return f'{b["dia"]}-{b["bloco"][:5]}'


def desc_x(x):
    if x > 1:
        return "Acima de 1: a demanda que chega supera a capacidade teórica e o excedente vira fila. Pelo HCM, é nível de serviço F."
    if x >= LIM_ATENCAO:
        return "Entre 0,90 e 1: faixa de atenção, perto da saturação, em que o atraso cresce depressa."
    return "Abaixo de 0,90: a aproximação opera com folga nesse bloco."


for b in BLOCOS:
    k = bkey(b); nome = f'{b["dia"]}, {b["bloco"]}'
    info("cnt-" + k, f"Contagem do bloco {nome}",
         "Total = automóveis + motos + pesados",
         f'{fmt(b["c"])} + {fmt(b["m"])} + {fmt(b["h"])} = {fmt(b["tot"])} veículos',
         "Contagem manual nos vídeos, em câmera lenta: uma marcação por veículo que cruza a referência no centro do enquadramento, a montante da linha de retenção.",
         "TCC, seção 3.1.2 · Tabela 2")
    info("ucp-" + k, f"Volume em UCP – {nome}",
         "UCP = automóveis × 1,00 + motos × 0,33 + pesados × 2,00",
         f'{fmt(b["c"])} × 1,00 + {fmt(b["m"])} × 0,33 + {fmt(b["h"])} × 2,00 = {fmt(b["ucp"], 1)} UCP',
         "A Unidade de Carro de Passeio converte a frota mista em carros equivalentes, com os fatores do CONTRAN (2022).",
         "TCC, seção 3.1.6 · Equação 10")
    info("f-" + k, f"Taxa de fluxo – {nome}",
         "F = UCP do bloco × 4",
         f'{fmt(b["ucp"], 1)} × 4 = {fmt(b["F"])} UCP/h',
         "Projeta o bloco de 15 minutos para uma hora, como indica o manual do CONTRAN para planos de tempo fixo.",
         "TCC, seção 3.1.6 · Equação 11")
    info("x-" + k, f"Grau de saturação – {nome}",
         "x = F / C",
         f'{fmt(b["F"])} / {fmt(CAP)} = {fmt(b["x"], 2)}',
         desc_x(b["x"]) + " C é a capacidade teórica do plano atual.",
         "TCC, seção 3.2.1 · Equação 13 · Tabela 4")
    info("x5-" + k, f"x com fator de moto 0,50 – {nome}",
         "x = (autos + motos × 0,50 + pesados × 2,00) × 4 / C",
         f'({fmt(b["c"])} + {fmt(b["m"])} × 0,50 + {fmt(b["h"])} × 2,00) × 4 / {fmt(CAP)} = {fmt(b["x050"], 2)}',
         "Análise de sensibilidade: fator maior para as motocicletas (cenário superior).",
         "TCC, seção 3.1.6 · Figura 7")
    info("du-" + k, f"Atraso uniforme – {nome}",
         "du = 0,5 · tc · (1 − p)² / (1 − mín(1; x) · p),  p = tv,ef / tc",
         f'0,5 × 148 × (1 − {fmt(P, 3)})² / (1 − {fmt(min(1, b["x"]), 2)} × {fmt(P, 3)}) = {fmt(b["du"], 1)} s',
         "Só considera a fila formada no vermelho em um ciclo; subestima o atraso quando x se aproxima de 1. Serve para comparar blocos.",
         "TCC, seção 3.2.1 · Equação 14")
    info("sens-" + k, f"Sensibilidade do x – {nome}",
         "x = UCP × 4 / C, variando o fator da moto ou dos pesados",
         f'moto 0,21: {fmt(b["x021"], 2)} · CONTRAN (0,33): {fmt(b["x"], 2)} · moto 0,50: {fmt(b["x050"], 2)} · pesados 3,00: {fmt(b["xp3"], 2)}',
         "O fator das motocicletas pesa mais que o dos pesados, porque elas são cerca de 30% do fluxo.",
         "TCC, seção 3.1.6")

for r in RESUMO:
    k = r["dia"]
    info("dtot-" + k, f"Veículos na hora – {k}",
         "Soma dos 4 blocos de 15 minutos (17:30 às 18:30)",
         " + ".join(fmt(b["tot"]) for b in r["bs"]) + f' = {fmt(r["tot"])} veículos',
         f'Automóveis {fmt(r["c"])} ({pct(r["c"] / r["tot"])}), motos {fmt(r["m"])} ({pct(r["m"] / r["tot"])}), pesados {fmt(r["h"])} ({pct(r["h"] / r["tot"])}).',
         "TCC, Tabela 3")
    info("dpct-" + k, f"Composição do tráfego – {k}",
         "% da classe = veículos da classe / total da hora",
         f'motos: {fmt(r["m"])} / {fmt(r["tot"])} = {pct(r["m"] / r["tot"])}',
         "As motocicletas são de 27% a 31% do fluxo nos três dias; os pesados, no máximo 1,4%.",
         "TCC, seção 3.1.2 · Tabela 3")
    info("ducp-" + k, f"Volume da hora em UCP – {k}",
         "Soma das UCP dos 4 blocos",
         " + ".join(fmt(b["ucp"], 1) for b in r["bs"]) + f' = {fmt(r["ucp"], 1)} UCP',
         "Volume equivalente em carros de passeio.", "TCC, Tabela 3")
    info("dv15-" + k, f"V15máx – {k}",
         "Maior volume de 15 minutos dentro da hora (em UCP)",
         f'máx({"; ".join(fmt(b["ucp"], 1) for b in r["bs"])}) = {fmt(r["v15"], 1)} UCP',
         "Usado no cálculo do fator de hora pico.", "TCC, Tabela 3")
    info("dfhp-" + k, f"Fator de hora pico – {k}",
         "FHP = Vhp / (4 × V15máx)",
         f'{fmt(r["ucp"], 1)} / (4 × {fmt(r["v15"], 1)}) = {fmt(r["fhp"], 2)}',
         "Mede a uniformidade do fluxo dentro da hora: 1,00 seria totalmente uniforme. Valor baixo indica demanda concentrada em um bloco.",
         "TCC, Equação 1 · Tabela 3")

INFO_KPI = {
    "k-total": ("Veículos contados", "Soma das três horas de pico",
                " + ".join(fmt(r["tot"]) for r in RESUMO) + f" = {fmt(TOTAL)} veículos",
                "Contagem classificada nos vídeos de 27, 28 e 29/10/2026, das 17:30 às 18:30, em 12 blocos de 15 minutos.", "TCC, Tabela 3"),
    "k-cap": ("Capacidade teórica do plano atual", "C = FS · N · tv,ef / tc,  com tv,ef = verde + amarelo − tp",
              f"1.900 × 3 × (125 + 3 − 4) / 148 = 1.900 × 3 × 124 / 148 = {fmt(CAP, 1)} ≈ {fmt(CAP)} UCP/h",
              "FS = 1.900 UCP/h por faixa e tp = 4 s são valores de referência do HCM, não medidos em campo: é uma estimativa teórica.", "TCC, seção 3.2.1 · Equação 12"),
    "k-x": ("Maior grau de saturação", "x = F / C",
            f'{fmt(CRIT["F"])} / {fmt(CAP)} = {fmt(CRIT["x"], 2)}',
            "Bloco de 28/10, 18:00–18:15. O x passa de 1 porque a contagem mede a demanda que chega, a montante da linha de retenção, e não quem atravessa; o excedente vira fila. Pelo HCM, nível F.", "TCC, seções 3.2.1 e 4.1"),
}
for k, (t, f, c, d, s) in INFO_KPI.items():
    info(k, t, f, c, d, s)

a0 = SIM[("C0", 3)]["at"]
info("k-at", "Atraso médio no plano atual (bloco crítico)", "Média das 10 replicações (sementes 42 a 51)",
     f'{fmt(a0["m"], 1)} ± {fmt(a0["sd"], 1)} s (desvio padrão) · IC 95% = {fmt(a0["m"], 1)} ± 2,262 × {fmt(a0["sd"], 1)} / √10 = {fmt(a0["lo"], 1)} a {fmt(a0["hi"], 1)} s',
     "Simulação no PTV Vissim, 28/10, 18:00–18:15. Atraso medido em relação ao deslocamento à velocidade desejada.", "TCC, seção 4.2 · Tabela 6")
v1, _ = var("C1", 3, "at"); v2, _ = var("C2", 3, "at")
info("k-red", "Redução do atraso com mais verde (18:00–18:15)", "Δ% = (atraso do cenário / atraso de C0 − 1) × 100",
     f'C1: ({fmt(SIM[("C1", 3)]["at"]["m"], 1)} / {fmt(a0["m"], 1)} − 1) × 100 = {pct(v1, 1, True)} · C2: ({fmt(SIM[("C2", 3)]["at"]["m"], 1)} / {fmt(a0["m"], 1)} − 1) × 100 = {pct(v2, 1, True)}',
     "Com o ciclo mantido em 148 s. Os intervalos de confiança não se sobrepõem aos de C0: diferenças efetivas.", "TCC, seção 4.3 · Tabela 8")
info("k-err", "Erro da contagem manual", "E% = |C1 − C2| / C2 × 100",
     f"|{T1} − {T2}| / {T2} × 100 = {pct(ERR_TOT)}",
     "C1 = contagem original; C2 = recontagem nos vídeos do bloco 28/10, 17:30–17:45. Estimativa de um único bloco: ordem de grandeza.", "TCC, seção 3.1.5 · Equação 9")

MET_DESC = {
    "at": "Tempo médio que cada veículo perde em relação a um deslocamento sem interrupções, à velocidade desejada.",
    "fm": "Comprimento médio da fila no contador da aproximação. Quando a fila máxima fica perto de 320 m, é limite inferior.",
    "fx": "Maior comprimento de fila registrado. O contador alcança cerca de 320 m: valores perto disso são limites inferiores.",
    "pv": "Número médio de paradas de cada veículo ao passar pela aproximação.",
    "ve": "Velocidade média dos veículos na rede simulada.",
    "pf": "Número de paradas registradas no contador de fila.",
}
for (cen, b), d in SIM.items():
    for k, (i, nome, un, cs) in MET.items():
        a = d[k]
        info(f"s-{cen}-{b}-{k}", f"{nome} – {cen}, {BLOCOS_SIM[b]}",
             "média, desvio padrão e IC 95% de 10 replicações (t = 2,262)",
             f'{fmt(a["m"], cs)} ± {fmt(a["sd"], cs)} {un} · IC 95%: {fmt(a["lo"], cs)} a {fmt(a["hi"], cs)} {un}',
             MET_DESC[k], "TCC, seções 3.2.5, 4.2 e 4.3 · Tabelas 6 e 7")
        if cen != "C0":
            v, sep = var(cen, b, k); z = SIM[("C0", b)][k]
            info(f"v-{cen}-{b}-{k}", f"{nome}: {cen} em relação a C0 – {BLOCOS_SIM[b]}",
                 "Δ% = (média do cenário / média de C0 − 1) × 100",
                 f'({fmt(a["m"], cs)} / {fmt(z["m"], cs)} − 1) × 100 = {pct(v, 1, True)}',
                 (f'IC de {cen}: {fmt(a["lo"], cs)}–{fmt(a["hi"], cs)}; IC de C0: {fmt(z["lo"], cs)}–{fmt(z["hi"], cs)}. '
                  + ("Os intervalos não se sobrepõem: diferença efetiva (*)." if sep else "Os intervalos se sobrepõem: a diferença não é considerada efetiva.")),
                 "TCC, seção 3.2.5 · Tabela 8")
        for j, val in enumerate(a["vals"], 1):
            if k == "at":
                info(f"r-{cen}-{b}-{j}", f"Replicação {j} – {cen}, {BLOCOS_SIM[b]}",
                     f"semente aleatória {41 + j}", f"atraso médio = {fmt(val, 2)} s/veículo",
                     "Cada replicação usa outra semente: muda o sorteio das chegadas e do comportamento dos veículos.",
                     "TCC, Apêndice A · Tabela 9")

for cen, (nome, verde) in CENARIOS.items():
    cap = cap_de(verde); xc = CRIT["F"] / cap; verm = CICLO - verde - AMARELO
    info(f"cen-{cen}", f"{cen} – {nome}",
         "C = 1.900 × 3 × (verde + 3 − 4) / 148;  vermelho = 148 − verde − 3",
         f"C = 1.900 × 3 × {verde + AMARELO - TP} / 148 = {fmt(cap)} UCP/h · x crítico = {fmt(CRIT['F'])} / {fmt(cap)} = {fmt(xc, 2)} · vermelho = 148 − {verde} − 3 = {verm} s",
         "O ciclo fica em 148 s; só o grupo da aproximação estudada muda. O vermelho restante abriga os demais estágios e a travessia de pedestres.",
         "TCC, seção 3.2.4")
info("imp-38", "Capacidade ganha por segundo de verde", "ΔC = FS × N / tc",
     "1.900 × 3 / 148 = 38,5 UCP/h por segundo · C1: 6 × 38,5 = 231 UCP/h (+4,8%) · C2: 12 × 38,5 = 462 UCP/h (+9,7%)",
     "Pouco em valor absoluto, mas suficiente para trocar fila crescente por fila que se dissipa a cada ciclo.", "TCC, seção 4.5")
info("imp-ped", "Tempo de travessia de um pedestre (ilustração)", "t = 1,0 s (reação) + distância / 1,2 m/s",
     "3 faixas × 3,65 m = 10,95 m → 1,0 + 10,95 / 1,2 = 1,0 + 9,1 = 10,1 s",
     "Já supera os 8 s que restariam em C2. A existência de estágio de pedestres não foi verificada: é só ordem de grandeza.", "TCC, seções 2.4 e 4.5")
info("imp-139", "Verde efetivo para x = 0,90 no bloco crítico", "tv,ef = F × tc / (x × FS × N)",
     f"{fmt(CRIT['F'])} × 148 / (0,90 × 1.900 × 3) = 139,3 s (94% do ciclo)",
     "Nem C2 (136 s de verde efetivo, x = 0,92) chega lá: a aproximação continuaria em faixa de atenção.", "TCC, seções 3.2.4 e 4.5")

for k in C1:
    info("e-" + k, f"Erro da contagem – {k}", "E% = |C1 − C2| / C2 × 100",
         f"|{C1[k]} − {C2v[k]}| / {C2v[k]} × 100 = {pct(ERR[k])}",
         "C1 = contagem original; C2 = recontagem nos vídeos do bloco 28/10, 17:30–17:45.", "TCC, seção 3.1.5")
info("e-Total", "Erro da contagem – conjunto", "E% = |C1 − C2| / C2 × 100",
     f"|{T1} − {T2}| / {T2} × 100 = {pct(ERR_TOT)}",
     "Usa a diferença líquida. Somando as diferenças absolutas por classe (22 + 19 + 1 = 42), daria 5,4%.", "TCC, seção 3.1.5")

PAR = [
    ("Ciclo (tc)", "148 s", "cronometrado nos vídeos"),
    ("Verde / amarelo / vermelho", "125 / 3 / 20 s", "aproximação em sentido Centro"),
    ("Tempo perdido (tp)", "4 s", "referência do HCM (não medido)"),
    ("Verde efetivo (tv,ef)", "124 s", "125 + 3 − 4"),
    ("Fluxo de saturação (FS)", "1.900 UCP/h/faixa", "referência do HCM (não medido)"),
    ("Faixas (N)", "3", "sentido Centro"),
    ("Capacidade (C)", f"{fmt(CAP)} UCP/h", "FS × N × tv,ef / tc"),
    ("Fatores de equivalência", "auto 1,00 · moto 0,33 · pesado 2,00", "CONTRAN (2022), Tabela 6.1"),
]
info("par", "Parâmetros do cálculo analítico", "C = FS · N · tv,ef / tc · x = F / C · F = UCP × 4",
     "1.900 × 3 × 124 / 148 = 4.775,7 UCP/h",
     "FS e tp são valores de referência; o FS pode ser medido nos próprios vídeos pelo Método 1 do manual do CONTRAN (trabalho futuro).",
     "TCC, seções 3.1.3, 3.1.4 e 3.2.1")

# ==========================================================================
# GRÁFICOS (SVG)
# ==========================================================================
COR = {"c": "var(--car)", "m": "var(--moto)", "h": "var(--pes)", "C0": "var(--c0)", "C1": "var(--c1)", "C2": "var(--c2)"}


def _pos(rows):
    pos, x, ult = [], 0, None
    for r in rows:
        if ult is not None and r["dia"] != ult:
            x += 0.8
        pos.append(x); x += 1; ult = r["dia"]
    return pos, x


def svg_volume():
    W, H, ml, mr, mt, mb = 860, 330, 54, 10, 16, 58
    pw, ph = W - ml - mr, H - mt - mb
    pos, n = _pos(BLOCOS); unit = pw / n; bw = unit * 0.66; ymax = 1600
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Volume por classe e bloco">']
    for v in range(0, ymax + 1, 400):
        y = mt + ph - ph * v / ymax
        s.append(f'<line x1="{ml}" x2="{W - mr}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/><text x="{ml - 8}" y="{y + 4:.1f}" text-anchor="end" class="ax">{fmt(v)}</text>')
    s.append(f'<text x="14" y="{mt + ph / 2}" transform="rotate(-90 14 {mt + ph / 2})" text-anchor="middle" class="ax">veículos por bloco de 15 min</text>')
    gx = {}
    for b, p in zip(BLOCOS, pos):
        x = ml + p * unit + (unit - bw) / 2; y = mt + ph
        for kk in ("c", "m", "h"):
            hh = ph * b[kk] / ymax; y -= hh
            s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{hh:.1f}" fill="{COR[kk]}" class="hot"{info_attr("cnt-" + bkey(b))}/>')
        s.append(f'<text x="{x + bw / 2:.1f}" y="{y - 5:.1f}" text-anchor="middle" class="val">{fmt(b["tot"])}</text>')
        s.append(f'<text x="{x + bw / 2:.1f}" y="{mt + ph + 15}" text-anchor="middle" class="ax">{b["bloco"][:5]}</text>')
        gx.setdefault(b["dia"], []).append(x + bw / 2)
    for d, xs in gx.items():
        sem = next(r["sem"] for r in RESUMO if r["dia"] == d)
        s.append(f'<text x="{sum(xs) / len(xs):.1f}" y="{mt + ph + 36}" text-anchor="middle" class="axb">{d} ({sem.lower()})</text>')
    return "".join(s) + "</svg>"


def info_attr(key):
    return f' data-i="{key}" tabindex="0"'


def svg_x():
    W, H, ml, mr, mt, mb = 860, 320, 54, 122, 16, 58
    pw, ph = W - ml - mr, H - mt - mb
    pos, n = _pos(BLOCOS); unit = pw / n; bw = unit * 0.66; ymax = 1.2
    Y = lambda v: mt + ph - ph * v / ymax
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Grau de saturação por bloco">']
    for i in range(7):
        v = i * 0.2
        s.append(f'<line x1="{ml}" x2="{W - mr}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="grid"/><text x="{ml - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" class="ax">{fmt(v, 1)}</text>')
    for v, cls, lab in ((1.0, "ref-rd", "1,00 · capacidade"), (LIM_ATENCAO, "ref-or", "0,90 · atenção")):
        s.append(f'<line x1="{ml}" x2="{W - mr}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="{cls}"/><text x="{W - mr + 6}" y="{Y(v) + 4:.1f}" class="ref-t">{lab}</text>')
    gx = {}
    for b, p in zip(BLOCOS, pos):
        x = ml + p * unit + (unit - bw) / 2; base = mt + ph
        cor = "var(--rd)" if b["x"] > 1 else ("var(--or)" if b["x"] >= LIM_ATENCAO else "var(--car)")
        s.append(f'<rect x="{x:.1f}" y="{Y(b["x"]):.1f}" width="{bw:.1f}" height="{base - Y(b["x"]):.1f}" rx="3" fill="{cor}" class="hot"{info_attr("x-" + bkey(b))}/>')
        s.append(f'<line x1="{x - 3:.1f}" x2="{x + bw + 3:.1f}" y1="{Y(b["x050"]):.1f}" y2="{Y(b["x050"]):.1f}" class="tick hot"{info_attr("x5-" + bkey(b))}/>')
        s.append(f'<text x="{x + bw / 2:.1f}" y="{Y(max(b["x"], b["x050"])) - 7:.1f}" text-anchor="middle" class="val">{fmt(b["x"], 2)}</text>')
        s.append(f'<text x="{x + bw / 2:.1f}" y="{base + 15}" text-anchor="middle" class="ax">{b["bloco"][:5]}</text>')
        gx.setdefault(b["dia"], []).append(x + bw / 2)
    for d, xs in gx.items():
        sem = next(r["sem"] for r in RESUMO if r["dia"] == d)
        s.append(f'<text x="{sum(xs) / len(xs):.1f}" y="{base + 36}" text-anchor="middle" class="axb">{d} ({sem.lower()})</text>')
    return "".join(s) + "</svg>"


def svg_c0():
    W, H, ml, mr, mt, mb = 520, 300, 46, 10, 18, 40
    pw, ph = W - ml - mr, H - mt - mb; ymax = 25
    Y = lambda v: mt + ph - ph * v / ymax
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Atraso médio do plano atual por bloco">']
    for v in range(0, ymax + 1, 5):
        s.append(f'<line x1="{ml}" x2="{W - mr}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="grid"/><text x="{ml - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" class="ax">{v}</text>')
    s.append(f'<text x="12" y="{mt + ph / 2}" transform="rotate(-90 12 {mt + ph / 2})" text-anchor="middle" class="ax">atraso (s/veíc.)</text>')
    unit = pw / 4; bw = unit * 0.5
    for i, b in enumerate((1, 2, 3, 4)):
        a = SIM[("C0", b)]["at"]; x = ml + i * unit + (unit - bw) / 2
        s.append(f'<rect x="{x:.1f}" y="{Y(a["m"]):.1f}" width="{bw:.1f}" height="{Y(0) - Y(a["m"]):.1f}" rx="3" fill="var(--c0)" class="hot"{info_attr(f"s-C0-{b}-at")}/>')
        cx = x + bw / 2
        s.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{Y(a["lo"]):.1f}" y2="{Y(a["hi"]):.1f}" class="err"/><line x1="{cx - 7:.1f}" x2="{cx + 7:.1f}" y1="{Y(a["hi"]):.1f}" y2="{Y(a["hi"]):.1f}" class="err"/><line x1="{cx - 7:.1f}" x2="{cx + 7:.1f}" y1="{Y(a["lo"]):.1f}" y2="{Y(a["lo"]):.1f}" class="err"/>')
        s.append(f'<text x="{cx:.1f}" y="{Y(a["hi"]) - 7:.1f}" text-anchor="middle" class="val">{fmt(a["m"], 1)}</text>')
        s.append(f'<text x="{cx:.1f}" y="{Y(0) + 16:.1f}" text-anchor="middle" class="ax">{BLOCOS_SIM[b]}</text>')
        s.append(f'<text x="{cx:.1f}" y="{Y(0) + 31:.1f}" text-anchor="middle" class="ax">{fmt(DEMANDA[b])} veíc./h</text>')
    return "".join(s) + "</svg>"


def svg_cen(k, ymax, passo, titulo):
    W, H, ml, mr, mt, mb = 520, 290, 46, 10, 18, 34
    pw, ph = W - ml - mr, H - mt - mb
    Y = lambda v: mt + ph - ph * v / ymax
    i0, nome, un, cs = MET[k]
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{escape(titulo)}">']
    v = 0
    while v <= ymax + 1e-9:
        s.append(f'<line x1="{ml}" x2="{W - mr}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="grid"/><text x="{ml - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" class="ax">{fmt(v)}</text>')
        v += passo
    s.append(f'<text x="12" y="{mt + ph / 2}" transform="rotate(-90 12 {mt + ph / 2})" text-anchor="middle" class="ax">{escape(nome.lower())} ({un})</text>')
    gw = pw / 2; bw = gw * 0.22
    for g, b in enumerate((3, 4)):
        for j, cen in enumerate(("C0", "C1", "C2")):
            a = SIM[(cen, b)][k]; x = ml + g * gw + gw * 0.15 + j * (bw + 6); cx = x + bw / 2
            s.append(f'<rect x="{x:.1f}" y="{Y(a["m"]):.1f}" width="{bw:.1f}" height="{Y(0) - Y(a["m"]):.1f}" rx="3" fill="{COR[cen]}" class="hot"{info_attr(f"s-{cen}-{b}-{k}")}/>')
            lo, hi = max(0, a["lo"]), min(ymax, a["hi"])
            s.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{Y(lo):.1f}" y2="{Y(hi):.1f}" class="err"/><line x1="{cx - 5:.1f}" x2="{cx + 5:.1f}" y1="{Y(hi):.1f}" y2="{Y(hi):.1f}" class="err"/><line x1="{cx - 5:.1f}" x2="{cx + 5:.1f}" y1="{Y(lo):.1f}" y2="{Y(lo):.1f}" class="err"/>')
            s.append(f'<text x="{cx:.1f}" y="{Y(a["hi"]) - 6:.1f}" text-anchor="middle" class="val">{fmt(a["m"], cs if cs < 2 else 2)}</text>')
        s.append(f'<text x="{ml + g * gw + gw / 2:.1f}" y="{Y(0) + 18:.1f}" text-anchor="middle" class="axb">{BLOCOS_SIM[b]}</text>')
    return "".join(s) + "</svg>"


def svg_rodadas():
    cols = [("C0", 1), ("C0", 2), ("C0", 3), ("C0", 4), ("C1", 3), ("C1", 4), ("C2", 3), ("C2", 4)]
    W, H, ml, mr, mt, mb = 860, 300, 46, 10, 16, 50
    pw, ph = W - ml - mr, H - mt - mb; ymax = 25
    Y = lambda v: mt + ph - ph * v / ymax
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Atraso de cada replicação">']
    for v in range(0, ymax + 1, 5):
        s.append(f'<line x1="{ml}" x2="{W - mr}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="grid"/><text x="{ml - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" class="ax">{v}</text>')
    s.append(f'<text x="12" y="{mt + ph / 2}" transform="rotate(-90 12 {mt + ph / 2})" text-anchor="middle" class="ax">atraso (s/veíc.)</text>')
    unit = pw / len(cols)
    for i, (cen, b) in enumerate(cols):
        a = SIM[(cen, b)]["at"]; cx = ml + i * unit + unit / 2
        for j, v in enumerate(a["vals"], 1):
            dx = ((j % 5) - 2) * 7
            s.append(f'<circle cx="{cx + dx:.1f}" cy="{Y(v):.1f}" r="5" fill="{COR[cen]}" fill-opacity=".75" class="hot"{info_attr(f"r-{cen}-{b}-{j}")}/>')
        s.append(f'<line x1="{cx - 22:.1f}" x2="{cx + 22:.1f}" y1="{Y(a["m"]):.1f}" y2="{Y(a["m"]):.1f}" class="mean hot"{info_attr(f"s-{cen}-{b}-at")}/>')
        s.append(f'<text x="{cx:.1f}" y="{Y(0) + 16:.1f}" text-anchor="middle" class="axb">{cen}</text><text x="{cx:.1f}" y="{Y(0) + 31:.1f}" text-anchor="middle" class="ax">{BLOCOS_SIM[b][:5]}</text>')
    return "".join(s) + "</svg>"


def ciclo_bar(cen):
    nome, verde = CENARIOS[cen]; verm = CICLO - verde - AMARELO
    w = lambda t: f"{t / CICLO * 100:.2f}%"
    return (f'<div class="cyc hot"{info_attr("cen-" + cen)}><div class="cyc-l"><b class="tag tag-{cen}">{cen}</b>{escape(nome)}</div>'
            f'<div class="cyc-b"><span class="g" style="width:{w(verde)}">verde {verde} s</span><span class="y" style="width:{w(AMARELO)}"></span>'
            f'<span class="r" style="width:{w(verm)}">{verm} s</span></div></div>')

# ==========================================================================
# PÁGINA
# ==========================================================================
def td(v, key, cls=""):
    c = f' class="{cls}"' if cls else ""
    return f'<td{c}><span class="hot"{info_attr(key)}>{v}</span></td>'


def kpi(val, lab, sub, key, cor="", sm=False):
    st_ = f' style="color:var({cor})"' if cor else ""
    return f'<div class="kpi hot"{info_attr(key)}><div class="kpi-v{" sm" if sm else ""}"{st_}>{val}</div><div class="kpi-l">{lab}</div><div class="kpi-s">{sub}</div></div>'


def xcls(x):
    return "x-red" if x > 1 else ("x-or" if x >= LIM_ATENCAO else "")


def aba_visao():
    r28 = next(r for r in RESUMO if r["dia"] == "28/10")
    n90 = sum(b["x"] >= LIM_ATENCAO for b in BLOCOS)
    k = (kpi(fmt(TOTAL), "veículos contados", "3 dias · 12 blocos de 15 min", "k-total") +
         kpi(fmt(CAP), "UCP/h de capacidade", "plano atual (teórica)", "k-cap") +
         kpi(fmt(CRIT["x"], 2), "grau de saturação máximo", "28/10, 18:00–18:15", "k-x", "--rd") +
         kpi(fmt(a0["m"], 1) + " s", "atraso no bloco crítico", "plano atual (C0), simulação", "k-at") +
         kpi(pct(v2, 0, True), "atraso com +12 s de verde", f"{pct(v1, 0, True)} com +6 s · bloco das 18:00", "k-red", "--c2") +
         kpi(pct(ERR_TOT), "erro da contagem", "recontagem de um bloco", "k-err"))
    return f"""
<div class="kpis">{k}</div>
<div class="grid2">
 <div class="card q"><div class="eyebrow">Pergunta de pesquisa</div>
  <p class="big">Se o ciclo for mantido e o verde da aproximação em sentido Centro for ampliado, quanto diminuem o atraso e a fila?</p></div>
 <div class="card"><div class="eyebrow">Em resumo</div>
  <ul class="msgs">
   <li><b>No limite.</b> Em 28/10, {n90} blocos passam de 0,90 e o das 18:00 chega a {fmt(CRIT["x"], 2)}.</li>
   <li><b>Mais verde, menos atraso.</b> +6 s reduz o atraso em cerca de um terço; +12 s, em dois terços.</li>
   <li><b>Há um custo.</b> O vermelho cai de 20 s para 14 s ou 8 s: demais estágios e pedestres precisam ser verificados.</li>
  </ul></div>
</div>
<div class="card"><h2>Volume por classe em cada bloco</h2><p class="cap">Veículos contados nos vídeos. Dê dois cliques numa barra para ver a contagem do bloco.</p>
{svg_volume()}
<div class="leg"><span><i style="background:var(--car)"></i>Automóveis</span><span><i style="background:var(--moto)"></i>Motocicletas</span><span><i style="background:var(--pes)"></i>Ônibus e caminhões</span></div></div>
<div class="card"><h2>Grau de saturação por bloco</h2><p class="cap">x = taxa de fluxo ÷ capacidade ({fmt(CAP)} UCP/h). Traço preto: x com fator de moto 0,50 (sensibilidade).</p>
{svg_x()}
<div class="leg"><span><i style="background:var(--car)"></i>abaixo de 0,90</span><span><i style="background:var(--or)"></i>de 0,90 a 1,00</span><span><i style="background:var(--rd)"></i>acima de 1,00</span><span><i class="tk"></i>fator de moto 0,50</span></div></div>
"""


def aba_contagens():
    res = "".join(
        f'<tr><td>{r["dia"]}</td><td>{r["sem"]}</td>{td(fmt(r["tot"]), "dtot-" + r["dia"])}'
        f'{td(pct(r["c"] / r["tot"]), "dpct-" + r["dia"])}{td(pct(r["m"] / r["tot"]), "dpct-" + r["dia"])}{td(pct(r["h"] / r["tot"]), "dpct-" + r["dia"])}'
        f'{td(fmt(r["ucp"], 1), "ducp-" + r["dia"])}{td(fmt(r["v15"], 1), "dv15-" + r["dia"])}{td(fmt(r["fhp"], 2), "dfhp-" + r["dia"])}</tr>'
        for r in RESUMO)
    chips = '<button class="chip" data-d="todos" aria-pressed="true">Todos os dias</button>' + "".join(
        f'<button class="chip" data-d="{d}" aria-pressed="false">{d}</button>' for d in DIAS)
    lin = "".join(
        f'<tr data-d="{b["dia"]}"><td>{b["dia"]}</td><td>{b["bloco"]}</td>'
        f'{td(fmt(b["c"]), "cnt-" + bkey(b))}{td(fmt(b["m"]), "cnt-" + bkey(b))}{td(fmt(b["h"]), "cnt-" + bkey(b))}{td("<b>" + fmt(b["tot"]) + "</b>", "cnt-" + bkey(b))}'
        f'{td(fmt(b["ucp"], 1), "ucp-" + bkey(b))}{td(fmt(b["F"]), "f-" + bkey(b))}</tr>'
        for b in BLOCOS)
    return f"""
<div class="card"><h2>Resumo por dia (17:30 às 18:30)</h2><p class="cap">Tabela 3 do TCC. Dois cliques em um valor mostram o cálculo.</p>
<div class="tw"><table><thead><tr><th>Dia</th><th></th><th>Veículos</th><th>Automóveis</th><th>Motos</th><th>Pesados</th><th>Volume (UCP)</th><th>V15máx (UCP)</th><th>FHP</th></tr></thead><tbody>{res}</tbody></table></div>
<p class="note">A demanda varia até 27% entre os dias (28/10 teve 27% mais veículos que 27/10), e o FHP vai de 0,77 a 0,97: o pico não tem a mesma forma em todos os dias.</p></div>
<div class="card"><h2>Contagem por bloco de 15 minutos</h2><p class="cap">Tabela 2 do TCC. UCP com os fatores do CONTRAN (2022): automóvel 1,00, moto 0,33, pesado 2,00.</p>
<div class="filt">{chips}</div>
<div class="tw"><table><thead><tr><th>Dia</th><th>Bloco</th><th>Automóveis</th><th>Motos</th><th>Pesados</th><th>Total</th><th>UCP</th><th>Taxa de fluxo (UCP/h)</th></tr></thead>
<tbody id="tb">{lin}</tbody></table></div></div>
"""


def aba_diag():
    par = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in PAR)
    lin = "".join(
        f'<tr><td>{b["dia"]}</td><td>{b["bloco"]}</td>{td(fmt(b["F"]), "f-" + bkey(b))}'
        f'{td(fmt(b["x"], 2), "x-" + bkey(b), xcls(b["x"]))}{td(fmt(b["du"], 1), "du-" + bkey(b))}'
        f'{td(fmt(b["x021"], 2), "sens-" + bkey(b))}{td(fmt(b["x050"], 2), "sens-" + bkey(b), xcls(b["x050"]))}{td(fmt(b["xp3"], 2), "sens-" + bkey(b), xcls(b["xp3"]))}</tr>'
        for b in BLOCOS)
    return f"""
<div class="grid2">
<div class="card"><h2>Como a capacidade é calculada</h2><p class="cap">Manual do CONTRAN (2022) e HCM. Dois cliques na fórmula para ver os números.</p>
<div class="formula hot"{info_attr("par")}>C = FS · N · t<sub>v,ef</sub> / t<sub>c</sub> = 1.900 · 3 · 124 / 148 = <b>{fmt(CAP)} UCP/h</b></div>
<div class="formula">x = F / C &nbsp;·&nbsp; F = UCP do bloco × 4</div>
<div class="formula">d<sub>u</sub> = 0,5 · t<sub>c</sub> · (1 − p)² / (1 − mín(1; x) · p), &nbsp;p = t<sub>v,ef</sub> / t<sub>c</sub> = {fmt(P, 3)}</div>
<p class="note">x acima de 1 é possível porque a contagem mede a demanda que chega, a montante da linha de retenção; antes do gargalo o excedente vira fila. A capacidade é uma estimativa teórica, com valores de referência.</p></div>
<div class="card"><h2>Parâmetros adotados</h2><div class="tw"><table class="par"><thead><tr><th>Parâmetro</th><th>Valor</th><th>Origem</th></tr></thead><tbody>{par}</tbody></table></div></div>
</div>
<div class="card"><h2>Grau de saturação, atraso uniforme e sensibilidade</h2><p class="cap">Tabela 4 do TCC e análise de sensibilidade aos fatores de equivalência.
<span class="x-or">Laranja</span>: x de 0,90 a 1,00. <span class="x-red">Vermelho</span>: x acima de 1,00 (nível F pelo HCM).</p>
<div class="tw"><table><thead><tr><th>Dia</th><th>Bloco</th><th>Taxa de fluxo (UCP/h)</th><th>x</th><th>Atraso unif. (s)</th><th>x · moto 0,21</th><th>x · moto 0,50</th><th>x · pesados 3,00</th></tr></thead><tbody>{lin}</tbody></table></div>
<p class="note">O atraso uniforme só considera a fila do vermelho em um ciclo e subestima o atraso perto de x = 1; o atraso do plano atual é medido na simulação.</p></div>
"""


def aba_erro():
    dif = lambda v: ("+" if v > 0 else "−") + str(abs(v))
    lin = "".join(f'<tr><td>{k}</td><td>{C1[k]}</td><td>{C2v[k]}</td><td>{dif(C1[k] - C2v[k])}</td>{td(pct(ERR[k]), "e-" + k)}</tr>' for k in C1)
    lin += f'<tr class="tot"><td>Total</td><td>{T1}</td><td>{T2}</td><td>+{T1 - T2}</td>{td(pct(ERR_TOT), "e-Total")}</tr>'
    W, H, base, Hh, mx = 560, 180, 120, 96, 12.0
    cores = {"Automóveis": "var(--car)", "Motos": "var(--moto)", "Pesados": "var(--pes)", "Total": "var(--or)"}
    vals = [(k, ERR[k], f"{C1[k]} × {C2v[k]}") for k in C1] + [("Total", ERR_TOT, f"{T1} × {T2}")]
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Erro por classe">']
    for g in (0, 5, 10):
        y = base - g / mx * Hh
        s.append(f'<line x1="36" x2="552" y1="{y:.1f}" y2="{y:.1f}" class="grid"/><text x="30" y="{y + 4:.1f}" text-anchor="end" class="ax">{g}%</text>')
    for i, (k, e, sub) in enumerate(vals):
        x = 60 + i * 128; h = e * 100 / mx * Hh
        s.append(f'<rect x="{x}" y="{base - h:.1f}" width="84" height="{h:.1f}" rx="4" fill="{cores[k]}" class="hot"{info_attr("e-" + k)}/>')
        s.append(f'<text x="{x + 42}" y="{base - h - 6:.1f}" text-anchor="middle" class="axb">{pct(e)}</text><text x="{x + 42}" y="{base + 17}" text-anchor="middle" class="axb">{k}</text><text x="{x + 42}" y="{base + 33}" text-anchor="middle" class="ax">{sub}</text>')
    s.append("</svg>")
    tr = "".join(f'<tr><td>{d}</td><td>{t}</td><td>{c}</td><td>{m}</td><td>{h}</td><td>{c + m + h}</td><td>{"sim (bloco 17:30–17:45)" if ok else "não: só ordem de grandeza"}</td></tr>' for d, t, c, m, h, ok in TRECHOS)
    return f"""
<div class="grid2">
<div class="card"><h2>Erro da contagem manual</h2><p class="cap">Contagem original (C1) × recontagem nos vídeos (C2), bloco 28/10, 17:30–17:45.</p>{"".join(s)}</div>
<div class="card"><h2>Resultado por classe</h2><div class="tw"><table><thead><tr><th>Classe</th><th>C1</th><th>C2</th><th>C1 − C2</th><th>Erro</th></tr></thead><tbody>{lin}</tbody></table></div>
<p class="note">E% = |C1 − C2| / C2 × 100. Estimativa de um único bloco: deve ser lida como ordem de grandeza. O bloco de 28/10 das 18:00 às 18:15, com valor inicial incompatível com a capacidade física, foi recontado inteiro e o valor da recontagem foi adotado.</p></div>
</div>
<div class="card"><h2>Recontagem por trecho de 3 minutos</h2><p class="cap">Trechos sorteados com semente fixa, um por dia. Só o bloco 28/10 17:30–17:45 tem contagem original comparável.</p>
<div class="tw"><table><thead><tr><th>Dia</th><th>Trecho</th><th>Automóveis</th><th>Motos</th><th>Pesados</th><th>Total</th><th>Entra no erro?</th></tr></thead><tbody>{tr}</tbody></table></div></div>
"""


def aba_sim():
    c0 = "".join(
        f'<tr><td>{BLOCOS_SIM[b]}</td><td>{fmt(DEMANDA[b])}</td>' + "".join(
            td(f'{fmt(SIM[("C0", b)][k]["m"], MET[k][3])} <small>± {fmt(SIM[("C0", b)][k]["sd"], MET[k][3])}</small>', f"s-C0-{b}-{k}")
            for k in ("at", "fm", "fx", "pv", "ve")) + "</tr>" for b in (1, 2, 3, 4))
    cards = ""
    for cen, (nome, verde) in CENARIOS.items():
        cap = cap_de(verde)
        cards += (f'<div class="sc hot"{info_attr("cen-" + cen)}><div><b class="tag tag-{cen}">{cen}</b> {nome}</div>'
                  f'<dl><dt>Verde</dt><dd>{verde} s</dd><dt>Vermelho</dt><dd>{CICLO - verde - AMARELO} s</dd>'
                  f'<dt>Capacidade</dt><dd>{fmt(cap)} UCP/h</dd><dt>x crítico</dt><dd>{fmt(CRIT["F"] / cap, 2)}</dd></dl></div>')
    vr = ""
    for b in (3, 4):
        for cen in ("C1", "C2"):
            cells = ""
            for k in ("at", "fm", "fx", "pv", "ve"):
                v, sep = var(cen, b, k)
                cells += td(pct(v, 1, True) + ("*" if sep else ""), f"v-{cen}-{b}-{k}", "sig" if sep else "ns")
            vr += f'<tr><td>{BLOCOS_SIM[b]}</td><td><b class="tag tag-{cen}">{cen}</b></td>{cells}</tr>'
    leg = '<div class="leg"><span><i style="background:var(--c0)"></i>C0 · 125 s</span><span><i style="background:var(--c1)"></i>C1 · 131 s</span><span><i style="background:var(--c2)"></i>C2 · 137 s</span><span><i class="tk"></i>IC de 95%</span></div>'
    return f"""
<div class="card"><h2>Plano atual (C0) na simulação – 28/10</h2><p class="cap">PTV Vissim, cada bloco de 15 min simulado separadamente (600 s, aquecimento de 148 s), 10 replicações. Média ± desvio padrão.</p>
<div class="g57"><div class="c0c">{svg_c0()}</div>
<div class="tw"><table class="cmp"><thead><tr><th>Bloco</th><th>Demanda (veíc./h)</th><th>Atraso (s)</th><th>Fila média (m)</th><th>Fila máx. (m)</th><th>Paradas/veíc.</th><th>Velocidade (km/h)</th></tr></thead><tbody>{c0}</tbody></table>
<p class="note">A fila máxima encosta no limite de cerca de 320 m do contador em três blocos: nesses casos, fila média e máxima são limites inferiores.</p></div></div></div>
<div class="card"><h2>Cenários: o ciclo fica em 148 s, o verde cresce e o vermelho encolhe</h2><p class="cap">Dois cliques em um cenário para ver o cálculo da capacidade e do vermelho restante.</p>
{ciclo_bar("C0")}{ciclo_bar("C1")}{ciclo_bar("C2")}
<div class="scs">{cards}</div></div>
<div class="grid2">
<div class="card"><h2>Atraso médio por cenário</h2><p class="cap">Blocos de maior demanda. Barras: média; traços: IC de 95%.</p>{svg_cen("at", 25, 5, "Atraso médio por cenário")}{leg}</div>
<div class="card"><h2>Fila média por cenário</h2><p class="cap">Limite inferior quando a fila encosta em ~320 m.</p>{svg_cen("fm", 175, 25, "Fila média por cenário")}{leg}</div>
</div>
<div class="grid2">
<div class="card"><h2>Velocidade média por cenário</h2><p class="cap">Sobe de 36,6 para 43,4 (C1) e 51,0 km/h (C2) às 18:00.</p>{svg_cen("ve", 60, 10, "Velocidade por cenário")}{leg}</div>
<div class="card"><h2>Variação em relação ao plano atual</h2><p class="cap">Tabela 8 do TCC. <b>*</b> = IC de 95% não se sobrepõem (diferença efetiva).</p>
<div class="tw"><table><thead><tr><th>Bloco</th><th></th><th>Atraso</th><th>Fila média</th><th>Fila máx.</th><th>Paradas</th><th>Velocidade</th></tr></thead><tbody>{vr}</tbody></table></div>
<p class="note">A fila máxima quase não muda com C1: continua alcançando ~320 m em 9 de 10 replicações. Com C2 só se afasta do limite às 18:15.</p></div>
</div>
<div class="card"><h2>Cada replicação</h2><p class="cap">Atraso médio de cada uma das 10 replicações (sementes 42 a 51); traço = média. Mostra a variação entre as rodadas.</p>{svg_rodadas()}</div>
<div class="card warn"><h2>O que o ganho custa</h2>
<div class="imp">
 <div class="hot"{info_attr("imp-38")}><b>≈ 38</b><span>UCP/h por segundo de verde: +231 (C1) e +462 (C2)</span></div>
 <div class="hot"{info_attr("imp-ped")}><b>~10 s</b><span>para um pedestre cruzar só as 3 faixas, contra 8 s restantes em C2</span></div>
 <div class="hot"{info_attr("imp-139")}><b>139 s</b><span>de verde efetivo para levar x a 0,90: nem C2 chega lá</span></div>
</div>
<p class="note">C1 é a alternativa de menor risco; C2, referência do possível se os demais tempos permitirem. O modelo não foi calibrado nem validado com medidas de campo: os resultados valem como comparação entre cenários.</p></div>
"""


def galeria(fotos):
    return '<div class="gal">' + "".join(
        f'<figure class="ph" tabindex="0" data-src="{escape(src)}" data-cap="{escape(t)}: {escape(d)}"><img src="{escape(src)}" alt="{escape(t)}" loading="lazy">'
        f'<figcaption><b>{escape(t)}</b><span>{escape(d)}</span></figcaption></figure>' for src, t, d in fotos) + "</div>"


def aba_fotos():
    return f"""
<div class="card"><h2>Coleta de campo</h2><p class="cap">Filmagem de 27, 28 e 29/10/2026, das 17:30 às 18:30. Clique em uma foto para ampliar.</p>{galeria(FOTOS_COLETA)}</div>
<div class="card"><h2>Simulação no PTV Vissim</h2><p class="cap">Capturas de tela do modelo construído para o TCC. Clique em uma foto para ampliar.</p>{galeria(FOTOS_SIM)}</div>
"""


def aba_docs():
    itens = []
    for i, (dia, sem, arq) in enumerate(DOCUMENTOS):
        url = escape(quote(arq)); tit = f"Contagem de {dia} ({sem.lower()})"
        r = next(x for x in RESUMO if x["dia"] == dia)
        itens.append(f'<li class="doc"><div><div class="doc-t">{escape(tit)}</div><div class="doc-m">4 blocos de 15 min, 17:30–18:30 · {fmt(r["tot"])} veículos</div></div>'
                     f'<div class="doc-a"><button class="btn" data-doc="{url}" data-t="{escape(tit)}" aria-pressed="{"true" if i == 0 else "false"}">Ver aqui</button>'
                     f'<a class="btn" href="{url}" target="_blank" rel="noopener">Abrir</a><a class="btn" href="{url}" download>Baixar</a></div></li>')
    return f"""
<div class="card"><h2>Fichas da contagem manual</h2><p class="cap">Fichas preenchidas à mão durante a contagem pelos vídeos, escaneadas em PDF. Cada página é um bloco de 15 minutos.</p>
<ul class="docs">{"".join(itens)}</ul></div>
<div class="card"><h2 id="doc-tit">Visualização</h2><p class="cap">Se o PDF não aparecer abaixo (comum no celular), use Abrir ou Baixar.</p>
<iframe class="viewer" id="doc-view" title="Ficha de contagem em PDF"></iframe></div>
"""


CSS = """
:root{--bg:#f3f6f9;--card:#fff;--tx:#14202b;--mut:#5b6b7a;--bd:#e1e7ee;--grid:#e8edf2;--navy:#0b2a43;
--car:#338ced;--moto:#e76624;--pes:#00a888;--or:#e9a820;--rd:#c8443b;--c0:#5b6b7a;--c1:#e9a820;--c2:#1f8a5b;--sky:#eef3f7}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--tx);font:15px/1.5 "Segoe UI",system-ui,-apple-system,Roboto,sans-serif}
.top{background:var(--navy);color:#fff}
.top .wrap{padding:26px 20px 20px}
.dots{display:flex;gap:7px;margin-bottom:12px}.dots i{width:12px;height:12px;border-radius:50%;display:block}
.eyebrow{font-size:12px;letter-spacing:.08em;text-transform:uppercase;font-weight:700;color:var(--mut)}
.top .eyebrow{color:#9fb6c9}
h1{font:700 30px/1.2 Cambria,Georgia,serif;margin:6px 0 6px}
.sub{color:#c9d6e2;margin:0 0 14px;max-width:820px}
.facts{display:flex;flex-wrap:wrap;gap:8px}.facts span{background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.18);border-radius:999px;padding:4px 12px;font-size:13px}
.wrap{max-width:1180px;margin:0 auto;padding:0 20px}
.tabs{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--bd);box-shadow:0 1px 6px rgba(11,42,67,.06)}
.tabs .wrap{display:flex;gap:2px;overflow-x:auto}
.tab{background:none;border:0;color:var(--mut);padding:14px 14px 12px;font:600 14px inherit;font-family:inherit;cursor:pointer;border-bottom:3px solid transparent;white-space:nowrap}
.tab:hover{color:var(--tx)}.tab[aria-selected=true]{color:var(--navy);border-color:var(--navy)}
main{padding:20px 0 48px}
.hint{display:flex;align-items:center;gap:10px;background:#fff8e6;border:1px solid #f3dca2;color:#6b5200;border-radius:10px;padding:9px 14px;font-size:14px;margin-bottom:16px}
.hint b{background:#e9a820;color:#fff;border-radius:50%;width:22px;height:22px;display:inline-grid;place-items:center;font-size:13px;flex:none}
.panel[hidden]{display:none}
.card{background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:18px 20px;margin-bottom:16px;box-shadow:0 1px 2px rgba(11,42,67,.04)}
h2{font:700 18px/1.3 Cambria,Georgia,serif;margin:0 0 3px;color:var(--navy)}
.cap{color:var(--mut);font-size:13.5px;margin:0 0 12px}.note{color:var(--mut);font-size:13px;margin:10px 0 0}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}.grid2>.card{margin-bottom:16px}
.g57{display:block}.c0c{max-width:620px;margin:0 auto 10px}@media(max-width:860px){.g57{grid-template-columns:1fr}}
.kpi-v.sm{font-size:24px;line-height:1.25}
@media(max-width:860px){.grid2{grid-template-columns:1fr}}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:12px;margin-bottom:16px}
.kpi{background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:14px 16px}
.kpi-v{font:700 30px/1.1 Cambria,Georgia,serif;color:var(--navy)}.kpi-l{font-weight:600;margin-top:6px;font-size:14px}.kpi-s{color:var(--mut);font-size:12.5px}
.q{background:var(--navy);color:#fff;border:0}.q .eyebrow{color:#9fb6c9}.big{font:600 20px/1.4 Cambria,Georgia,serif;margin:8px 0 0}
.msgs{margin:8px 0 0;padding-left:18px}.msgs li{margin:6px 0}
svg{width:100%;height:auto;display:block}
.ax{fill:var(--mut);font-size:12px}.axb{fill:var(--tx);font-size:12.5px;font-weight:600}.val{fill:var(--tx);font-size:11.5px;font-weight:600}
.grid{stroke:var(--grid)}.ref-or{stroke:var(--or);stroke-dasharray:6 4;stroke-width:1.5}.ref-rd{stroke:var(--rd);stroke-dasharray:6 4;stroke-width:1.5}.ref-t{fill:var(--mut);font-size:11.5px}
.tick{stroke:#1b1f23;stroke-width:3}.err{stroke:#1b1f23;stroke-width:1.6}.mean{stroke:#1b1f23;stroke-width:3}
.leg{display:flex;flex-wrap:wrap;gap:16px;font-size:13px;color:var(--mut);margin-top:8px}
.leg i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}.leg i.tk{height:3px;width:16px;border-radius:0;background:#1b1f23;vertical-align:3px}
.filt{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px}
.chip,.btn{border:1px solid var(--bd);background:var(--card);color:var(--tx);border-radius:999px;padding:6px 14px;font:inherit;font-size:13px;cursor:pointer;text-decoration:none}
.chip[aria-pressed=true],.btn[aria-pressed=true]{background:var(--navy);border-color:var(--navy);color:#fff}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{padding:8px 10px;border-bottom:1px solid var(--bd);text-align:right;white-space:nowrap}
th{color:var(--mut);font-weight:600;font-size:12.5px;background:var(--sky)}
th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){text-align:left}
.par td,.par th{text-align:left;white-space:normal}
table.cmp th,table.cmp td{padding:7px 7px;font-size:13.5px}tr.tot td{font-weight:700}td small{color:var(--mut)}
.x-or{color:#a86f00;font-weight:700}.x-red{color:var(--rd);font-weight:700}
td.sig{color:var(--c2);font-weight:700}td.ns{color:var(--mut)}
.hot{cursor:pointer;outline:none}
span.hot{border-bottom:1px dotted #b8c3ce}span.hot:hover,span.hot:focus{background:#fff3cf;border-color:var(--or)}
rect.hot:hover,circle.hot:hover,rect.hot:focus{filter:brightness(1.12);stroke:#1b1f23;stroke-width:1.5}
.kpi.hot:hover,.kpi.hot:focus,.sc.hot:hover,.cyc.hot:hover,.imp .hot:hover,.formula.hot:hover{box-shadow:0 0 0 2px var(--or)}
.formula{background:var(--sky);border-radius:10px;padding:10px 14px;margin:8px 0;font:15px/1.5 Cambria,Georgia,serif}
.cyc{display:grid;grid-template-columns:170px 1fr;align-items:center;gap:12px;margin:8px 0;padding:4px;border-radius:10px}
.cyc-l{font-size:14px}.cyc-b{display:flex;height:30px;border-radius:8px;overflow:hidden;font-size:12.5px;font-weight:700;color:#fff}
.cyc-b span{display:flex;align-items:center;justify-content:center;white-space:nowrap}
.cyc-b .g{background:var(--c2)}.cyc-b .y{background:var(--or)}.cyc-b .r{background:var(--rd)}
.tag{display:inline-block;border-radius:6px;padding:1px 8px;margin-right:6px;color:#fff;font-size:12.5px}
.tag-C0{background:var(--c0)}.tag-C1{background:var(--c1)}.tag-C2{background:var(--c2)}
.scs{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:14px}@media(max-width:760px){.scs{grid-template-columns:1fr}}
.sc{background:var(--sky);border-radius:12px;padding:12px 14px}
.sc dl{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;margin:8px 0 0;font-size:14px}.sc dt{color:var(--mut)}.sc dd{margin:0;font-weight:700;text-align:right}
.warn{border-left:5px solid var(--rd)}
.imp{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:8px}@media(max-width:760px){.imp{grid-template-columns:1fr}}
.imp>div{background:var(--sky);border-radius:12px;padding:12px 14px}.imp b{display:block;font:700 28px/1.1 Cambria,Georgia,serif;color:var(--rd)}.imp span{font-size:13.5px;color:var(--tx)}
.gal{display:grid;grid-template-columns:repeat(2,1fr);gap:16px}@media(max-width:760px){.gal{grid-template-columns:1fr}}
.ph{margin:0;background:var(--sky);border-radius:12px;overflow:hidden;cursor:zoom-in;border:1px solid var(--bd)}
.ph img{display:block;width:100%;height:290px;object-fit:contain;background:#16232f;transition:transform .25s}.ph:hover img{transform:scale(1.02)}
.ph figcaption{padding:10px 14px 12px;font-size:13.5px}.ph figcaption b{display:block;color:var(--navy)}.ph figcaption span{color:var(--mut)}
.docs{list-style:none;margin:12px 0 0;padding:0}
.doc{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;padding:12px 0;border-top:1px solid var(--bd)}
.doc-t{font-weight:600}.doc-m{color:var(--mut);font-size:13px}.doc-a{display:flex;gap:6px;flex-wrap:wrap}
.viewer{display:block;width:100%;height:78vh;min-height:460px;border:1px solid var(--bd);border-radius:10px;background:var(--sky)}
footer{color:var(--mut);font-size:12.5px;padding:8px 0 30px}
.pop{position:fixed;z-index:50;width:min(380px,calc(100vw - 24px));background:#fff;border:1px solid var(--bd);border-top:4px solid var(--or);border-radius:12px;box-shadow:0 14px 40px rgba(11,42,67,.25);padding:12px 14px 12px;font-size:13.5px;animation:pi .14s ease-out}
@keyframes pi{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
.pop[hidden]{display:none}.pop h3{font:700 15px/1.3 Cambria,Georgia,serif;margin:0 26px 6px 0;color:var(--navy)}
.pop .x{position:absolute;top:6px;right:8px;border:0;background:none;font-size:20px;line-height:1;color:var(--mut);cursor:pointer}
.pop .lb{font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--mut);margin-top:6px}
.pop .fm{background:var(--sky);border-radius:8px;padding:6px 9px;margin-top:3px;font-family:Consolas,"Cascadia Mono",monospace;font-size:12.5px;white-space:normal}
.pop .fm.c{background:#fff3cf}.pop p{margin:8px 0 0;color:var(--tx)}.pop .src{color:var(--mut);font-size:12px;margin-top:8px}
.lbx{position:fixed;inset:0;z-index:60;background:rgba(5,15,25,.88);display:flex;flex-direction:column;align-items:center;justify-content:center;padding:24px}
.lbx[hidden]{display:none}.lbx img{max-width:96vw;max-height:80vh;border-radius:8px;box-shadow:0 10px 40px rgba(0,0,0,.5)}
.lbx p{color:#e6edf3;max-width:900px;text-align:center;font-size:14.5px;margin:14px 0 0}
.lbx button{position:absolute;top:14px;right:18px;background:none;border:0;color:#fff;font-size:34px;cursor:pointer}
"""

JS = r"""
const INFO=__INFO__;
const tabs=[...document.querySelectorAll('.tab')],panels=[...document.querySelectorAll('.panel')];
function abrir(id,push){tabs.forEach(t=>t.setAttribute('aria-selected',t.dataset.p===id));panels.forEach(p=>p.hidden=p.id!==id);
 if(push)history.replaceState(null,'','#'+id);fechar();if(id==='documentos')docInit();}
tabs.forEach(t=>t.addEventListener('click',()=>abrir(t.dataset.p,true)));
const ini=location.hash.slice(1);if(ini&&document.getElementById(ini))abrir(ini,false);
const chips=[...document.querySelectorAll('.chip')],linhas=[...document.querySelectorAll('#tb tr')];
chips.forEach(c=>c.addEventListener('click',()=>{chips.forEach(o=>o.setAttribute('aria-pressed',o===c));
 linhas.forEach(l=>l.hidden=c.dataset.d!=='todos'&&l.dataset.d!==c.dataset.d);}));
// ----- janelinha (duplo clique)
const pop=document.getElementById('pop');
function esc(s){return String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
function mostrar(el,x,y){const d=INFO[el.dataset.i];if(!d)return;
 let h='<button class="x" aria-label="Fechar">×</button><h3>'+esc(d.t)+'</h3>';
 if(d.f)h+='<div class="lb">Fórmula</div><div class="fm">'+esc(d.f)+'</div>';
 if(d.c)h+='<div class="lb">Cálculo</div><div class="fm c">'+esc(d.c)+'</div>';
 if(d.d)h+='<p>'+esc(d.d)+'</p>';if(d.s)h+='<div class="src">'+esc(d.s)+'</div>';
 pop.innerHTML=h;pop.hidden=false;pop.querySelector('.x').onclick=fechar;
 const r=pop.getBoundingClientRect(),W=innerWidth,H=innerHeight;
 if(x==null){const b=el.getBoundingClientRect();x=b.left;y=b.bottom;}
 let L=x+14,T=y+14;if(L+r.width>W-8)L=Math.max(8,x-r.width-14);if(T+r.height>H-8)T=Math.max(8,y-r.height-14);
 pop.style.left=L+'px';pop.style.top=T+'px';}
function fechar(){pop.hidden=true;}
document.addEventListener('dblclick',e=>{const el=e.target.closest('[data-i]');if(!el)return;
 const s=getSelection();if(s)s.removeAllRanges();mostrar(el,e.clientX,e.clientY);});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){fechar();fecharLb();}
 if(e.key==='Enter'){const el=document.activeElement;if(el&&el.dataset&&el.dataset.i)mostrar(el);else if(el&&el.classList.contains('ph'))abrirLb(el);}});
document.addEventListener('mousedown',e=>{if(!pop.hidden&&!pop.contains(e.target)&&!e.target.closest('[data-i]'))fechar();});
addEventListener('scroll',()=>{if(!pop.hidden)fechar();},{passive:true});
// ----- fotos
const lb=document.getElementById('lb'),lbi=lb.querySelector('img'),lbp=lb.querySelector('p');
function abrirLb(f){lbi.src=f.dataset.src;lbi.alt=f.dataset.cap;lbp.textContent=f.dataset.cap;lb.hidden=false;}
function fecharLb(){lb.hidden=true;}
document.querySelectorAll('.ph').forEach(f=>f.addEventListener('click',()=>abrirLb(f)));
lb.addEventListener('click',e=>{if(e.target!==lbi)fecharLb();});
// ----- documentos
const dbtn=[...document.querySelectorAll('.btn[data-doc]')],dview=document.getElementById('doc-view'),dtit=document.getElementById('doc-tit');
function verDoc(b){dbtn.forEach(o=>o.setAttribute('aria-pressed',o===b));dview.src=b.dataset.doc;dtit.textContent=b.dataset.t;}
dbtn.forEach(b=>b.addEventListener('click',()=>verDoc(b)));
function docInit(){if(dview&&!dview.getAttribute('src')&&dbtn.length)verDoc(dbtn.find(b=>b.getAttribute('aria-pressed')==='true')||dbtn[0]);}
"""


def pagina():
    abas = [("visao", "Visão geral", aba_visao()), ("contagens", "Contagens", aba_contagens()),
            ("diagnostico", "Diagnóstico", aba_diag()), ("erro", "Erro da contagem", aba_erro()),
            ("simulacao", "Simulação", aba_sim()), ("fotos", "Fotos", aba_fotos()), ("documentos", "Documentos", aba_docs())]
    tabs = "".join(f'<button class="tab" role="tab" data-p="{i}" aria-selected="{"true" if n == 0 else "false"}">{t}</button>' for n, (i, t, _) in enumerate(abas))
    secs = "".join(f'<section class="panel" id="{i}"{"" if n == 0 else " hidden"}>{c}</section>' for n, (i, _, c) in enumerate(abas))
    js = JS.replace("__INFO__", json.dumps(INFO, ensure_ascii=False))
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Painel do TCC – Av. Carlos Cunha, sentido Centro</title>
<meta name="description" content="Contagem classificada, diagnóstico e microssimulação no PTV Vissim da aproximação em sentido Centro da Av. Carlos Cunha (São Luís, MA).">
<style>{CSS}</style></head><body>
<header class="top"><div class="wrap">
<div class="dots"><i style="background:#c8443b"></i><i style="background:#e9a820"></i><i style="background:#1f8a5b"></i></div>
<div class="eyebrow">TCC · BICT/UFMA · Alessandro França Ramos · Orientadora: Profa. Dra. Zila Maria Garcia Mascarenhas</div>
<h1>Tempo de verde, atraso e fila na Av. Carlos Cunha</h1>
<p class="sub">Aproximação em sentido Centro, no cruzamento do São Luís Shopping, em São Luís (MA): contagem classificada em vídeo, diagnóstico analítico e microssimulação no PTV Vissim.</p>
<div class="facts"><span>27 a 29/10/2026 · 17:30–18:30</span><span>3 faixas</span><span>ciclo 148 s · verde 125 s · vermelho 20 s</span><span>10 replicações por cenário</span></div>
</div></header>
<nav class="tabs" role="tablist"><div class="wrap">{tabs}</div></nav>
<main class="wrap">
<div class="hint"><b>i</b><span>Dê <strong>dois cliques</strong> em qualquer número, barra ou cartão para abrir uma janelinha com a fórmula, o cálculo e a explicação.</span></div>
{secs}
<footer>Valores da versão v15 do TCC (dezembro de 2026). Fluxo de saturação e tempo perdido são valores de referência do HCM; o modelo não foi calibrado nem validado com medidas de campo, e os resultados valem como comparação entre cenários.</footer>
</main>
<div class="pop" id="pop" role="dialog" aria-live="polite" hidden></div>
<div class="lbx" id="lb" hidden><button aria-label="Fechar">×</button><img alt=""><p></p></div>
<script>{js}</script></body></html>"""


if __name__ == "__main__":
    destino = Path(__file__).with_name("index.html")
    destino.write_text(pagina(), encoding="utf-8")
    print(f"Painel gerado em {destino} ({len(INFO)} janelinhas de explicação)")
