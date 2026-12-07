from pathlib import Path
import hashlib
import pandas as pd

# =====================================================
# CONFIGURACOES
# =====================================================

MANIFESTO = Path(
    "results/manifesto_plantvillage_38_classes.csv"
)

PLANTVILLAGE = Path(
    "datasets/plantvillage/raw/color"
)

SAIDA = Path(
    "results/validacao_manifesto_plantvillage.csv"
)

EXTENSOES = {".jpg", ".jpeg", ".png", ".bmp"}

# =====================================================
# CARREGAR MANIFESTO
# =====================================================

df = pd.read_csv(
    MANIFESTO,
    keep_default_na=False
)

print("=" * 60)
print("VALIDACAO INDEPENDENTE DO MANIFESTO")
print("=" * 60)

print("Imagens:", len(df))
print("Classes:", df["classe"].nunique())
print("Grupos:", df["grupo_experimental"].nunique())

verificacoes = []

# =====================================================
# FUNCAO PARA REGISTRAR VERIFICACOES
# =====================================================

def verificar(nome, resultado):

    aprovado = bool(resultado)

    verificacoes.append({
        "verificacao": nome,
        "resultado": "APROVADO" if aprovado else "REPROVADO"
    })

    status = "OK" if aprovado else "ERRO"

    print(f"[{status}] {nome}")


# =====================================================
# ETAPA 1 - INTEGRIDADE DO MANIFESTO
# =====================================================

print("\nETAPA 1 - Integridade do manifesto")

verificar(
    "Total de 54305 imagens",
    len(df) == 54305
)

verificar(
    "Total de 38 classes",
    df["classe"].nunique() == 38
)

verificar(
    "Total de 20015 grupos",
    df["grupo_experimental"].nunique() == 20015
)

verificar(
    "Ausencia de caminhos repetidos",
    df["caminho"].is_unique
)

verificar(
    "Todos os grupos preenchidos",
    (df["grupo_experimental"] != "").all()
)

verificar(
    "Splits validos",
    set(df["split"]) == {"train", "val", "test"}
)

# =====================================================
# ETAPA 2 - INTEGRIDADE DOS ARQUIVOS
# =====================================================

print("\nETAPA 2 - Integridade dos arquivos")

arquivos_originais = {
    str(p)
    for p in PLANTVILLAGE.rglob("*")
    if p.is_file()
    and p.suffix.lower() in EXTENSOES
}

arquivos_manifesto = set(df["caminho"])

ausentes = arquivos_manifesto - arquivos_originais

nao_incluidos = arquivos_originais - arquivos_manifesto

print("Arquivos ausentes:", len(ausentes))
print("Arquivos nao incluidos:", len(nao_incluidos))

verificar(
    "Todos os arquivos do manifesto existem",
    len(ausentes) == 0
)

verificar(
    "Todas as imagens originais foram incluidas",
    len(nao_incluidos) == 0
)

verificar(
    "Classes correspondem as pastas originais",
    all(
        Path(caminho).parent.name == classe
        for caminho, classe in zip(
            df["caminho"],
            df["classe"]
        )
    )
)

# =====================================================
# ETAPA 3 - VALIDAR GRUPOS EXPERIMENTAIS
# =====================================================

print("\nETAPA 3 - Independencia dos grupos")

grupos_split = df.groupby(
    "grupo_experimental"
)["split"].nunique()

grupos_separados = grupos_split[
    grupos_split > 1
]

print(
    "Grupos compartilhados:",
    len(grupos_separados)
)

verificar(
    "Nenhum grupo experimental separado",
    len(grupos_separados) == 0
)

# =====================================================
# ETAPA 4 - VALIDAR LEAF_ID
# =====================================================

print("\nETAPA 4 - Identificadores de folhas")

identificadas = df[
    (df["status"] == "IDENTIFICADO")
    & (df["leaf_id"] != "")
]

folhas_split = identificadas.groupby(
    "leaf_id"
)["split"].nunique()

folhas_separadas = folhas_split[
    folhas_split > 1
]

print(
    "Folhas compartilhadas:",
    len(folhas_separadas)
)

verificar(
    "Nenhum leaf_id compartilhado",
    len(folhas_separadas) == 0
)

# =====================================================
# ETAPA 5 - IDENTIFICADORES ORIGINAIS
# =====================================================

print("\nETAPA 5 - Identificadores repetidos")

identificadores = df[
    df["identificador"] != ""
].copy()

grupos = identificadores.groupby(
    ["classe", "identificador"]
).agg(
    splits=("split", "nunique"),
    sem_mapeamento=(
        "status",
        lambda s: (s == "SEM_MAPEAMENTO").sum()
    )
)

conflitos = grupos[
    (grupos["splits"] > 1)
    & (grupos["sem_mapeamento"] > 0)
]

print(
    "Identificadores compartilhados:",
    len(conflitos)
)

verificar(
    "Identificadores repetidos preservados",
    len(conflitos) == 0
)

# =====================================================
# ETAPA 6 - RECALCULAR HASH SHA-256
# =====================================================

print("\nETAPA 6 - Auditoria independente SHA-256")

hashes = {}

for numero, linha in enumerate(
    df.itertuples(index=False),
    start=1
):

    caminho = Path(linha.caminho)

    if not caminho.is_file():
        continue

    sha256 = hashlib.sha256()

    with caminho.open("rb") as arquivo:

        for bloco in iter(
            lambda: arquivo.read(1024 * 1024),
            b""
        ):

            sha256.update(bloco)

    hash_imagem = sha256.hexdigest()

    hashes.setdefault(
        hash_imagem,
        set()
    ).add(linha.split)

    if numero % 5000 == 0:

        print(
            f"Processadas: {numero}/{len(df)}"
        )

hashes_compartilhados = {
    h: splits
    for h, splits in hashes.items()
    if len(splits) > 1
}

print(
    "Hashes compartilhados:",
    len(hashes_compartilhados)
)

verificar(
    "Ausencia de duplicatas exatas entre splits",
    len(hashes_compartilhados) == 0
    and len(ausentes) == 0
)

# =====================================================
# ETAPA 7 - VALIDAR CLASSES E ROTULOS
# =====================================================

print("\nETAPA 7 - Classes e rotulos")

classes = sorted(df["classe"].unique())

indices_esperados = {
    classe: indice
    for indice, classe in enumerate(classes)
}

verificar(
    "Indices das classes consistentes",
    (
        df["classe"].map(indices_esperados)
        == df["indice_classe"]
    ).all()
)

for split in ["train", "val", "test"]:

    dados = df[df["split"] == split]

    verificar(
        f"38 classes presentes em {split}",
        dados["classe"].nunique() == 38
    )

# =====================================================
# ETAPA 8 - DISTRIBUICAO FINAL
# =====================================================

print("\nETAPA 8 - Distribuicao final")

for split in ["train", "val", "test"]:

    dados = df[df["split"] == split]

    quantidade = len(dados)

    percentual = quantidade / len(df) * 100

    print(
        f"{split}: {quantidade} imagens "
        f"({percentual:.2f}%)"
    )

# =====================================================
# SALVAR RELATORIO
# =====================================================

resultado = pd.DataFrame(verificacoes)

resultado.to_csv(SAIDA, index=False)

aprovadas = (
    resultado["resultado"] == "APROVADO"
).sum()

reprovadas = (
    resultado["resultado"] == "REPROVADO"
).sum()

print("\n" + "=" * 60)
print("RESULTADO FINAL DA VALIDACAO")
print("=" * 60)

print("Total de verificacoes:", len(resultado))
print("Aprovadas:", aprovadas)
print("Reprovadas:", reprovadas)

if reprovadas == 0:

    print("STATUS: MANIFESTO APROVADO")

else:

    print("STATUS: MANIFESTO REPROVADO")

print("\nRelatorio salvo em:", SAIDA)
print("Nenhum arquivo original foi modificado.")

if reprovadas > 0:
    raise SystemExit(1)