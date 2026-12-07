import csv
import math
from pathlib import Path
from statistics import mean, stdev
from collections import defaultdict

RESULTS = Path("results")

ENTRADA = (
    RESULTS / "predicoes_avaliacao"
    / "predicoes_consolidadas.csv"
)

MANIFESTOS = RESULTS / "manifestos_avaliacao"

SAIDA = RESULTS / "analise_calibracao"

EXPERIMENTOS = ["E1", "E2", "E3", "E4"]

SEMENTES = [42, 123, 2026]

NUM_BINS = 10
LIMIAR_CONFIANCA = 0.90

CENARIOS = {
    "interno_completo": ("interno", 8144),
    "interno_A": ("interno", 1995),
    "interno_B": ("interno", 3131),
    "interno_C": ("interno", 5526),
    "externo_A": ("externo", 83),
    "externo_B": ("externo", 113),
    "externo_C": ("externo", 222),
    "externo_A_sem_texto_identificado": ("externo", 76),
    "externo_B_sem_texto_identificado": ("externo", 104),
    "externo_C_sem_texto_identificado": ("externo", 213)
}


def ler_csv(caminho):

    with caminho.open(
        encoding="utf-8", newline=""
    ) as f:

        return list(csv.DictReader(f))


def media_ou_vazio(valores):

    return mean(valores) if valores else ""


def proporcao(a, b):

    return a / b if b else ""


# =====================================================
# CARREGAR PREVISOES
# =====================================================

dados = ler_csv(ENTRADA)

assert len(dados) == 100392

indice = {}

for r in dados:

    chave = (
        r["codigo"],
        int(r["semente"]),
        r["conjunto"],
        r["caminho"]
    )

    assert chave not in indice

    confianca = float(r["confianca_top1"])
    acerto = int(r["acerto"])

    assert math.isfinite(confianca)
    assert 0 <= confianca <= 1
    assert acerto in (0, 1)

    assert acerto == int(
        r["indice_verdadeiro"] == r["indice_previsto"]
    )

    indice[chave] = r


# =====================================================
# CARREGAR MANIFESTOS
# =====================================================

referencias = {}

for cenario, (conjunto, total) in CENARIOS.items():

    registros = ler_csv(
        MANIFESTOS / f"{cenario}.csv"
    )

    assert len(registros) == total

    assert len({
        r["caminho"] for r in registros
    }) == total

    referencias[cenario] = registros


# =====================================================
# CALCULAR CALIBRACAO
# =====================================================

resultados = []
intervalos = []

for codigo in EXPERIMENTOS:

    for semente in SEMENTES:

        print(f"\n{codigo} | Seed {semente}")

        for cenario, (conjunto, total) in CENARIOS.items():

            selecionadas = []

            for ref in referencias[cenario]:

                r = indice[
                    (
                        codigo,
                        semente,
                        conjunto,
                        ref["caminho"]
                    )
                ]

                assert int(r["indice_verdadeiro"]) == (
                    int(ref["indice_classe"])
                )

                selecionadas.append(r)

            confiancas = [
                float(r["confianca_top1"])
                for r in selecionadas
            ]

            acertos = [
                int(r["acerto"])
                for r in selecionadas
            ]

            assert len(confiancas) == total

            identificacao = {
                "codigo": codigo,
                "semente": semente,
                "cenario": cenario
            }

            bins = [[] for _ in range(NUM_BINS)]

            for confianca, acerto in zip(
                confiancas, acertos
            ):

                posicao = min(
                    int(confianca * NUM_BINS),
                    NUM_BINS - 1
                )

                bins[posicao].append(
                    (confianca, acerto)
                )

            assert sum(map(len, bins)) == total

            ece = 0.0
            diferencas_bins = []

            for i, grupo in enumerate(bins):

                quantidade = len(grupo)

                if quantidade:

                    confianca_bin = mean(
                        c for c, a in grupo
                    )

                    acuracia_bin = mean(
                        a for c, a in grupo
                    )

                    diferenca = abs(
                        confianca_bin - acuracia_bin
                    )

                    ece += (
                        quantidade / total
                    ) * diferenca

                    diferencas_bins.append(diferenca)

                else:

                    confianca_bin = ""
                    acuracia_bin = ""
                    diferenca = ""

                intervalos.append({
                    **identificacao,
                    "bin": i + 1,
                    "limite_inferior": i / NUM_BINS,
                    "limite_superior": (
                        (i + 1) / NUM_BINS
                    ),
                    "n_imagens": quantidade,
                    "confianca_media": confianca_bin,
                    "acuracia": acuracia_bin,
                    "erro_calibracao": diferenca
                })

            acuracia = mean(acertos)
            confianca_media = mean(confiancas)

            excesso_confianca = (
                confianca_media - acuracia
            )

            corretas = [
                c for c, a in zip(confiancas, acertos)
                if a == 1
            ]

            incorretas = [
                c for c, a in zip(confiancas, acertos)
                if a == 0
            ]

            alta_confianca = [
                (c, a)
                for c, a in zip(confiancas, acertos)
                if c >= LIMIAR_CONFIANCA
            ]

            erros_alta_confianca = sum(
                a == 0
                for c, a in alta_confianca
            )

            assert 0 <= ece <= 1 + 1e-10

            assert ece + 1e-10 >= abs(
                excesso_confianca
            )

            resultados.append({
                **identificacao,
                "n_imagens": total,
                "acuracia": acuracia,
                "confianca_media": confianca_media,
                "excesso_confianca": excesso_confianca,
                "ece": ece,
                "mce": max(diferencas_bins),
                "confianca_acertos":
                    media_ou_vazio(corretas),
                "confianca_erros":
                    media_ou_vazio(incorretas),
                "n_acertos": len(corretas),
                "n_erros": len(incorretas),
                "limiar_alta_confianca":
                    LIMIAR_CONFIANCA,
                "n_alta_confianca": len(alta_confianca),
                "n_erros_alta_confianca":
                    erros_alta_confianca,
                "taxa_erros_alta_confianca_total":
                    erros_alta_confianca / total,
                "taxa_erros_entre_alta_confianca":
                    proporcao(
                        erros_alta_confianca,
                        len(alta_confianca)
                    )
            })

            print(
                f"  {cenario:40s} "
                f"ECE={ece * 100:7.3f}%"
            )

assert len(resultados) == 120
assert len(intervalos) == 1200


# =====================================================
# ESTATISTICAS ENTRE SEMENTES
# =====================================================

grupos = defaultdict(list)

for r in resultados:

    grupos[
        (r["codigo"], r["cenario"])
    ].append(r)

CAMPOS = [
    "acuracia",
    "confianca_media",
    "excesso_confianca",
    "ece",
    "mce",
    "confianca_acertos",
    "confianca_erros",
    "taxa_erros_alta_confianca_total",
    "taxa_erros_entre_alta_confianca"
]

estatisticas = []

for (codigo, cenario), grupo in grupos.items():

    assert len(grupo) == 3

    assert {
        r["semente"] for r in grupo
    } == set(SEMENTES)

    linha = {
        "codigo": codigo,
        "cenario": cenario,
        "n_sementes": 3
    }

    for campo in CAMPOS:

        valores = [
            r[campo] for r in grupo
            if r[campo] != ""
        ]

        linha[f"{campo}_n_validos"] = len(valores)

        linha[f"{campo}_media"] = (
            mean(valores) if valores else ""
        )

        linha[f"{campo}_dp"] = (
            stdev(valores) if len(valores) > 1 else ""
        )

    estatisticas.append(linha)

assert len(estatisticas) == 40


# =====================================================
# SALVAR RESULTADOS
# =====================================================

SAIDA.mkdir(parents=True, exist_ok=False)


def salvar(nome, registros):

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


print("\n" + "=" * 70)
print("ARQUIVOS GERADOS")
print("=" * 70)

salvar("calibracao_individual.csv", resultados)
salvar("intervalos_confianca.csv", intervalos)
salvar("estatisticas_calibracao.csv", estatisticas)


# =====================================================
# APRESENTAR RESULTADOS PRINCIPAIS
# =====================================================

print("\n" + "=" * 70)
print("RESULTADOS MEDIOS DE CALIBRACAO")
print("=" * 70)


def formatar(valor):

    if valor == "":
        return "NAO DEFINIDO"

    return f"{valor * 100:.4f}%"


for cenario in [
    "interno_completo",
    "interno_A",
    "externo_A",
    "externo_B",
    "externo_C"
]:

    print("\nCENARIO:", cenario)

    for r in estatisticas:

        if r["cenario"] != cenario:
            continue

        print(f'\n  {r["codigo"]}')

        print(
            "    ECE:",
            formatar(r["ece_media"]),
            "+/-",
            formatar(r["ece_dp"])
        )

        for campo in [
            "acuracia",
            "confianca_media",
            "excesso_confianca",
            "confianca_acertos",
            "confianca_erros",
            "taxa_erros_alta_confianca_total",
            "taxa_erros_entre_alta_confianca"
        ]:

            print(
                f"    {campo}:",
                formatar(r[f"{campo}_media"])
            )

print("\nResultados salvos em:", SAIDA)
print("Modelos analisados: 12")
print("Cenarios analisados: 10")
print("Intervalos de confianca:", NUM_BINS)
print("Limiar de alta confianca:", LIMIAR_CONFIANCA)
print("Nenhuma previsao original foi modificada.")
print("Todas as validacoes foram aprovadas.")
