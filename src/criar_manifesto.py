
import csv
import hashlib
import random
from pathlib import Path

# =====================================================
# CONFIGURAÇÕES
# =====================================================

SEMENTE = 42

BASE = Path("datasets")
RESULTADOS = Path("results")

PLANTVILLAGE = BASE / "plantvillage" / "raw" / "color"
PLANTDOC = BASE / "plantdoc"

ARQUIVO_MAPEAMENTO = RESULTADOS / "mapeamento_classes.csv"
ARQUIVO_EXCLUSAO = RESULTADOS / "exclusoes_plantdoc_test.csv"

SAIDA = RESULTADOS / "manifesto.csv"

random.seed(SEMENTE)


# =====================================================
# LEITURA DO MAPEAMENTO
# =====================================================

with ARQUIVO_MAPEAMENTO.open(encoding="utf-8") as f:
    mapeamento = list(csv.DictReader(f))

# Classes PlantVillage -> nome correspondente no PlantDoc
classes = {
    item["classe_plantvillage"]: item["classe_plantdoc"]
    for item in mapeamento
}


# =====================================================
# LEITURA DAS EXCLUSÕES DO PLANTDOC
# =====================================================

with ARQUIVO_EXCLUSAO.open(encoding="utf-8") as f:
    exclusoes = list(csv.DictReader(f))

caminhos_excluidos = {
    item["caminho"] for item in exclusoes
}


# =====================================================
# FUNÇÃO PARA CALCULAR HASH SHA-256
# =====================================================

def calcular_hash(caminho):

    sha256 = hashlib.sha256()

    with caminho.open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(65536), b""):
            sha256.update(bloco)

    return sha256.hexdigest()


# =====================================================
# DIVISÃO DO PLANTVILLAGE
# =====================================================

manifesto = []

total_pv = 0

for classe_pv, classe_pd in classes.items():

    pasta = PLANTVILLAGE / classe_pv

    imagens = [
        p for p in pasta.iterdir()
        if p.is_file()
    ]

    # Agrupa imagens binariamente idênticas
    grupos = {}

    for imagem in imagens:

        hash_imagem = calcular_hash(imagem)

        grupos.setdefault(hash_imagem, []).append(imagem)

    grupos_lista = list(grupos.values())

    random.shuffle(grupos_lista)

    # Distribuição aproximada de 70/15/15,
    # sem separar imagens duplicadas
    total_imagens = len(imagens)

    metas = {
        "train": total_imagens * 0.70,
        "val": total_imagens * 0.15,
        "test": total_imagens * 0.15,
    }

    contagens = {
        "train": 0,
        "val": 0,
        "test": 0,
    }

    # Grupos maiores são alocados primeiro
    grupos_lista.sort(key=len, reverse=True)

    for grupo in grupos_lista:

        quantidade = len(grupo)

        split = min(
            metas,
            key=lambda nome: contagens[nome]
            / metas[nome]
        )

        for imagem in grupo:

            manifesto.append({
                "caminho": str(imagem),
                "dataset": "PlantVillage",
                "split": split,
                "classe_plantvillage": classe_pv,
                "classe_plantdoc": classe_pd,
                "hash": calcular_hash(imagem),
            })

        contagens[split] += quantidade

    total_pv += total_imagens

    print(
        f"{classe_pd}: "
        f"Train={contagens['train']} | "
        f"Val={contagens['val']} | "
        f"Test={contagens['test']}"
    )


# =====================================================
# PLANTDOC - TESTE EXTERNO LIMPO
# =====================================================

total_pd = 0

for item in mapeamento:

    classe_pd = item["classe_plantdoc"]
    classe_pv = item["classe_plantvillage"]

    pasta = PLANTDOC / "test" / classe_pd

    if not pasta.exists():
        continue

    imagens = [
        p for p in pasta.iterdir()
        if p.is_file()
    ]

    for imagem in imagens:

        caminho_relativo = str(imagem)

        # Exclui as duplicatas previamente identificadas
        if caminho_relativo in caminhos_excluidos:
            continue

        manifesto.append({
            "caminho": caminho_relativo,
            "dataset": "PlantDoc",
            "split": "external_test",
            "classe_plantvillage": classe_pv,
            "classe_plantdoc": classe_pd,
            "hash": calcular_hash(imagem),
        })

        total_pd += 1


# =====================================================
# SALVAR MANIFESTO
# =====================================================

campos = [
    "caminho",
    "dataset",
    "split",
    "classe_plantvillage",
    "classe_plantdoc",
    "hash",
]

RESULTADOS.mkdir(exist_ok=True)

with SAIDA.open("w", newline="", encoding="utf-8") as f:

    escritor = csv.DictWriter(
        f,
        fieldnames=campos
    )

    escritor.writeheader()
    escritor.writerows(manifesto)


# =====================================================
# RESUMO
# =====================================================

print("\n" + "=" * 60)
print("MANIFESTO EXPERIMENTAL CRIADO")
print("=" * 60)

print("Imagens PlantVillage:", total_pv)
print("Imagens PlantDoc externas:", total_pd)
print("Total de registros:", len(manifesto))
print("Arquivo:", SAIDA)
print("Semente aleatória:", SEMENTE)
