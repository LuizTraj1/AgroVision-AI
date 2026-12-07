import csv
from pathlib import Path
from collections import Counter

RESULTS = Path("results")

PLANTVILLAGE = (
    RESULTS / "manifesto_plantvillage_38_classes.csv"
)

PLANTDOC = (
    RESULTS / "caracterizacao_visual_plantdoc.csv"
)

SAIDA = RESULTS / "manifestos_avaliacao"


def ler_csv(caminho):

    with caminho.open(
        encoding="utf-8",
        newline=""
    ) as f:
        return list(csv.DictReader(f))


def salvar_csv(caminho, registros):

    assert registros, f"Manifesto vazio: {caminho}"

    with caminho.open(
        "x",
        encoding="utf-8",
        newline=""
    ) as f:

        escritor = csv.DictWriter(
            f,
            fieldnames=list(registros[0].keys())
        )

        escritor.writeheader()
        escritor.writerows(registros)


# =====================================================
# LEITURA DOS MANIFESTOS
# =====================================================

pv = ler_csv(PLANTVILLAGE)
pd = ler_csv(PLANTDOC)

assert len(pv) == 54305
assert len(pd) == 222

assert len({r["id"] for r in pd}) == 222
assert len({
    Path(r["imagem"]).resolve() for r in pd
}) == 222


# =====================================================
# INDICES ORIGINAIS DAS 38 CLASSES
# =====================================================

indice_classes = {}

for item in pv:

    classe = item["classe_plantvillage"]
    indice = int(item["indice_classe"])

    if classe in indice_classes:

        assert indice_classes[classe] == indice

    indice_classes[classe] = indice

assert len(indice_classes) == 38
assert set(indice_classes.values()) == set(range(38))

for item in pd:

    assert (
        item["classe_plantvillage_proposta"]
        in indice_classes
    )


# =====================================================
# TESTE INTERNO
# =====================================================

teste_interno = [
    item for item in pv
    if item["split"] == "test"
]

assert len(teste_interno) == 8144

assert len({
    r["classe_plantvillage"]
    for r in teste_interno
}) == 38

assert len({
    Path(r["caminho"]).resolve()
    for r in teste_interno
}) == 8144


# =====================================================
# CENARIOS EXTERNOS
# =====================================================

candidatas = {
    "Apple rust leaf",
    "Bell_pepper leaf spot",
    "Tomato leaf yellow virus",
    "Tomato mold leaf"
}

cenario_a = [
    r for r in pd
    if r["grupo_auditoria"]
    == "CORRESPONDENCIA_DIRETA"
]

cenario_b = [
    r for r in pd
    if r["grupo_auditoria"]
    == "CORRESPONDENCIA_DIRETA"
    or r["classe_plantdoc"] in candidatas
]

cenario_c = pd

cenarios = {
    "A": cenario_a,
    "B": cenario_b,
    "C": cenario_c
}

esperado = {
    "A": (83, 76, 11),
    "B": (113, 104, 15),
    "C": (222, 213, 27)
}

assert (
    {r["id"] for r in cenario_a}
    < {r["id"] for r in cenario_b}
    < {r["id"] for r in cenario_c}
)


# =====================================================
# PADRONIZAR REGISTROS EXTERNOS
# =====================================================

def preparar_externo(registros):

    resultado = []

    for item in registros:

        classe = item["classe_plantvillage_proposta"]

        resultado.append({
            **item,
            "caminho": item["imagem"],
            "dataset": "PlantDoc",
            "split": "external_test",
            "classe_plantvillage": classe,
            "indice_classe": indice_classes[classe]
        })

    return resultado


# =====================================================
# PREPARAR OS DEZ MANIFESTOS
# =====================================================

manifestos = {
    "interno_completo.csv": teste_interno
}

for nome, registros in cenarios.items():

    total, total_filtrado, num_classes = esperado[nome]

    externo = preparar_externo(registros)

    filtrado = [
        r for r in externo
        if r["texto_diagnostico_visivel"] != "SIM"
    ]

    classes = {
        r["classe_plantvillage"]
        for r in externo
    }

    classes_filtrado = {
        r["classe_plantvillage"]
        for r in filtrado
    }

    assert len(externo) == total
    assert len(filtrado) == total_filtrado
    assert len(classes) == num_classes
    assert classes == classes_filtrado

    assert len({
        r["classe_plantdoc"]
        for r in externo
    }) == num_classes

    interno_correspondente = [
        r for r in teste_interno
        if r["classe_plantvillage"] in classes
    ]

    assert {
        r["classe_plantvillage"]
        for r in interno_correspondente
    } == classes

    manifestos[
        f"externo_{nome}.csv"
    ] = externo

    manifestos[
        f"externo_{nome}_sem_texto_identificado.csv"
    ] = filtrado

    manifestos[
        f"interno_{nome}.csv"
    ] = interno_correspondente


# =====================================================
# VALIDACOES FINAIS
# =====================================================

assert len(manifestos) == 10

for nome, registros in manifestos.items():

    caminhos = [
        Path(r["caminho"]).resolve()
        for r in registros
    ]

    assert len(set(caminhos)) == len(registros), nome

    for item, caminho in zip(registros, caminhos):

        assert caminho.is_file(), caminho

        assert int(item["indice_classe"]) == (
            indice_classes[item["classe_plantvillage"]]
        )

        split_esperado = (
            "test" if nome.startswith("interno")
            else "external_test"
        )

        assert item["split"] == split_esperado


# =====================================================
# SALVAR MANIFESTOS
# =====================================================

# Impedir sobrescrita de conjuntos experimentais.
SAIDA.mkdir(parents=True, exist_ok=False)

print("=" * 65)
print("MANIFESTOS DEFINITIVOS DE AVALIACAO")
print("=" * 65)

for nome, registros in manifestos.items():

    arquivo = SAIDA / nome

    salvar_csv(arquivo, registros)

    distribuicao = Counter(
        r["classe_plantvillage"]
        for r in registros
    )

    print(f"\n{nome}")
    print("  Imagens:", len(registros))
    print("  Classes:", len(distribuicao))
    print("  Arquivo:", arquivo)

print("\n" + "=" * 65)
print("VALIDACOES APROVADAS")
print("=" * 65)

print("Manifestos gerados:", len(manifestos))
print("Indices originais das 38 classes preservados.")
print("Nenhuma imagem de treinamento ou validacao")
print("foi adicionada aos manifestos internos.")
print("Nenhum rotulo original foi modificado.")
print("Nenhuma imagem foi excluida do disco.")
