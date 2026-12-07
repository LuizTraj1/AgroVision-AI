import csv
import json

from pathlib import Path

import numpy as np

from sklearn.metrics import accuracy_score, f1_score


RESULTS = Path("results")
SAIDA = RESULTS / "comparacao_10_20_epocas"

EXPERIMENTOS = {
    "E1": "baseline",
    "E4": "augmentation_finetuning",
}

EPOCAS = [10, 20]
N_BINS = 10


def ler_csv(caminho):

    with caminho.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def ler_json(caminho):

    return json.loads(
        caminho.read_text(encoding="utf-8")
    )


def indexar(registros):

    indice = {
        str(Path(r["caminho"]).resolve()): r
        for r in registros
    }

    assert len(indice) == len(registros)

    return indice


def carregar_classes(experimento, epocas):

    raiz = (
        "experimentos"
        if epocas == 10
        else "experimentos_20_epocas"
    )

    config = ler_json(
        RESULTS / raiz / experimento
        / "seed_42" / "configuracao.json"
    )

    assert config["epocas"] == epocas
    assert config["semente"] == 42

    return config["classes"]


def probabilidades(registro, classes):

    dados = json.loads(
        registro["probabilidades_json"]
    )

    if isinstance(dados, dict):

        if set(dados) == set(classes):

            dados = [dados[c] for c in classes]

        else:

            assert set(dados) == {
                str(i) for i in range(len(classes))
            }

            dados = [
                dados[str(i)]
                for i in range(len(classes))
            ]

    valores = np.asarray(dados, dtype=float)

    assert valores.shape == (len(classes),)
    assert np.all(np.isfinite(valores))
    assert np.all(valores >= 0)
    assert abs(valores.sum() - 1) < 0.001

    return valores


def calcular_ece(confiancas, acertos):

    confiancas = np.asarray(confiancas)
    acertos = np.asarray(acertos)

    assert np.all(confiancas >= 0)
    assert np.all(confiancas <= 1)

    indices = np.minimum(
        (confiancas * N_BINS).astype(int),
        N_BINS - 1
    )

    ece = 0.0

    for i in range(N_BINS):

        mascara = indices == i

        if mascara.any():

            ece += mascara.mean() * abs(
                acertos[mascara].mean()
                - confiancas[mascara].mean()
            )

    return float(ece)


def calcular_metricas(y_true, y_pred):

    return {
        "acuracia": accuracy_score(y_true, y_pred),

        "f1_macro": f1_score(
            y_true,
            y_pred,
            labels=sorted(set(y_true)),
            average="macro",
            zero_division=0
        )
    }


def grupo(classe):

    return classe.split("___", 1)[0]


identificadores = {}

for epocas in EPOCAS:

    raiz = (
        "avaliacao_identificacao_vegetal"
        if epocas == 10
        else "avaliacao_identificacao_vegetal_20_epocas"
    )

    registros = ler_csv(
        RESULTS / raiz / "seed_42" / "predicoes.csv"
    )

    externos = [
        r for r in registros
        if r["conjunto"] == "externo"
    ]

    assert len(externos) == 222

    identificadores[epocas] = indexar(externos)


assert (
    identificadores[10].keys()
    == identificadores[20].keys()
)

for caminho in identificadores[10]:

    assert (
        identificadores[10][caminho]["grupo_verdadeiro"]
        == identificadores[20][caminho]["grupo_verdadeiro"]
    )


calibracao = []
hierarquia = []

for codigo, experimento in EXPERIMENTOS.items():

    classes = carregar_classes(experimento, 10)

    assert classes == carregar_classes(
        experimento, 20
    )

    assert len(classes) == 38

    grupos = {}

    for i, classe in enumerate(classes):

        grupos.setdefault(
            grupo(classe), []
        ).append(i)

    assert len(grupos) == 14

    modelos = {}

    for epocas in EPOCAS:

        raiz = (
            "probabilidades_completas"
            if epocas == 10
            else "probabilidades_completas_20_epocas"
        )

        registros = ler_csv(
            RESULTS / raiz / experimento
            / "seed_42" / "predicoes_externo.csv"
        )

        assert len(registros) == 222

        modelos[epocas] = indexar(registros)

    assert modelos[10].keys() == modelos[20].keys()

    assert (
        modelos[10].keys()
        == identificadores[10].keys()
    )

    for letra in ["A", "B", "C"]:

        cenario = f"externo_{letra}"

        caminhos = list(indexar(ler_csv(
            RESULTS / "manifestos_avaliacao"
            / f"{cenario}.csv"
        )))

        assert len(caminhos) == {
            "A": 83,
            "B": 113,
            "C": 222
        }[letra]

        print("\n" + "=" * 65)
        print(codigo, cenario)
        print("=" * 65)

        for epocas in EPOCAS:

            registros = [
                modelos[epocas][c]
                for c in caminhos
            ]

            y_true = np.array([
                int(r["indice_verdadeiro"])
                for r in registros
            ])

            assert all(
                modelos[10][c]["indice_verdadeiro"]
                == modelos[20][c]["indice_verdadeiro"]
                for c in caminhos
            )

            y_pred = np.array([
                int(r["indice_previsto"])
                for r in registros
            ])

            probs = [
                probabilidades(r, classes)
                for r in registros
            ]

            assert np.array_equal(
                np.argmax(probs, axis=1),
                y_pred
            )

            confiancas = np.array([
                float(r["confianca_top1"])
                for r in registros
            ])

            acertos = y_true == y_pred

            alta = confiancas >= 0.90

            taxa_erro_alta = (
                float((~acertos[alta]).mean())
                if alta.any()
                else None
            )

            ece = calcular_ece(
                confiancas, acertos
            )

            calibracao.append({
                "codigo": codigo,
                "cenario": cenario,
                "semente": 42,
                "epocas": epocas,
                "n_imagens": len(registros),
                "n_bins": N_BINS,
                "ece": ece,
                "acuracia": float(acertos.mean()),
                "confianca_media": float(
                    confiancas.mean()
                ),
                "n_alta_confianca": int(alta.sum()),
                "erros_alta_confianca": int(
                    (~acertos[alta]).sum()
                ),
                "taxa_erro_alta_confianca":
                    taxa_erro_alta,
            })

            print(
                f"\nCALIBRACAO | {epocas} epocas"
            )

            print(f"ECE: {ece * 100:.4f}%")

            print(
                f"Erros com confianca >= 90%: "
                f"{(~acertos[alta]).sum()}"
                f"/{alta.sum()}"
            )

            if taxa_erro_alta is not None:

                print(
                    f"Taxa de erro: "
                    f"{taxa_erro_alta * 100:.4f}%"
                )

            for epocas_e5 in EPOCAS:

                previsoes = []

                for caminho, p in zip(
                    caminhos, probs
                ):

                    grupo_previsto = (
                        identificadores[epocas_e5]
                        [caminho]["grupo_previsto"]
                    )

                    assert grupo_previsto in grupos

                    candidatos = grupos[
                        grupo_previsto
                    ]

                    escolhido = max(
                        candidatos,
                        key=lambda i: p[i]
                    )

                    previsoes.append(escolhido)

                metricas = calcular_metricas(
                    y_true, previsoes
                )

                hierarquia.append({
                    "codigo": codigo,
                    "cenario": cenario,
                    "semente": 42,
                    "epocas_foliar": epocas,
                    "epocas_e5": epocas_e5,
                    "n_imagens": len(y_true),
                    **metricas
                })

                print(
                    f"HIERARQUIA | "
                    f"{codigo}-{epocas} + "
                    f"E5-{epocas_e5} | "
                    f"Acc: "
                    f"{metricas['acuracia'] * 100:.4f}% | "
                    f"F1: "
                    f"{metricas['f1_macro'] * 100:.4f}%"
                )


def salvar(nome, registros):

    with (SAIDA / nome).open(
        "x", encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=list(registros[0])
        )

        writer.writeheader()
        writer.writerows(registros)


assert len(calibracao) == 12
assert len(hierarquia) == 24

for nome in [
    "comparacao_calibracao_10_bins.csv",
    "comparacao_hierarquica_10_bins.csv"
]:

    assert not (SAIDA / nome).exists()

salvar(
    "comparacao_calibracao_10_bins.csv",
    calibracao
)

salvar(
    "comparacao_hierarquica_10_bins.csv",
    hierarquia
)

print("\n" + "=" * 65)
print("ANALISE COMPLEMENTAR CONCLUIDA")
print("Avaliacoes de calibracao:", len(calibracao))
print("Combinacoes hierarquicas:", len(hierarquia))
print("Resultados:", SAIDA)
print("=" * 65)
