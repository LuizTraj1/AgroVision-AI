import csv
from pathlib import Path
from collections import Counter, defaultdict
from statistics import mean, stdev

RESULTS = Path("results")

BASE = RESULTS / "metricas_avaliacao"

SAIDA = RESULTS / "analise_erros_classes"

EXPERIMENTOS = ["E1", "E2", "E3", "E4"]
SEMENTES = [42, 123, 2026]

CENARIOS = [
    "interno_A",
    "interno_B",
    "interno_C",
    "externo_A",
    "externo_B",
    "externo_C"
]


def ler_csv(caminho):
    with caminho.open(
        encoding="utf-8", newline=""
    ) as f:
        return list(csv.DictReader(f))


# =====================================================
# CARREGAR CLASSES ORIGINAIS
# =====================================================

manifesto = ler_csv(
    RESULTS / "manifestos_avaliacao"
    / "interno_completo.csv"
)

classes = {
    int(r["indice_classe"]): r["classe_plantvillage"]
    for r in manifesto
}

assert set(classes) == set(range(38))


def cultura(indice):
    return classes[indice].split("___", 1)[0]


# =====================================================
# CARREGAR METRICAS INDIVIDUAIS
# =====================================================

metricas = ler_csv(
    BASE / "metricas_individuais.csv"
)

assert len(metricas) == 120

indice_metricas = {
    (
        r["codigo"],
        int(r["semente"]),
        r["cenario"]
    ): r
    for r in metricas
}

assert len(indice_metricas) == 120


# =====================================================
# CARREGAR METRICAS POR CLASSE
# =====================================================

dados_classes = ler_csv(
    BASE / "metricas_por_classe.csv"
)

assert len(dados_classes) == 2364

grupos_classes = defaultdict(list)

for r in dados_classes:

    if r["cenario"] not in CENARIOS:
        continue

    chave = (
        r["codigo"],
        r["cenario"],
        int(r["indice_classe"])
    )

    grupos_classes[chave].append(r)

resumo_classes = []

for (codigo, cenario, indice), grupo in sorted(
    grupos_classes.items()
):

    assert len(grupo) == 3

    assert {
        int(r["semente"]) for r in grupo
    } == set(SEMENTES)

    assert len({
        int(r["suporte"]) for r in grupo
    }) == 1

    assert all(
        r["classe"] == classes[indice]
        for r in grupo
    )

    linha = {
        "codigo": codigo,
        "cenario": cenario,
        "indice_classe": indice,
        "classe": classes[indice],
        "cultura": cultura(indice),
        "n_sementes": 3,
        "suporte_por_semente": int(grupo[0]["suporte"])
    }

    for metrica in ["precisao", "recall", "f1"]:

        valores = [
            float(r[metrica]) for r in grupo
        ]

        linha[f"{metrica}_media"] = mean(valores)
        linha[f"{metrica}_dp"] = stdev(valores)

    resumo_classes.append(linha)

assert len(resumo_classes) == 424


# =====================================================
# CARREGAR MATRIZES DE CONFUSAO
# =====================================================

dados_matrizes = ler_csv(
    BASE / "matrizes_confusao.csv"
)

assert len(dados_matrizes) == 173280

matrizes = defaultdict(dict)

for r in dados_matrizes:

    if r["cenario"] not in CENARIOS:
        continue

    chave = (
        r["codigo"],
        int(r["semente"]),
        r["cenario"]
    )

    real = int(r["indice_verdadeiro"])
    previsto = int(r["indice_previsto"])
    quantidade = int(r["quantidade"])

    assert 0 <= real < 38
    assert 0 <= previsto < 38
    assert quantidade >= 0

    assert (real, previsto) not in matrizes[chave]

    matrizes[chave][(real, previsto)] = quantidade

assert len(matrizes) == 72


# =====================================================
# DECOMPOSICAO DOS ERROS
# =====================================================

erros_individuais = []

confusoes_agregadas = defaultdict(Counter)
suportes_agregados = defaultdict(Counter)

for codigo in EXPERIMENTOS:

    for semente in SEMENTES:

        for cenario in CENARIOS:

            chave = (codigo, semente, cenario)

            matriz = matrizes[chave]

            assert len(matriz) == 38 * 38

            total = sum(matriz.values())

            referencia = indice_metricas[chave]

            assert total == int(referencia["n_imagens"])

            corretas = 0
            cultura_correta_condicao_errada = 0
            cultura_errada = 0

            classes_referencia = {
                real
                for (real, previsto), n in matriz.items()
                if n > 0
            }

            fora_cenario = 0

            for (real, previsto), n in matriz.items():

                if n == 0:
                    continue

                suportes_agregados[
                    (codigo, cenario)
                ][real] += n

                if previsto not in classes_referencia:
                    fora_cenario += n

                if real == previsto:

                    corretas += n

                else:

                    confusoes_agregadas[
                        (codigo, cenario)
                    ][(real, previsto)] += n

                    if cultura(real) == cultura(previsto):

                        cultura_correta_condicao_errada += n

                    else:

                        cultura_errada += n

            assert (
                corretas
                + cultura_correta_condicao_errada
                + cultura_errada
            ) == total

            assert corretas == int(referencia["acertos"])

            assert fora_cenario == int(
                referencia["previsoes_fora_cenario"]
            )

            erros_individuais.append({
                "codigo": codigo,
                "semente": semente,
                "cenario": cenario,
                "n_imagens": total,
                "classificacao_correta": corretas,
                "cultura_correta_condicao_errada":
                    cultura_correta_condicao_errada,
                "cultura_errada": cultura_errada,
                "previsoes_fora_cenario": fora_cenario,
                "taxa_classificacao_correta":
                    corretas / total,
                "taxa_cultura_correta_condicao_errada":
                    cultura_correta_condicao_errada / total,
                "taxa_cultura_errada":
                    cultura_errada / total,
                "taxa_reconhecimento_cultura":
                    (corretas +
                     cultura_correta_condicao_errada) / total,
                "taxa_fora_cenario":
                    fora_cenario / total
            })

assert len(erros_individuais) == 72


# =====================================================
# ESTATISTICAS ENTRE SEMENTES
# =====================================================

grupos = defaultdict(list)

for r in erros_individuais:
    grupos[(r["codigo"], r["cenario"])].append(r)

resumo_erros = []

for (codigo, cenario), grupo in grupos.items():

    assert len(grupo) == 3

    linha = {
        "codigo": codigo,
        "cenario": cenario,
        "n_sementes": 3
    }

    for campo in [
        "taxa_classificacao_correta",
        "taxa_cultura_correta_condicao_errada",
        "taxa_cultura_errada",
        "taxa_reconhecimento_cultura",
        "taxa_fora_cenario"
    ]:

        valores = [r[campo] for r in grupo]

        linha[f"{campo}_media"] = mean(valores)
        linha[f"{campo}_dp"] = stdev(valores)

    resumo_erros.append(linha)

assert len(resumo_erros) == 24


# =====================================================
# PRINCIPAIS PARES DE CONFUSAO
# =====================================================

pares_confusao = []

for (codigo, cenario), contagem in (
    confusoes_agregadas.items()
):

    for (real, previsto), quantidade in (
        contagem.most_common()
    ):

        suporte = suportes_agregados[
            (codigo, cenario)
        ][real]

        pares_confusao.append({
            "codigo": codigo,
            "cenario": cenario,
            "classe_verdadeira": classes[real],
            "classe_prevista": classes[previsto],
            "mesma_cultura": int(
                cultura(real) == cultura(previsto)
            ),
            "ocorrencias_tres_sementes": quantidade,
            "suporte_tres_sementes": suporte,
            "taxa_confusao_classe":
                quantidade / suporte
        })


# =====================================================
# SALVAR RESULTADOS
# =====================================================

SAIDA.mkdir(parents=True, exist_ok=False)


def salvar(nome, registros):

    assert registros

    with (SAIDA / nome).open(
        "x", encoding="utf-8", newline=""
    ) as f:

        escritor = csv.DictWriter(
            f,
            fieldnames=list(registros[0].keys())
        )

        escritor.writeheader()
        escritor.writerows(registros)

    print(f"{nome}: {len(registros)} registros")


print("=" * 70)
print("ANALISE DE ERROS POR CLASSE E CULTURA")
print("=" * 70)

salvar("estatisticas_por_classe.csv", resumo_classes)
salvar("decomposicao_erros_individuais.csv", erros_individuais)
salvar("estatisticas_decomposicao_erros.csv", resumo_erros)
salvar("pares_confusao.csv", pares_confusao)


# =====================================================
# APRESENTAR RESULTADOS
# =====================================================

for cenario in ["interno_A", "externo_A"]:

    print("\n" + "=" * 70)
    print("CENARIO:", cenario)
    print("=" * 70)

    for r in resumo_erros:

        if r["cenario"] != cenario:
            continue

        print(f'\n{r["codigo"]}')

        for campo in [
            "taxa_classificacao_correta",
            "taxa_cultura_correta_condicao_errada",
            "taxa_cultura_errada",
            "taxa_reconhecimento_cultura",
            "taxa_fora_cenario"
        ]:

            print(
                f"  {campo}: "
                f'{r[campo + "_media"] * 100:.4f}%'
            )

print("\n" + "=" * 70)
print("DESEMPENHO POR CLASSE - EXTERNO A")
print("=" * 70)

for codigo in EXPERIMENTOS:

    grupo = [
        r for r in resumo_classes
        if r["codigo"] == codigo
        and r["cenario"] == "externo_A"
    ]

    grupo.sort(key=lambda r: r["f1_media"])

    print(f"\n{codigo}")

    for r in grupo:

        print(
            f'  {r["classe"]:60s} '
            f'F1={r["f1_media"] * 100:7.2f}% '
            f'Recall={r["recall_media"] * 100:7.2f}% '
            f'N={r["suporte_por_semente"]}'
        )

print("\n" + "=" * 70)
print("CINCO CONFUSOES MAIS FREQUENTES - EXTERNO A")
print("=" * 70)

for codigo in EXPERIMENTOS:

    print(f"\n{codigo}")

    grupo = [
        r for r in pares_confusao
        if r["codigo"] == codigo
        and r["cenario"] == "externo_A"
    ]

    grupo.sort(
        key=lambda r: r["ocorrencias_tres_sementes"],
        reverse=True
    )

    for r in grupo[:5]:

        print(
            f'  {r["classe_verdadeira"]}'
            f' -> {r["classe_prevista"]}'
            f' | {r["ocorrencias_tres_sementes"]}'
            f'/{r["suporte_tres_sementes"]}'
        )

print("\nResultados salvos em:", SAIDA)
print("Todas as validacoes foram aprovadas.")
print("Nenhuma previsao original foi modificada.")
