import json
from pathlib import Path
from collections import Counter
import pandas as pd

# =====================================================
# CONFIGURACOES
# =====================================================

PLANTVILLAGE = Path(
    "datasets/plantvillage/raw/color"
)

ARQUIVO_LEAF_MAP = Path(
    "datasets/plantvillage/leaf-map.json"
)

SAIDA = Path(
    "results/auditoria_leaf_map_revisada.csv"
)

EXTENSOES = {".jpg", ".jpeg", ".png", ".bmp"}

# =====================================================
# CARREGAR METADADOS
# =====================================================

with ARQUIVO_LEAF_MAP.open(encoding="utf-8") as arquivo:
    leaf_map = json.load(arquivo)

print("=" * 60)
print("AUDITORIA DOS IDENTIFICADORES DE FOLHAS")
print("=" * 60)

print("Entradas no leaf-map:", len(leaf_map))

# =====================================================
# EXTRAIR IDENTIFICADOR
# =====================================================

def extrair_identificador(imagem):

    identificador = imagem.name

    identificador = identificador.replace(
        "_final_masked", ""
    )

    if "___" in identificador:
        identificador = identificador.split("___")[-1]

    identificador = identificador.split("copy")[0]

    for extensao in (
        ".jpg", ".JPG",
        ".png", ".PNG",
        ".jpeg", ".JPEG",
        ".bmp", ".BMP"
    ):
        identificador = identificador.replace(
            extensao, ""
        )

    return identificador.strip().lower()


# =====================================================
# NORMALIZAR NOMES DAS CLASSES
# =====================================================

def normalizar_classe(classe):

    classe_normalizada = "".join(
        classe.lower().split()
    )

    # Equivalencias de nomenclatura nos metadados
    equivalencias = {
        "apple_frogeyespot": "apple___black_rot"
    }

    return equivalencias.get(
        classe_normalizada,
        classe_normalizada
    )

# =====================================================
# ANALISAR TODAS AS IMAGENS
# =====================================================

registros = []

imagens = sorted(
    p for p in PLANTVILLAGE.rglob("*")
    if p.is_file()
    and p.suffix.lower() in EXTENSOES
)

print("Imagens encontradas:", len(imagens))

for indice, imagem in enumerate(imagens, start=1):

    classe = imagem.parent.name

    identificador = extrair_identificador(imagem)

    sugestoes = leaf_map.get(identificador, [])

    leaf_id = ""
    status = "SEM_MAPEAMENTO"

    if sugestoes:

        correspondencias = [
            sugestao
            for sugestao in sugestoes
            if normalizar_classe(
                sugestao.split(":::")[0]
            ) == normalizar_classe(classe)
        ]

        correspondencias = sorted(
            set(correspondencias)
        )

        if len(correspondencias) == 1:

            leaf_id = correspondencias[0]
            status = "IDENTIFICADO"

        elif len(correspondencias) > 1:

            status = "AMBIGUO"

        else:

            status = "CLASSE_DIVERGENTE"

    registros.append({

        "caminho": str(imagem),
        "classe": classe,
        "identificador": identificador,
        "leaf_id": leaf_id,
        "status": status,
        "sugestoes": " | ".join(sugestoes)

    })

    if indice % 5000 == 0:
        print(
            f"Processadas: {indice}/{len(imagens)}"
        )


# =====================================================
# SALVAR AUDITORIA
# =====================================================

df = pd.DataFrame(registros)

df.to_csv(SAIDA, index=False)

identificadas = df[
    df["status"] == "IDENTIFICADO"
]

grupos = Counter(identificadas["leaf_id"])

# =====================================================
# RESUMO
# =====================================================

print("\n" + "=" * 60)
print("RESULTADO DA AUDITORIA")
print("=" * 60)

print("Total de imagens:", len(df))

print("Total de classes:", df["classe"].nunique())

print("\nSTATUS DOS IDENTIFICADORES:")
print(df["status"].value_counts().to_string())

print(
    "\nCobertura dos metadados:",
    f"{len(identificadas) / len(df) * 100:.2f}%"
)

print(
    "Grupos de folhas identificados:",
    len(grupos)
)

print(
    "Grupos com mais de uma fotografia:",
    sum(n > 1 for n in grupos.values())
)

print(
    "Maior grupo de fotografias:",
    max(grupos.values(), default=0)
)

print("\nArquivo salvo:", SAIDA)
print("Nenhum arquivo original foi modificado.")