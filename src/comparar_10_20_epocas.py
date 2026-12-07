import csv
from pathlib import Path

import numpy as np

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score
)

RESULTS = Path("results")

SAIDA = RESULTS / "comparacao_10_20_epocas"

EXPERIMENTOS = {
    "E1": "baseline",
    "E4": "augmentation_finetuning"
}

SEMENTE = 42


def ler_csv(caminho):
    with caminho.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def indexar(registros):
    indice = {
        str(Path(r["caminho"]).resolve()): r
        for r in registros
    }

    assert len(indice) == len(registros), (
        "Caminhos duplicados nas previsoes"
    )

    return indice


def calcular(registros):

    y_true = [
        int(r["indice_verdadeiro"])
        for r in registros
    ]

    y_pred = [
        int(r["indice_previsto"])
        for r in registros
    ]

    labels = sorted(set(y_true))

    return {
        "acuracia": accuracy_score(y_true, y_pred),

        "precisao_macro": precision_score(
            y_true, y_pred,
            labels=labels,
            average="macro",
            zero_division=0
        ),

        "recall_macro": recall_score(
            y_true, y_pred,
            labels=labels,
            average="macro",
            zero_division=0
        ),

        "f1_macro": f1_score(
            y_true, y_pred,
            labels=labels,
            average="macro",
            zero_division=0
        ),

        "confianca_media": float(np.mean([
            float(r["confianca_top1"])
            for r in registros
        ])),

        "loss": float(np.mean([
            float(r["loss_individual"])
            for r in registros
        ])),

        "acertos": sum(
            a == b for a, b in zip(y_true, y_pred)
        ),

        "n_imagens": len(registros),

        "n_classes": len(labels)
    }


referencias = ler_csv(
    RESULTS / "metricas_avaliacao"
    / "metricas_individuais.csv"
)

manifestos = {
    p.stem.lower(): p
    for p in (
        RESULTS / "manifestos_avaliacao"
    ).glob("*.csv")
}

print("=" * 75)
print("AGROVISION AI - COMPARACAO 10 VS 20 EPOCAS")
print("Semente:", SEMENTE)
print("=" * 75)

print("\nManifestos disponiveis:")

for nome in sorted(manifestos):
    print(" ", nome)

tabela = []
gaps = []

for codigo, experimento in EXPERIMENTOS.items():

    print("\n" + "=" * 75)
    print(codigo, "-", experimento)
    print("=" * 75)

    resultados = {}

    for referencia in referencias:

        if referencia["codigo"] != codigo:
            continue

        if int(referencia["semente"]) != SEMENTE:
            continue

        cenario = referencia["cenario"]
        conjunto = referencia["conjunto"]

        n_esperado = int(referencia["n_imagens"])

        original = ler_csv(
            RESULTS / "predicoes_avaliacao"
            / experimento / "seed_42"
            / f"predicoes_{conjunto}.csv"
        )

        novo = ler_csv(
            RESULTS / "predicoes_avaliacao_20_epocas"
            / experimento / "seed_42"
            / f"predicoes_{conjunto}.csv"
        )

        a = indexar(original)
        b = indexar(novo)

        assert a.keys() == b.keys(), (
            "Conjuntos de imagens diferentes"
        )

        for caminho in a:

            assert (
                a[caminho]["indice_verdadeiro"]
                == b[caminho]["indice_verdadeiro"]
            )

        if n_esperado == len(original):

            caminhos = list(a)

        else:

            manifesto = manifestos.get(
                cenario.lower()
            )

            if manifesto is None:

                manifesto = manifestos.get(
                    "manifesto_" + cenario.lower()
                )

            assert manifesto is not None, (
                f"Manifesto nao identificado: {cenario}"
            )

            caminhos = [
                str(Path(r["caminho"]).resolve())
                for r in ler_csv(manifesto)
            ]

        assert len(caminhos) == n_esperado
        assert len(set(caminhos)) == n_esperado

        assert set(caminhos).issubset(a.keys())

        m10 = calcular([a[c] for c in caminhos])
        m20 = calcular([b[c] for c in caminhos])

        # Validar contra as metricas originais.

        assert m10["n_imagens"] == n_esperado

        assert m10["n_classes"] == int(
            referencia["n_classes"]
        )

        assert m10["acertos"] == int(
            referencia["acertos"]
        )

        for metrica in [
            "acuracia",
            "precisao_macro",
            "recall_macro",
            "f1_macro"
        ]:

            esperado = float(referencia[metrica])

            assert abs(
                m10[metrica] - esperado
            ) < 0.00001, (
                f"Divergencia: {codigo} "
                f"{cenario} {metrica}: "
                f"{m10[metrica]} != {esperado}"
            )

        resultados[cenario] = (m10, m20)

        print("\nCENARIO:", cenario)

        print("Imagens:", n_esperado)
        print("Metricas originais: VALIDADO")

        for metrica in [
            "acuracia",
            "precisao_macro",
            "recall_macro",
            "f1_macro",
            "confianca_media"
        ]:

            v10 = m10[metrica] * 100
            v20 = m20[metrica] * 100

            print(
                f"{metrica:20} | "
                f"{v10:8.4f}% | "
                f"{v20:8.4f}% | "
                f"Delta: {v20-v10:+.4f} p.p."
            )

            tabela.append({
                "codigo": codigo,
                "experimento": experimento,
                "semente": SEMENTE,
                "cenario": cenario,
                "n_imagens": n_esperado,
                "metrica": metrica,
                "valor_10_epocas": v10,
                "valor_20_epocas": v20,
                "delta_pp": v20-v10
            })

        print(
            "Acertos:",
            m10["acertos"],
            "->",
            m20["acertos"]
        )

    for letra in ["A", "B", "C"]:

        interno = f"interno_{letra}"
        externo = f"externo_{letra}"

        if interno not in resultados:
            continue

        if externo not in resultados:
            continue

        i10, i20 = resultados[interno]
        e10, e20 = resultados[externo]

        gap10 = (
            i10["f1_macro"] - e10["f1_macro"]
        ) * 100

        gap20 = (
            i20["f1_macro"] - e20["f1_macro"]
        ) * 100

        print(f"\nGAP DE GENERALIZACAO - {letra}")
        print(f"10 epocas: {gap10:.4f} p.p.")
        print(f"20 epocas: {gap20:.4f} p.p.")
        print(f"Variacao: {gap20-gap10:+.4f} p.p.")

        gaps.append({
            "codigo": codigo,
            "semente": SEMENTE,
            "cenario": letra,
            "gap_10_epocas": gap10,
            "gap_20_epocas": gap20,
            "delta_pp": gap20-gap10
        })


def salvar(caminho, registros):

    assert registros, "Nenhum registro para salvar"

    with caminho.open("x", encoding="utf-8") as f:

        writer = csv.DictWriter(
            f,
            fieldnames=list(registros[0])
        )

        writer.writeheader()
        writer.writerows(registros)


assert tabela

SAIDA.mkdir(parents=True, exist_ok=False)

salvar(SAIDA / "comparacao_metricas.csv", tabela)

if gaps:
    salvar(SAIDA / "comparacao_gaps.csv", gaps)

print("\n" + "=" * 75)
print("COMPARACAO CONCLUIDA")
print("Resultados:", SAIDA)
print("Metricas originais: PRESERVADAS")
print("=" * 75)
