import csv
from pathlib import Path
from statistics import mean, stdev

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

from collections import defaultdict

RESULTS = Path("results")
SAIDA = RESULTS / "graficos_cientificos"

EXPERIMENTOS = ["E1", "E2", "E3", "E4"]

NOMES = [
    "E1 - Baseline",
    "E2 - Augmentation",
    "E3 - Fine-tuning",
    "E4 - Combinado"
]

CORES = [
    "#4477AA",
    "#EE7733",
    "#228833",
    "#AA3377"
]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.labelsize": 11,
    "figure.dpi": 120,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "svg.fonttype": "none"
})


def ler_csv(caminho):
    with caminho.open(
        encoding="utf-8", newline=""
    ) as f:
        return list(csv.DictReader(f))


def salvar(fig, nome):

    for extensao in ["png", "svg"]:

        arquivo = SAIDA / f"{nome}.{extensao}"

        fig.savefig(
            arquivo,
            dpi=300,
            bbox_inches="tight",
            facecolor="white"
        )

        print("Gerado:", arquivo)

    plt.close(fig)


# =====================================================
# CARREGAMENTO DOS RESULTADOS
# =====================================================

historico = ler_csv(
    RESULTS / "consolidacao_treinamento"
    / "historico_completo.csv"
)

avaliacao = ler_csv(
    RESULTS / "metricas_avaliacao"
    / "estatisticas_avaliacao.csv"
)

calibracao = ler_csv(
    RESULTS / "analise_calibracao"
    / "estatisticas_calibracao.csv"
)

erros = ler_csv(
    RESULTS / "analise_erros_classes"
    / "estatisticas_decomposicao_erros.csv"
)

por_classe = ler_csv(
    RESULTS / "analise_erros_classes"
    / "estatisticas_por_classe.csv"
)

matrizes = ler_csv(
    RESULTS / "metricas_avaliacao"
    / "matrizes_confusao.csv"
)

assert len(historico) == 120
assert len(avaliacao) == 40
assert len(calibracao) == 40
assert len(erros) == 24
assert len(por_classe) == 424
assert len(matrizes) == 173280

av = {
    (r["codigo"], r["cenario"]): r
    for r in avaliacao
}

cal = {
    (r["codigo"], r["cenario"]): r
    for r in calibracao
}

err = {
    (r["codigo"], r["cenario"]): r
    for r in erros
}

assert len(av) == 40
assert len(cal) == 40
assert len(err) == 24

SAIDA.mkdir(parents=True, exist_ok=False)

x = np.arange(4)


# =====================================================
# FIGURA 01 - CURVAS DE APRENDIZAGEM
# =====================================================

fig, ax = plt.subplots(figsize=(9, 5.5))

epocas = np.arange(1, 11)

for codigo, nome, cor in zip(
    EXPERIMENTOS, NOMES, CORES
):

    medias = []
    desvios = []

    for epoca in epocas:

        valores = [
            float(r["f1_macro_val"]) * 100
            for r in historico
            if r["codigo"] == codigo
            and int(r["epoca"]) == epoca
        ]

        assert len(valores) == 3

        medias.append(mean(valores))
        desvios.append(stdev(valores))

    medias = np.array(medias)
    desvios = np.array(desvios)

    ax.plot(
        epocas,
        medias,
        marker="o",
        color=cor,
        label=nome,
        linewidth=2
    )

    ax.fill_between(
        epocas,
        medias - desvios,
        medias + desvios,
        color=cor,
        alpha=0.15
    )

ax.set_xlabel("Época")
ax.set_ylabel("F1 Macro de validação (%)")
ax.set_title("Curvas de aprendizagem")
ax.set_xticks(epocas)
ax.grid(axis="y", alpha=0.2)
ax.legend()

salvar(fig, "fig01_curvas_aprendizagem")


# =====================================================
# FIGURA 02 - GENERALIZACAO ENTRE DOMINIOS
# =====================================================

fig, ax = plt.subplots(figsize=(9, 5.5))

for i, (cenario, nome, cor) in enumerate([
    ("interno_A", "PlantVillage", "#4477AA"),
    ("externo_A", "PlantDoc", "#EE7733")
]):

    medias = [
        float(av[(e, cenario)]["f1_macro_media"]) * 100
        for e in EXPERIMENTOS
    ]

    desvios = [
        float(
            av[(e, cenario)]["f1_macro_desvio_padrao"]
        ) * 100
        for e in EXPERIMENTOS
    ]

    barras = ax.bar(
        x + (i - 0.5) * 0.35,
        medias,
        width=0.35,
        yerr=desvios,
        capsize=4,
        color=cor,
        label=nome
    )

    for barra, valor, dp in zip(
        barras, medias, desvios
    ):

        ax.text(
            barra.get_x() + barra.get_width() / 2,
            valor + dp + 1.5,
            f"{valor:.2f}",
            ha="center",
            fontsize=9
        )

ax.set_xticks(x)
ax.set_xticklabels(EXPERIMENTOS)
ax.set_ylim(0, 110)
ax.set_ylabel("F1 Macro (%)")
ax.set_title("Generalização entre domínios - cenário A")
ax.legend()
ax.grid(axis="y", alpha=0.2)

salvar(fig, "fig02_gap_generalizacao")


# =====================================================
# FIGURA 03 - CENARIOS EXTERNOS
# =====================================================

fig, ax = plt.subplots(figsize=(9, 5.5))

for i, (letra, cor) in enumerate(zip(
    ["A", "B", "C"],
    ["#4477AA", "#228833", "#AA3377"]
)):

    cenario = f"externo_{letra}"

    medias = [
        float(av[(e, cenario)]["f1_macro_media"]) * 100
        for e in EXPERIMENTOS
    ]

    desvios = [
        float(
            av[(e, cenario)]["f1_macro_desvio_padrao"]
        ) * 100
        for e in EXPERIMENTOS
    ]

    ax.bar(
        x + (i - 1) * 0.24,
        medias,
        width=0.24,
        yerr=desvios,
        capsize=3,
        color=cor,
        label=f"Cenário {letra}"
    )

ax.set_xticks(x)
ax.set_xticklabels(EXPERIMENTOS)
ax.set_ylim(0, 50)
ax.set_ylabel("F1 Macro (%)")
ax.set_title("Desempenho nos cenários externos")
ax.legend()
ax.grid(axis="y", alpha=0.2)

salvar(fig, "fig03_cenarios_externos")


# =====================================================
# FIGURA 04 - CALIBRACAO
# =====================================================

fig, ax = plt.subplots(figsize=(9, 5.5))

for i, (cenario, nome, cor) in enumerate([
    ("interno_A", "PlantVillage", "#4477AA"),
    ("externo_A", "PlantDoc", "#EE7733")
]):

    medias = [
        float(cal[(e, cenario)]["ece_media"]) * 100
        for e in EXPERIMENTOS
    ]

    desvios = [
        float(cal[(e, cenario)]["ece_dp"]) * 100
        for e in EXPERIMENTOS
    ]

    barras = ax.bar(
        x + (i - 0.5) * 0.35,
        medias,
        width=0.35,
        yerr=desvios,
        capsize=4,
        color=cor,
        label=nome
    )

    for barra, valor, dp in zip(
        barras, medias, desvios
    ):

        ax.text(
            barra.get_x() + barra.get_width() / 2,
            valor + dp + 1,
            f"{valor:.2f}",
            ha="center",
            fontsize=9
        )

ax.set_xticks(x)
ax.set_xticklabels(EXPERIMENTOS)
ax.set_ylim(0, 70)
ax.set_ylabel("ECE (%)")
ax.set_title("Erro de calibração - cenário A")
ax.legend()
ax.grid(axis="y", alpha=0.2)

salvar(fig, "fig04_calibracao")


# =====================================================
# FIGURA 05 - DECOMPOSICAO DOS ERROS
# =====================================================

fig, ax = plt.subplots(figsize=(10, 6))

categorias = [
    (
        "taxa_classificacao_correta_media",
        "Classificação correta",
        "#228833"
    ),
    (
        "taxa_cultura_correta_condicao_errada_media",
        "Cultura correta, condição errada",
        "#DDCC77"
    ),
    (
        "taxa_cultura_errada_media",
        "Cultura errada",
        "#CC6677"
    )
]

rotulos = []
posicoes = []

for i, codigo in enumerate(EXPERIMENTOS):

    for j, (cenario, dominio) in enumerate([
        ("interno_A", "PV"),
        ("externo_A", "PD")
    ]):

        posicao = i * 2.5 + j

        posicoes.append(posicao)
        rotulos.append(f"{codigo}\n{dominio}")

        acumulado = 0

        for k, (campo, nome, cor) in enumerate(
            categorias
        ):

            valor = float(
                err[(codigo, cenario)][campo]
            ) * 100

            ax.bar(
                posicao,
                valor,
                bottom=acumulado,
                color=cor,
                width=0.8,
                label=nome if i == 0 and j == 0 else None
            )

            if valor >= 10:

                ax.text(
                    posicao,
                    acumulado + valor / 2,
                    f"{valor:.1f}%",
                    ha="center",
                    va="center",
                    fontsize=9
                )

            acumulado += valor

        assert abs(acumulado - 100) < 1e-6

ax.set_xticks(posicoes)
ax.set_xticklabels(rotulos)
ax.set_ylim(0, 100)
ax.set_ylabel("Proporção das previsões (%)")
ax.set_title("Decomposição das classificações - cenário A")

ax.legend(
    loc="upper center",
    bbox_to_anchor=(0.5, -0.13),
    ncol=2
)

salvar(fig, "fig05_decomposicao_erros")


# =====================================================
# NOMES DAS CLASSES DO CENARIO A
# =====================================================

nomes_classes = {
    "Apple___Apple_scab": "Maçã - Sarna",
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot":
        "Milho - Mancha cinzenta",
    "Potato___Early_blight": "Batata - Pinta-preta",
    "Potato___Late_blight": "Batata - Requeima",
    "Squash___Powdery_mildew": "Abóbora - Oídio",
    "Tomato___Early_blight": "Tomate - Pinta-preta",
    "Tomato___Septoria_leaf_spot": "Tomate - Septoriose",
    "Tomato___Bacterial_spot":
        "Tomate - Mancha bacteriana",
    "Tomato___Late_blight": "Tomate - Requeima",
    "Tomato___Tomato_mosaic_virus": "Tomate - Mosaico",
    "Grape___Black_rot": "Uva - Podridão negra"
}

indice_classes = {
    (r["codigo"], r["classe"]): r
    for r in por_classe
    if r["cenario"] == "externo_A"
}

assert len(indice_classes) == 44


# =====================================================
# FIGURA 06 - F1 POR CLASSE
# =====================================================

classes = list(nomes_classes)

valores = np.array([
    [
        float(
            indice_classes[(e, classe)]["f1_media"]
        ) * 100
        for e in EXPERIMENTOS
    ]
    for classe in classes
])

fig, ax = plt.subplots(figsize=(8, 8))

imagem = ax.imshow(
    valores,
    cmap="YlGnBu",
    vmin=0,
    vmax=100,
    aspect="auto"
)

ax.set_xticks(np.arange(4))
ax.set_xticklabels(EXPERIMENTOS)

ax.set_yticks(np.arange(len(classes)))
ax.set_yticklabels([
    nomes_classes[c] for c in classes
])

for i in range(len(classes)):

    for j in range(4):

        valor = valores[i, j]

        ax.text(
            j, i,
            f"{valor:.1f}",
            ha="center",
            va="center",
            color="white" if valor > 60 else "black",
            fontsize=10
        )

fig.colorbar(imagem, ax=ax, label="F1 (%)")

ax.set_title("Desempenho por classe - PlantDoc A")

salvar(fig, "fig06_f1_por_classe")


# =====================================================
# FIGURA 07 - MATRIZES DE CONFUSAO
# =====================================================

indices = {
    classe: int(
        indice_classes[("E1", classe)]["indice_classe"]
    )
    for classe in classes
}

assert len(set(indices.values())) == 11

posicao = {
    indices[c]: i
    for i, c in enumerate(classes)
}

# Onze classes de referencia e uma coluna adicional
# para previsoes fora do cenario.

agrupadas = {
    e: np.zeros((11, 12), dtype=int)
    for e in EXPERIMENTOS
}

for r in matrizes:

    if r["cenario"] != "externo_A":
        continue

    codigo = r["codigo"]

    real = int(r["indice_verdadeiro"])
    previsto = int(r["indice_previsto"])
    quantidade = int(r["quantidade"])

    if quantidade == 0:
        continue

    assert real in posicao

    linha = posicao[real]
    coluna = posicao.get(previsto, 11)

    agrupadas[codigo][linha, coluna] += quantidade

rotulos = [
    f"C{i+1:02d}" for i in range(11)
]

for codigo, nome in zip(EXPERIMENTOS, NOMES):

    matriz = agrupadas[codigo]

    assert matriz.sum() == 83 * 3

    suporte = matriz.sum(axis=1, keepdims=True)

    assert np.all(suporte > 0)

    normalizada = matriz / suporte * 100

    fig, ax = plt.subplots(figsize=(12, 8))

    imagem = ax.imshow(
        normalizada,
        cmap="Blues",
        vmin=0,
        vmax=100,
        aspect="auto"
    )

    ax.set_xticks(np.arange(12))
    ax.set_xticklabels(
        rotulos + ["Outras"],
        rotation=45,
        ha="right"
    )

    ax.set_yticks(np.arange(11))
    ax.set_yticklabels([
        f"{rotulos[i]} - {nomes_classes[c]}"
        for i, c in enumerate(classes)
    ])

    for i in range(11):

        for j in range(12):

            valor = normalizada[i, j]

            if valor > 0:

                ax.text(
                    j, i,
                    f"{valor:.1f}",
                    ha="center",
                    va="center",
                    fontsize=8,
                    color=(
                        "white" if valor > 55
                        else "black"
                    )
                )

    fig.colorbar(
        imagem,
        ax=ax,
        label="Percentual por classe de referência"
    )

    ax.set_xlabel("Classe prevista")
    ax.set_ylabel("Classe de referência")

    ax.set_title(
        f"Matriz de confusão - {nome}\n"
        "PlantDoc A - três sementes"
    )

    salvar(
        fig,
        f"fig07_matriz_confusao_{codigo}"
    )


print("\n" + "=" * 65)
print("GERACAO DOS GRAFICOS CONCLUIDA")
print("=" * 65)

print("Diretorio:", SAIDA)
print("Arquivos PNG:", len(list(SAIDA.glob("*.png"))))
print("Arquivos SVG:", len(list(SAIDA.glob("*.svg"))))

print("Nenhum resultado original foi modificado.")
