import csv
import json
import math

from pathlib import Path

from sklearn.metrics import f1_score


RESULTS = Path("results")

SAIDA = (
    RESULTS / "comparacao_10_20_epocas"
    / "comparacao_seletiva.csv"
)

EXPERIMENTOS = {
    "E1": "baseline",
    "E4": "augmentation_finetuning"
}

CENARIOS = {
    "externo_A": 83,
    "externo_B": 113,
    "externo_C": 222
}

EPOCAS = [10, 20]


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


def grupo(classe):

    return classe.split("___", 1)[0]


def ler_probabilidades(registro, classes):

    p = json.loads(
        registro["probabilidades_json"]
    )

    if isinstance(p, dict):

        if set(p) == set(classes):

            p = [p[c] for c in classes]

        else:

            assert set(p) == {
                str(i) for i in range(len(classes))
            }

            p = [
                p[str(i)]
                for i in range(len(classes))
            ]

    p = [float(v) for v in p]

    assert len(p) == len(classes)
    assert all(
        math.isfinite(v) and v >= 0
        for v in p
    )
    assert abs(sum(p) - 1) < 0.001

    return p


def validar(valor, referencia, campo):

    assert abs(valor - float(referencia)) < 0.00001, (
        f"Divergencia em {campo}: "
        f"{valor} != {referencia}"
    )


referencias = {
    (r["codigo"], r["cenario"]): r

    for r in ler_csv(
        RESULTS / "metricas_hierarquicas"
        / "metricas_individuais.csv"
    )

    if int(r["semente"]) == 42
    and r["modo"] == "hierarquico"
}


referencias_complementares = {
    (
        r["codigo"],
        r["cenario"],
        int(r["epocas_foliar"]),
        int(r["epocas_e5"])
    ): r

    for r in ler_csv(
        RESULTS / "comparacao_10_20_epocas"
        / "comparacao_hierarquica_10_bins.csv"
    )
}


identificadores = {}

for epocas in EPOCAS:

    raiz = (
        "avaliacao_identificacao_vegetal"
        if epocas == 10
        else "avaliacao_identificacao_vegetal_20_epocas"
    )

    registros = ler_csv(
        RESULTS / raiz / "seed_42"
        / "predicoes.csv"
    )

    identificadores[epocas] = indexar([
        r for r in registros
        if r["conjunto"] == "externo"
    ])

    assert len(identificadores[epocas]) == 222


assert (
    identificadores[10].keys()
    == identificadores[20].keys()
)


resultados = []


for codigo, experimento in EXPERIMENTOS.items():

    modelos = {}
    classes_por_epoca = {}

    for epocas in EPOCAS:

        raiz_modelo = (
            "experimentos"
            if epocas == 10
            else "experimentos_20_epocas"
        )

        config = ler_json(
            RESULTS / raiz_modelo
            / experimento / "seed_42"
            / "configuracao.json"
        )

        assert config["epocas"] == epocas
        assert config["semente"] == 42

        classes_por_epoca[epocas] = config["classes"]

        raiz_probs = (
            "probabilidades_completas"
            if epocas == 10
            else "probabilidades_completas_20_epocas"
        )

        modelos[epocas] = indexar(ler_csv(
            RESULTS / raiz_probs / experimento
            / "seed_42" / "predicoes_externo.csv"
        ))

        assert len(modelos[epocas]) == 222

    classes = classes_por_epoca[10]

    assert classes == classes_por_epoca[20]
    assert len(classes) == 38

    assert (
        modelos[10].keys()
        == modelos[20].keys()
        == identificadores[10].keys()
    )

    grupos = {}

    for i, classe in enumerate(classes):

        grupos.setdefault(
            grupo(classe), []
        ).append(i)

    assert len(grupos) == 14

    for cenario, quantidade in CENARIOS.items():

        caminhos = list(indexar(ler_csv(
            RESULTS / "manifestos_avaliacao"
            / f"{cenario}.csv"
        )))

        assert len(caminhos) == quantidade

        print("\n" + "=" * 65)
        print(codigo, cenario)
        print("=" * 65)

        for epocas_foliar in EPOCAS:

            for epocas_e5 in EPOCAS:

                total_aceitos = 0
                acertos_aceitos = 0

                corrigidos = 0
                novos_erros = 0

                y_true = []
                y_pred = []

                for caminho in caminhos:

                    r = modelos[
                        epocas_foliar
                    ][caminho]

                    r_e5 = identificadores[
                        epocas_e5
                    ][caminho]

                    verdadeiro = int(
                        r["indice_verdadeiro"]
                    )

                    assert (
                        modelos[10][caminho]["indice_verdadeiro"]
                        == modelos[20][caminho]["indice_verdadeiro"]
                    )

                    direto = int(
                        r["indice_previsto"]
                    )

                    p = ler_probabilidades(
                        r, classes
                    )

                    assert direto == max(
                        range(len(classes)),
                        key=lambda i: p[i]
                    )

                    grupo_direto = grupo(
                        classes[direto]
                    )

                    grupo_e5 = r_e5["grupo_previsto"]

                    candidatos = grupos[grupo_e5]

                    escolhido = max(
                        candidatos,
                        key=lambda i: p[i]
                    )

                    inconclusivo = (
                        grupo_direto != grupo_e5
                        or len(candidatos) == 1
                    )

                    acerto = escolhido == verdadeiro

                    if not inconclusivo:

                        total_aceitos += 1
                        acertos_aceitos += int(acerto)

                    corrigidos += int(
                        direto != verdadeiro
                        and acerto
                    )

                    novos_erros += int(
                        direto == verdadeiro
                        and not acerto
                    )

                    y_true.append(verdadeiro)
                    y_pred.append(escolhido)

                total = len(y_true)

                acuracia = sum(
                    a == b
                    for a, b in zip(y_true, y_pred)
                ) / total

                f1 = f1_score(
                    y_true,
                    y_pred,
                    labels=sorted(set(y_true)),
                    average="macro",
                    zero_division=0
                )

                cobertura = total_aceitos / total

                seletiva = (
                    acertos_aceitos / total_aceitos
                    if total_aceitos else None
                )

                linha = {
                    "codigo": codigo,
                    "semente": 42,
                    "cenario": cenario,
                    "epocas_foliar": epocas_foliar,
                    "epocas_e5": epocas_e5,
                    "total_imagens": total,
                    "acuracia": acuracia,
                    "f1_macro": f1,
                    "total_aceitos": total_aceitos,
                    "total_inconclusivos":
                        total - total_aceitos,
                    "cobertura": cobertura,
                    "acertos_aceitos": acertos_aceitos,
                    "acuracia_seletiva": seletiva,
                    "erros_corrigidos": corrigidos,
                    "novos_erros": novos_erros
                }

                ref_comp = referencias_complementares[
                    (
                        codigo,
                        cenario,
                        epocas_foliar,
                        epocas_e5
                    )
                ]

                validar(
                    acuracia,
                    ref_comp["acuracia"],
                    "acuracia complementar"
                )

                validar(
                    f1,
                    ref_comp["f1_macro"],
                    "F1 complementar"
                )

                if (
                    epocas_foliar == 10
                    and epocas_e5 == 10
                ):

                    ref = referencias[
                        (codigo, cenario)
                    ]

                    for campo in [
                        "acuracia",
                        "f1_macro",
                        "total_aceitos",
                        "total_inconclusivos",
                        "cobertura",
                        "acuracia_seletiva",
                        "erros_corrigidos",
                        "novos_erros"
                    ]:

                        validar(
                            linha[campo],
                            ref[campo],
                            campo
                        )

                    print(
                        "REFERENCIA ORIGINAL: VALIDADA"
                    )

                resultados.append(linha)

                seletiva_texto = (
                    f"{seletiva * 100:.4f}%"
                    if seletiva is not None
                    else "N/A"
                )

                print(
                    f"{codigo}-{epocas_foliar} + "
                    f"E5-{epocas_e5}"
                )

                print(
                    f"  F1 global: {f1 * 100:.4f}%"
                )

                print(
                    f"  Cobertura: {cobertura * 100:.4f}%"
                )

                print(
                    f"  Aceitos: {total_aceitos}/{total}"
                )

                print(
                    f"  Inconclusivos: "
                    f"{total-total_aceitos}/{total}"
                )

                print(
                    f"  Acuracia seletiva: "
                    f"{seletiva_texto}"
                )

                print(
                    f"  Acertos aceitos: "
                    f"{acertos_aceitos}/{total_aceitos}"
                )

                print(
                    f"  Erros corrigidos: {corrigidos}"
                )

                print(
                    f"  Novos erros: {novos_erros}"
                )


assert len(resultados) == 24

with SAIDA.open("x", encoding="utf-8") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=list(resultados[0])
    )

    writer.writeheader()
    writer.writerows(resultados)

print("\n" + "=" * 65)
print("AVALIACAO SELETIVA CONCLUIDA")
print("Combinacoes avaliadas:", len(resultados))
print("Referencias originais: VALIDADAS")
print("Resultado:", SAIDA)
print("=" * 65)
