import csv
from pathlib import Path
from collections import Counter, defaultdict
import hashlib


# ============================================================
# CONFIGURACOES
# ============================================================

ORIGEM = Path(
    "results/manifesto_plantvillage_38_classes.csv"
)

DESTINO = Path(
    "results/manifesto_plantvillage_14_plantas.csv"
)

NUM_PLANTAS = 14
NUM_CLASSES_ORIGINAIS = 38

CONTAGENS_ESPERADAS = {
    "train": 38005,
    "val": 8156,
    "test": 8144
}


# ============================================================
# CARREGAR MANIFESTO ORIGINAL
# ============================================================

if DESTINO.exists():
    raise FileExistsError(
        f"Manifesto ja existente: {DESTINO}"
    )

with ORIGEM.open(encoding="utf-8", newline="") as arquivo:

    leitor = csv.DictReader(arquivo)

    campos = list(leitor.fieldnames)
    registros = list(leitor)

assert len(registros) == 54305

assert {
    "caminho",
    "classe_plantvillage",
    "indice_classe",
    "split"
}.issubset(campos)

assert "classe_planta" not in campos
assert "indice_planta" not in campos

classes_originais = sorted({
    item["classe_plantvillage"]
    for item in registros
})

assert len(classes_originais) == NUM_CLASSES_ORIGINAIS

indices_originais = {
    classe: i
    for i, classe in enumerate(classes_originais)
}

for item in registros:
    assert int(item["indice_classe"]) == (
        indices_originais[item["classe_plantvillage"]]
    )


# ============================================================
# EXTRAIR GRUPOS VEGETAIS
# ============================================================

def identificar_planta(classe):

    if "___" not in classe:
        raise ValueError(f"Classe invalida: {classe}")

    planta = classe.split("___", 1)[0]

    return planta


plantas = sorted({
    identificar_planta(item["classe_plantvillage"])
    for item in registros
})

assert len(plantas) == NUM_PLANTAS

indices_plantas = {
    planta: indice
    for indice, planta in enumerate(plantas)
}


# ============================================================
# ADICIONAR NOVOS ROTULOS
# ============================================================

for item in registros:

    planta = identificar_planta(
        item["classe_plantvillage"]
    )

    item["classe_planta"] = planta

    item["indice_planta"] = indices_plantas[planta]


# ============================================================
# VALIDAR OS CONJUNTOS
# ============================================================

contagens = Counter(
    item["split"]
    for item in registros
)

assert dict(contagens) == CONTAGENS_ESPERADAS

distribuicao = defaultdict(Counter)

for item in registros:

    distribuicao[item["classe_planta"]][
        item["split"]
    ] += 1

for planta in plantas:

    assert all(
        distribuicao[planta][split] > 0
        for split in CONTAGENS_ESPERADAS
    ), f"Planta ausente em algum conjunto: {planta}"


# ============================================================
# SALVAR NOVO MANIFESTO
# ============================================================

campos += [
    "classe_planta",
    "indice_planta"
]

with DESTINO.open(
    "x",
    encoding="utf-8",
    newline=""
) as arquivo:

    escritor = csv.DictWriter(
        arquivo,
        fieldnames=campos
    )

    escritor.writeheader()

    escritor.writerows(registros)


# ============================================================
# RELATORIO FINAL
# ============================================================

print("=" * 78)
print("E5 - MANIFESTO DE IDENTIFICACAO VEGETAL")
print("=" * 78)

print("Total de imagens:", len(registros))
print("Classes originais:", len(classes_originais))
print("Grupos vegetais:", len(plantas))

print("\nDISTRIBUICAO DOS CONJUNTOS")

for split in ["train", "val", "test"]:

    print(f"{split:10s}: {contagens[split]:6d}")

print("\nDISTRIBUICAO POR GRUPO VEGETAL")
print("-" * 78)

print(
    f'{"Indice":<8}'
    f'{"Planta":<28}'
    f'{"Treino":>10}'
    f'{"Val":>8}'
    f'{"Teste":>8}'
    f'{"Total":>8}'
)

print("-" * 78)

for planta in plantas:

    d = distribuicao[planta]

    print(
        f"{indices_plantas[planta]:<8}"
        f"{planta:<28}"
        f'{d["train"]:>10}'
        f'{d["val"]:>8}'
        f'{d["test"]:>8}'
        f"{sum(d.values()):>8}"
    )

print("-" * 78)

print("\nSHA256 manifesto original:")

print(
    hashlib.sha256(
        ORIGEM.read_bytes()
    ).hexdigest()
)

print("\nSHA256 novo manifesto:")

print(
    hashlib.sha256(
        DESTINO.read_bytes()
    ).hexdigest()
)

print("\nArquivo criado:", DESTINO)

print("Divisao experimental preservada: OK")
print("Rotulos originais preservados: OK")
print("MANIFESTO E5 CRIADO COM SUCESSO")
