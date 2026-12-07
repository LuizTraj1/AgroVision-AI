import csv
import math
from pathlib import Path
from collections import Counter, defaultdict
from statistics import mean, stdev

RESULTS = Path("results")

ENTRADA = (
    RESULTS / "predicoes_avaliacao" /
    "predicoes_consolidadas.csv"
)

MANIFESTOS = RESULTS / "manifestos_avaliacao"

SAIDA = RESULTS / "metricas_avaliacao"

EXPERIMENTOS = {
    "E1": "baseline",
    "E2": "augmentation",
    "E3": "finetuning",
    "E4": "augmentation_finetuning"
}

SEMENTES = [42, 123, 2026]

CENARIOS = {
    "interno_completo": ("interno", 8144, 38),

    "interno_A": ("interno", 1995, 11),
    "interno_B": ("interno", 3131, 15),
    "interno_C": ("interno", 5526, 27),

    "externo_A": ("externo", 83, 11),
    "externo_B": ("externo", 113, 15),
    "externo_C": ("externo", 222, 27),

    "externo_A_sem_texto_identificado":
        ("externo", 76, 11),

    "externo_B_sem_texto_identificado":
        ("externo", 104, 15),

    "externo_C_sem_texto_identificado":
        ("externo", 213, 27)
}


def ler_csv(caminho):

    with caminho.open(
        encoding="utf-8", newline=""
    ) as f:

        return list(csv.DictReader(f))


def dividir(numerador, denominador):

    if denominador == 0:
        return 0.0

    return numerador / denominador


# =====================================================
# CARREGAR PREVISOES
# =====================================================

predicoes = ler_csv(ENTRADA)

assert len(predicoes) == 100392

indice = {}

for r in predicoes:

    chave = (
        r["codigo"],
        int(r["semente"]),
        r["conjunto"],
        r["caminho"]
    )

    assert chave not in indice

    indice[chave] = r

assert len(indice) == 100392

contagem_grupos = Counter(
    (
        r["codigo"],
        int(r["semente"]),
        r["conjunto"]
    )
    for r in predicoes
)

for codigo in EXPERIMENTOS:

    for semente in SEMENTES:

        assert contagem_grupos[
            (codigo, semente, "interno")
        ] == 8144

        assert contagem_grupos[
            (codigo, semente, "externo")
        ] == 222


# =====================================================
# CARREGAR OS DEZ MANIFESTOS
# =====================================================

referencias = {}
classes_cenarios = {}

for cenario, (conjunto, total, n_classes) in CENARIOS.items():

    registros = ler_csv(
        MANIFESTOS / f"{cenario}.csv"
    )

    assert len(registros) == total

    assert len({
        r["caminho"] for r in registros
    }) == total

    classes = {
        int(r["indice_classe"]): r["classe_plantvillage"]
        for r in registros
    }

    assert len(classes) == n_classes

    assert len(set(classes.values())) == n_classes

    assert all(0 <= i < 38 for i in classes)

    referencias[cenario] = registros
    classes_cenarios[cenario] = classes


# =====================================================
# CALCULAR METRICAS
# =====================================================

resultados = []
resultados_classes = []
matrizes = []

print("=" * 70)
print("METRICAS DOS CONJUNTOS DE AVALIACAO")
print("=" * 70)

for codigo, experimento in EXPERIMENTOS.items():

    for semente in SEMENTES:

        print(f"\n{codigo} | {experimento} | Seed {semente}")

        for cenario, dados in CENARIOS.items():

            conjunto, total, n_classes = dados

            registros = referencias[cenario]
            classes = classes_cenarios[cenario]

            selecionadas = []

            for ref in registros:

                chave = (
                    codigo,
                    semente,
                    conjunto,
                    ref["caminho"]
                )

                r = indice[chave]

                assert int(r["indice_verdadeiro"]) == (
                    int(ref["indice_classe"])
                )

                assert r["classe_verdadeira"] == (
                    ref["classe_plantvillage"]
                )

                selecionadas.append(r)

            assert len(selecionadas) == total

            verdadeiros = [
                int(r["indice_verdadeiro"])
                for r in selecionadas
            ]

            previstos = [
                int(r["indice_previsto"])
                for r in selecionadas
            ]

            assert set(verdadeiros) == set(classes)

            assert all(
                0 <= i < 38 for i in previstos
            )

            matriz = Counter(
                zip(verdadeiros, previstos)
            )

            suporte = Counter(verdadeiros)
            contagem_previstos = Counter(previstos)

            acertos = sum(
                v == p
                for v, p in zip(verdadeiros, previstos)
            )

            assert acertos == sum(
                int(r["acerto"])
                for r in selecionadas
            )

            fora_cenario = sum(
                p not in classes for p in previstos
            )

            identificacao = {
                "codigo": codigo,
                "experimento": experimento,
                "semente": semente,
                "cenario": cenario,
                "conjunto": conjunto
            }

            precisoes = []
            recalls = []
            f1_classes = []

            # Macro calculado sobre as classes
            # de referencia presentes no cenario.

            for classe in sorted(classes):

                tp = matriz[(classe, classe)]

                fp = contagem_previstos[classe] - tp

                fn = suporte[classe] - tp

                precisao = dividir(tp, tp + fp)

                recall = dividir(tp, tp + fn)

                f1 = dividir(
                    2 * precisao * recall,
                    precisao + recall
                )

                precisoes.append(precisao)
                recalls.append(recall)
                f1_classes.append(f1)

                resultados_classes.append({
                    **identificacao,
                    "indice_classe": classe,
                    "classe": classes[classe],
                    "suporte": suporte[classe],
                    "tp": tp,
                    "fp": fp,
                    "fn": fn,
                    "precisao": precisao,
                    "recall": recall,
                    "f1": f1
                })

            # Preservar todas as 38 classes
            # de saida na matriz de confusao.

            for real in range(38):

                for previsto in range(38):

                    matrizes.append({
                        **identificacao,
                        "indice_verdadeiro": real,
                        "indice_previsto": previsto,
                        "quantidade": matriz[(real, previsto)]
                    })

            acuracia = dividir(acertos, total)

            f1_macro = mean(f1_classes)

            loss = mean(
                float(r["loss_individual"])
                for r in selecionadas
            )

            confianca = mean(
                float(r["confianca_top1"])
                for r in selecionadas
            )

            assert math.isfinite(loss)
            assert math.isfinite(confianca)

            resultados.append({
                **identificacao,
                "n_imagens": total,
                "n_classes": n_classes,
                "acertos": acertos,
                "erros": total - acertos,
                "acuracia": acuracia,
                "precisao_macro": mean(precisoes),
                "recall_macro": mean(recalls),
                "f1_macro": f1_macro,
                "loss": loss,
                "confianca_media": confianca,
                "previsoes_fora_cenario": fora_cenario,
                "taxa_fora_cenario": dividir(
                    fora_cenario, total
                )
            })

            print(
                f"  {cenario:40s} "
                f"ACC={acuracia * 100:7.3f}% "
                f"F1={f1_macro * 100:7.3f}%"
            )

assert len(resultados) == 120

assert len(resultados_classes) == 2364

assert len(matrizes) == 120 * 38 * 38


# =====================================================
# ESTATISTICAS ENTRE AS TRES SEMENTES
# =====================================================

METRICAS = [
    "acuracia",
    "precisao_macro",
    "recall_macro",
    "f1_macro",
    "loss",
    "confianca_media",
    "taxa_fora_cenario"
]

grupos = defaultdict(list)

for r in resultados:

    grupos[
        (r["codigo"], r["cenario"])
    ].append(r)

estatisticas = []

for (codigo, cenario), grupo in grupos.items():

    assert len(grupo) == 3

    assert {
        r["semente"] for r in grupo
    } == set(SEMENTES)

    linha = {
        "codigo": codigo,
        "experimento": EXPERIMENTOS[codigo],
        "cenario": cenario,
        "n_sementes": 3,
        "n_imagens": grupo[0]["n_imagens"],
        "n_classes": grupo[0]["n_classes"]
    }

    for metrica in METRICAS:

        valores = [
            r[metrica] for r in grupo
        ]

        linha[f"{metrica}_media"] = mean(valores)

        linha[f"{metrica}_desvio_padrao"] = stdev(valores)

        linha[f"{metrica}_minimo"] = min(valores)

        linha[f"{metrica}_maximo"] = max(valores)

    estatisticas.append(linha)

assert len(estatisticas) == 40


# =====================================================
# GAP DE GENERALIZACAO
# =====================================================

indice_metricas = {
    (
        r["codigo"],
        r["semente"],
        r["cenario"]
    ): r
    for r in resultados
}

gaps = []

for codigo in EXPERIMENTOS:

    for semente in SEMENTES:

        for letra in ["A", "B", "C"]:

            nome_interno = f"interno_{letra}"

            interno = indice_metricas[
                (codigo, semente, nome_interno)
            ]

            for sufixo in [
                "",
                "_sem_texto_identificado"
            ]:

                nome_externo = (
                    f"externo_{letra}{sufixo}"
                )

                externo = indice_metricas[
                    (codigo, semente, nome_externo)
                ]

                assert (
                    classes_cenarios[nome_interno]
                    == classes_cenarios[nome_externo]
                )

                linha = {
                    "codigo": codigo,
                    "experimento": EXPERIMENTOS[codigo],
                    "semente": semente,
                    "cenario_interno": nome_interno,
                    "cenario_externo": nome_externo,
                    "n_classes": interno["n_classes"],
                    "n_interno": interno["n_imagens"],
                    "n_externo": externo["n_imagens"]
                }

                for metrica in [
                    "acuracia",
                    "precisao_macro",
                    "recall_macro",
                    "f1_macro"
                ]:

                    linha[f"{metrica}_interno"] = (
                        interno[metrica]
                    )

                    linha[f"{metrica}_externo"] = (
                        externo[metrica]
                    )

                    linha[f"gap_{metrica}_pp"] = (
                        interno[metrica]
                        - externo[metrica]
                    ) * 100

                gaps.append(linha)

assert len(gaps) == 72

grupos_gap = defaultdict(list)

for r in gaps:

    grupos_gap[
        (r["codigo"], r["cenario_externo"])
    ].append(r)

estatisticas_gap = []

for (codigo, cenario), grupo in grupos_gap.items():

    assert len(grupo) == 3

    linha = {
        "codigo": codigo,
        "experimento": EXPERIMENTOS[codigo],
        "cenario_interno": grupo[0]["cenario_interno"],
        "cenario_externo": cenario,
        "n_sementes": 3
    }

    for metrica in [
        "acuracia",
        "precisao_macro",
        "recall_macro",
        "f1_macro"
    ]:

        valores = [
            r[f"gap_{metrica}_pp"]
            for r in grupo
        ]

        linha[f"gap_{metrica}_media_pp"] = mean(valores)

        linha[f"gap_{metrica}_dp_pp"] = stdev(valores)

    estatisticas_gap.append(linha)

assert len(estatisticas_gap) == 24


# =====================================================
# SALVAR RESULTADOS
# =====================================================

SAIDA.mkdir(parents=True, exist_ok=False)


def salvar(nome, registros):

    caminho = SAIDA / nome

    with caminho.open(
        "x", encoding="utf-8", newline=""
    ) as f:

        escritor = csv.DictWriter(
            f,
            fieldnames=list(registros[0].keys())
        )

        escritor.writeheader()
        escritor.writerows(registros)

    print(f"{nome}: {len(registros)} registros")


print("\n" + "=" * 70)
print("ARQUIVOS GERADOS")
print("=" * 70)

salvar("metricas_individuais.csv", resultados)

salvar("metricas_por_classe.csv", resultados_classes)

salvar("matrizes_confusao.csv", matrizes)

salvar("estatisticas_avaliacao.csv", estatisticas)

salvar("gaps_generalizacao_individuais.csv", gaps)

salvar("estatisticas_gap_generalizacao.csv", estatisticas_gap)


# =====================================================
# APRESENTAR RESULTADOS PRINCIPAIS
# =====================================================

print("\n" + "=" * 70)
print("RESULTADOS MEDIOS ENTRE AS TRES SEMENTES")
print("=" * 70)

for cenario in CENARIOS:

    print(f"\nCENARIO: {cenario}")

    for r in estatisticas:

        if r["cenario"] != cenario:
            continue

        print(f'\n  {r["codigo"]} - {r["experimento"]}')

        for metrica in [
            "acuracia",
            "precisao_macro",
            "recall_macro",
            "f1_macro",
            "taxa_fora_cenario"
        ]:

            media = r[f"{metrica}_media"] * 100

            dp = r[f"{metrica}_desvio_padrao"] * 100

            print(
                f"    {metrica}: "
                f"{media:.4f} +/- {dp:.4f}%"
            )

        print(f'    Loss: {r["loss_media"]:.6f}')

        print(
            f'    Confianca media: '
            f'{r["confianca_media_media"] * 100:.4f}%'
        )


print("\n" + "=" * 70)
print("GAP DE GENERALIZACAO - F1 MACRO")
print("=" * 70)

for cenario in [
    "externo_A",
    "externo_B",
    "externo_C"
]:

    print(f"\n{cenario}")

    for r in estatisticas_gap:

        if r["cenario_externo"] != cenario:
            continue

        print(
            f'  {r["codigo"]}: '
            f'{r["gap_f1_macro_media_pp"]:.4f}'
            f' +/- {r["gap_f1_macro_dp_pp"]:.4f} p.p.'
        )

print("\n" + "=" * 70)
print("RESULTADO GERAL")
print("=" * 70)

print("Modelos analisados: 12")
print("Conjuntos de avaliacao: 10")
print("Metricas individuais:", len(resultados))
print("Estatisticas consolidadas:", len(estatisticas))
print("Gaps individuais:", len(gaps))
print("Estatisticas dos gaps:", len(estatisticas_gap))

print("\nResultados salvos em:", SAIDA)

print("\nTodas as validacoes foram aprovadas.")
print("Nenhuma previsao original foi modificada.")
