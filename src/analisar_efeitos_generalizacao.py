import csv
from pathlib import Path
from statistics import mean, stdev

BASE = Path("results/metricas_avaliacao")

SAIDA = Path("results/analise_generalizacao")

SEMENTES = [42, 123, 2026]

EXPERIMENTOS = ["E1", "E2", "E3", "E4"]

METRICAS = [
    "acuracia",
    "precisao_macro",
    "recall_macro",
    "f1_macro"
]

COMPARACOES = [
    ("E3", "E1", "fine_tuning_sem_augmentation"),
    ("E4", "E2", "fine_tuning_com_augmentation"),
    ("E2", "E1", "augmentation_sem_fine_tuning"),
    ("E4", "E3", "augmentation_com_fine_tuning")
]

with (BASE / "metricas_individuais.csv").open(
    encoding="utf-8"
) as f:
    dados = list(csv.DictReader(f))

assert len(dados) == 120

indice = {
    (
        r["codigo"],
        int(r["semente"]),
        r["cenario"]
    ): r
    for r in dados
}

assert len(indice) == 120

cenarios = sorted({
    r["cenario"] for r in dados
})

assert len(cenarios) == 10


def valor(codigo, semente, cenario, metrica):

    return float(
        indice[(codigo, semente, cenario)][metrica]
    )


def resumir(diferencas):

    return {
        "n_sementes": len(diferencas),
        "diferenca_seed_42_pp": diferencas[0],
        "diferenca_seed_123_pp": diferencas[1],
        "diferenca_seed_2026_pp": diferencas[2],
        "diferenca_media_pp": mean(diferencas),
        "desvio_padrao_pp": stdev(diferencas),
        "minimo_pp": min(diferencas),
        "maximo_pp": max(diferencas),
        "sementes_efeito_positivo": sum(
            d > 0 for d in diferencas
        )
    }


# =====================================================
# COMPARACOES PAREADAS
# =====================================================

efeitos = []

for cenario in cenarios:

    for tratado, referencia, descricao in COMPARACOES:

        for metrica in METRICAS:

            diferencas = [
                100 * (
                    valor(tratado, s, cenario, metrica)
                    - valor(referencia, s, cenario, metrica)
                )
                for s in SEMENTES
            ]

            efeitos.append({
                "cenario": cenario,
                "comparacao": f"{tratado}-{referencia}",
                "descricao": descricao,
                "metrica": metrica,
                **resumir(diferencas)
            })

assert len(efeitos) == 160


# =====================================================
# INTERACAO ENTRE OS DOIS FATORES
# =====================================================

interacoes = []

for cenario in cenarios:

    for metrica in METRICAS:

        diferencas = [
            100 * (
                valor("E4", s, cenario, metrica)
                - valor("E3", s, cenario, metrica)
                - valor("E2", s, cenario, metrica)
                + valor("E1", s, cenario, metrica)
            )
            for s in SEMENTES
        ]

        interacoes.append({
            "cenario": cenario,
            "metrica": metrica,
            "formula": "(E4-E3)-(E2-E1)",
            **resumir(diferencas)
        })

assert len(interacoes) == 40


# =====================================================
# ANALISE DE SENSIBILIDADE
# =====================================================

sensibilidade = []

for codigo in EXPERIMENTOS:

    for letra in ["A", "B", "C"]:

        original = f"externo_{letra}"

        filtrado = (
            f"externo_{letra}_sem_texto_identificado"
        )

        for metrica in METRICAS:

            diferencas = [
                100 * (
                    valor(codigo, s, filtrado, metrica)
                    - valor(codigo, s, original, metrica)
                )
                for s in SEMENTES
            ]

            sensibilidade.append({
                "codigo": codigo,
                "cenario": letra,
                "metrica": metrica,
                **resumir(diferencas)
            })

assert len(sensibilidade) == 48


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


print("=" * 70)
print("ANALISE DOS EFEITOS SOBRE A GENERALIZACAO")
print("=" * 70)

salvar("efeitos_pareados.csv", efeitos)
salvar("interacoes_fatoriais.csv", interacoes)
salvar("analise_sensibilidade.csv", sensibilidade)


# =====================================================
# APRESENTAR RESULTADOS
# =====================================================

for cenario in [
    "interno_A",
    "externo_A",
    "externo_B",
    "externo_C"
]:

    print("\nCENARIO:", cenario)

    for r in efeitos:

        if (
            r["cenario"] == cenario
            and r["metrica"] == "f1_macro"
        ):

            print(
                f'  {r["comparacao"]}: '
                f'{r["diferenca_media_pp"]:+.4f}'
                f' +/- {r["desvio_padrao_pp"]:.4f} p.p.'
                f' | Positivo em '
                f'{r["sementes_efeito_positivo"]}/3 sementes'
            )

    for r in interacoes:

        if (
            r["cenario"] == cenario
            and r["metrica"] == "f1_macro"
        ):

            print(
                f'  Interacao fatorial: '
                f'{r["diferenca_media_pp"]:+.4f}'
                f' +/- {r["desvio_padrao_pp"]:.4f} p.p.'
            )


print("\n" + "=" * 70)
print("ANALISE DE SENSIBILIDADE - F1 MACRO")
print("=" * 70)

for letra in ["A", "B", "C"]:

    print(f"\nCENARIO {letra}")

    for r in sensibilidade:

        if (
            r["cenario"] == letra
            and r["metrica"] == "f1_macro"
        ):

            print(
                f'  {r["codigo"]}: '
                f'{r["diferenca_media_pp"]:+.4f}'
                f' +/- {r["desvio_padrao_pp"]:.4f} p.p.'
            )

print("\nResultados salvos em:", SAIDA)

print("Analise descritiva com tres sementes.")
print("Nenhum resultado original foi modificado.")
print("Todas as validacoes foram aprovadas.")
