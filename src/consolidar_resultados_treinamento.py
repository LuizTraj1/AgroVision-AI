import csv
import json
import math
from pathlib import Path
from statistics import mean, stdev

BASE = Path("results/experimentos")
SAIDA = Path("results/consolidacao_treinamento")

EXPERIMENTOS = {
    "E1": "baseline",
    "E2": "augmentation",
    "E3": "finetuning",
    "E4": "augmentation_finetuning"
}

SEMENTES = [42, 123, 2026]

resultados = []
historicos = []

for codigo, experimento in EXPERIMENTOS.items():

    for semente in SEMENTES:

        pasta = BASE / experimento / f"seed_{semente}"

        with (pasta / "resumo.json").open(
            encoding="utf-8"
        ) as f:
            resumo = json.load(f)

        with (pasta / "configuracao.json").open(
            encoding="utf-8"
        ) as f:
            config = json.load(f)

        with (pasta / "metricas.csv").open(
            encoding="utf-8"
        ) as f:
            metricas = list(csv.DictReader(f))

        assert config["semente"] == semente
        assert config["experimento"] == experimento
        assert len(metricas) == 10

        melhor = resumo["metricas_melhor_validacao"]

        epoca = resumo["melhor_epoca"]

        registro = next(
            r for r in metricas
            if int(r["epoca"]) == epoca
        )

        CAMPOS = {
            "acuracia": "acuracia_val",
            "precisao_macro": "precisao_macro_val",
            "recall_macro": "recall_macro_val",
            "f1_macro": "f1_macro_val",
            "loss": "loss_val"
        }

        for campo, coluna in CAMPOS.items():

            assert math.isclose(
                float(melhor[campo]),
                float(registro[coluna]),
                rel_tol=1e-7,
                abs_tol=1e-8
            ), f"Metrica divergente: {codigo} {semente} {campo}"

        assert math.isclose(
            resumo["melhor_f1_macro"],
            max(float(r["f1_macro_val"]) for r in metricas),
            rel_tol=1e-7,
            abs_tol=1e-8
        )

        resultados.append({
            "codigo": codigo,
            "experimento": experimento,
            "semente": semente,
            "melhor_epoca": epoca,
            "acuracia": melhor["acuracia"],
            "precisao_macro": melhor["precisao_macro"],
            "recall_macro": melhor["recall_macro"],
            "f1_macro": melhor["f1_macro"],
            "loss": melhor["loss"],
            "tempo_segundos": resumo["tempo_total_segundos"],
            "tempo_minutos": resumo["tempo_total_segundos"] / 60,
            "memoria_gpu_mib": resumo["memoria_maxima_gpu_mib"],
            "parametros_totais": config["parametros_totais"],
            "parametros_treinaveis": config["parametros_treinaveis"]
        })

        for registro in metricas:

            historicos.append({
                "codigo": codigo,
                "experimento": experimento,
                "semente": semente,
                **registro
            })

assert len(resultados) == 12
assert len(historicos) == 120

assert len({
    (r["codigo"], r["semente"])
    for r in resultados
}) == 12

assert len({
    (r["codigo"], r["semente"], r["epoca"])
    for r in historicos
}) == 120

# =====================================================
# ESTATISTICAS POR EXPERIMENTO
# =====================================================

CAMPOS_ESTATISTICOS = [
    "melhor_epoca",
    "acuracia",
    "precisao_macro",
    "recall_macro",
    "f1_macro",
    "loss",
    "tempo_segundos",
    "tempo_minutos",
    "memoria_gpu_mib"
]

estatisticas = []

for codigo, experimento in EXPERIMENTOS.items():

    grupo = [
        r for r in resultados
        if r["codigo"] == codigo
    ]

    assert len(grupo) == 3

    linha = {
        "codigo": codigo,
        "experimento": experimento,
        "n_sementes": len(grupo)
    }

    for campo in CAMPOS_ESTATISTICOS:

        valores = [
            float(r[campo]) for r in grupo
        ]

        linha[f"{campo}_media"] = mean(valores)
        linha[f"{campo}_desvio_padrao"] = stdev(valores)
        linha[f"{campo}_minimo"] = min(valores)
        linha[f"{campo}_maximo"] = max(valores)

    estatisticas.append(linha)

# =====================================================
# COMPARACOES PAREADAS ENTRE SEMENTES
# =====================================================

COMPARACOES = [
    ("E3", "E1", "fine_tuning_sem_augmentation"),
    ("E4", "E2", "fine_tuning_com_augmentation"),
    ("E2", "E1", "augmentation_sem_fine_tuning"),
    ("E4", "E3", "augmentation_com_fine_tuning")
]

indice = {
    (r["codigo"], r["semente"]): r
    for r in resultados
}

efeitos = []

for tratado, referencia, descricao in COMPARACOES:

    for campo in [
        "acuracia",
        "precisao_macro",
        "recall_macro",
        "f1_macro"
    ]:

        diferencas = [
            (
                indice[(tratado, s)][campo]
                - indice[(referencia, s)][campo]
            ) * 100
            for s in SEMENTES
        ]

        efeitos.append({
            "comparacao": f"{tratado}-{referencia}",
            "descricao": descricao,
            "metrica": campo,
            "n_sementes": 3,
            "diferenca_seed_42_pp": diferencas[0],
            "diferenca_seed_123_pp": diferencas[1],
            "diferenca_seed_2026_pp": diferencas[2],
            "diferenca_media_pp": mean(diferencas),
            "desvio_padrao_pp": stdev(diferencas)
        })

# =====================================================
# SALVAR RESULTADOS
# =====================================================

SAIDA.mkdir(parents=True, exist_ok=False)

def salvar(nome, dados):

    caminho = SAIDA / nome

    with caminho.open(
        "x",
        encoding="utf-8",
        newline=""
    ) as f:

        escritor = csv.DictWriter(
            f,
            fieldnames=list(dados[0].keys())
        )

        escritor.writeheader()
        escritor.writerows(dados)

    print(f"{nome}: {len(dados)} registros")

print("=" * 70)
print("CONSOLIDACAO DOS RESULTADOS DE TREINAMENTO")
print("=" * 70)

salvar("resultados_individuais.csv", resultados)
salvar("historico_completo.csv", historicos)
salvar("estatisticas_experimentos.csv", estatisticas)
salvar("comparacoes_pareadas.csv", efeitos)

print("\nRESULTADOS MEDIOS POR EXPERIMENTO:")

for item in estatisticas:

    print(f'\n{item["codigo"]} - {item["experimento"]}')

    for campo in [
        "acuracia",
        "precisao_macro",
        "recall_macro",
        "f1_macro"
    ]:

        media = item[f"{campo}_media"] * 100

        dp = item[f"{campo}_desvio_padrao"] * 100

        print(f"  {campo}: {media:.4f} +/- {dp:.4f}%")

    print(f'  Loss: {item["loss_media"]:.6f}')

    print(
        "  Tempo medio:",
        f'{item["tempo_minutos_media"]:.2f} min'
    )

print("\nCOMPARACOES PAREADAS - F1 MACRO:")

for item in efeitos:

    if item["metrica"] == "f1_macro":

        print(
            item["comparacao"],
            f'{item["diferenca_media_pp"]:+.4f} p.p.'
        )

print("\nTotal de experimentos:", len(EXPERIMENTOS))
print("Total de treinamentos:", len(resultados))
print("Total de registros de epocas:", len(historicos))
print("Diretorio dos resultados:", SAIDA)

print("\nTodas as validacoes foram aprovadas.")
print("Nenhum resultado original foi modificado.")
