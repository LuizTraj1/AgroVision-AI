from pathlib import Path
from collections import defaultdict
import pandas as pd

# =====================================================
# CONFIGURACOES
# =====================================================

AUDITORIA_LEAF = Path(
    "results/auditoria_leaf_map_revisada.csv"
)

AUDITORIA_DUPLICATAS = Path(
    "results/duplicatas.csv"
)

SAIDA = Path(
    "results/grupos_plantvillage.csv"
)

# =====================================================
# CARREGAR DADOS
# =====================================================

df = pd.read_csv(
    AUDITORIA_LEAF,
    keep_default_na=False
)

df = df.sort_values("caminho").reset_index(drop=True)

duplicatas = pd.read_csv(AUDITORIA_DUPLICATAS)

duplicatas = duplicatas[
    duplicatas["conjunto"] == "PlantVillage"
]

total = len(df)

assert df["caminho"].is_unique, "Caminhos repetidos na auditoria"

print("=" * 60)
print("CONSTRUCAO DOS GRUPOS EXPERIMENTAIS")
print("=" * 60)

print("Imagens carregadas:", total)

# =====================================================
# UNION-FIND
# =====================================================

class UnionFind:

    def __init__(self, tamanho):

        self.parent = list(range(tamanho))
        self.rank = [0] * tamanho

    def find(self, x):

        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])

        return self.parent[x]

    def union(self, a, b):

        raiz_a = self.find(a)
        raiz_b = self.find(b)

        if raiz_a == raiz_b:
            return

        if self.rank[raiz_a] < self.rank[raiz_b]:

            self.parent[raiz_a] = raiz_b

        elif self.rank[raiz_a] > self.rank[raiz_b]:

            self.parent[raiz_b] = raiz_a

        else:

            self.parent[raiz_b] = raiz_a
            self.rank[raiz_a] += 1


uf = UnionFind(total)

# =====================================================
# FUNCAO PARA UNIR GRUPOS
# =====================================================

def unir_grupo(indices):

    if len(indices) < 2:
        return

    primeiro = indices[0]

    for indice in indices[1:]:

        uf.union(primeiro, indice)


# =====================================================
# ETAPA 1 - AGRUPAMENTO POR LEAF_ID
# =====================================================

print("\nETAPA 1 - Agrupando por leaf_id")

identificadas = df[
    (df["status"] == "IDENTIFICADO")
    & (df["leaf_id"] != "")
]

grupos_leaf = identificadas.groupby("leaf_id")

for leaf_id, grupo in grupos_leaf:

    unir_grupo(grupo.index.tolist())

print("Grupos leaf_id:", len(grupos_leaf))

print(
    "Imagens identificadas:",
    len(identificadas)
)

# =====================================================
# ETAPA 2 - IDENTIFICADORES REPETIDOS
# =====================================================

print("\nETAPA 2 - Agrupando identificadores repetidos")

total_grupos_identificador = 0
total_imagens_identificador = 0

grupos_identificador = df[
    df["identificador"] != ""
].groupby(
    ["classe", "identificador"]
)

for chave, grupo in grupos_identificador:

    if len(grupo) < 2:
        continue

    if not (
        grupo["status"] == "SEM_MAPEAMENTO"
    ).any():

        continue

    unir_grupo(grupo.index.tolist())

    total_grupos_identificador += 1

    total_imagens_identificador += len(grupo)

print(
    "Grupos adicionais:",
    total_grupos_identificador
)

print(
    "Imagens envolvidas:",
    total_imagens_identificador
)

# =====================================================
# ETAPA 3 - DUPLICATAS SHA-256
# =====================================================

print("\nETAPA 3 - Agrupando duplicatas SHA-256")

indice_por_caminho = {

    caminho: indice

    for indice, caminho in enumerate(df["caminho"])

}

grupos_sha = 0

caminhos_nao_encontrados = []

for hash_imagem, grupo in duplicatas.groupby("hash"):

    indices = []

    for caminho in grupo["caminho"]:

        if caminho in indice_por_caminho:

            indices.append(
                indice_por_caminho[caminho]
            )

        else:

            caminhos_nao_encontrados.append(caminho)

    if len(indices) > 1:

        unir_grupo(indices)

        grupos_sha += 1

print("Grupos SHA-256:", grupos_sha)

print(
    "Caminhos nao encontrados:",
    len(caminhos_nao_encontrados)
)

if caminhos_nao_encontrados:

    raise RuntimeError(
        "Existem caminhos da auditoria SHA-256 "
        "ausentes na auditoria leaf-map."
    )

# =====================================================
# ETAPA 4 - CONSTRUIR GRUPOS DEFINITIVOS
# =====================================================

print("\nETAPA 4 - Consolidando os agrupamentos")

componentes = defaultdict(list)

for indice in range(total):

    raiz = uf.find(indice)

    componentes[raiz].append(indice)

# Ordenar grupos para gerar identificadores reproduziveis

grupos_ordenados = sorted(
    componentes.values(),
    key=lambda indices: min(indices)
)

df["grupo_experimental"] = ""

for numero, indices in enumerate(
    grupos_ordenados,
    start=1
):

    grupo_id = f"PV_{numero:06d}"

    df.loc[
        indices,
        "grupo_experimental"
    ] = grupo_id

# =====================================================
# ETAPA 5 - AUDITORIA DOS GRUPOS
# =====================================================

resumo = df.groupby(
    "grupo_experimental"
).agg(

    quantidade_imagens=("caminho", "size"),

    quantidade_classes=("classe", "nunique")

)

conflitos = resumo[
    resumo["quantidade_classes"] > 1
]

df["tamanho_grupo"] = df[
    "grupo_experimental"
].map(
    resumo["quantidade_imagens"]
)

# =====================================================
# SALVAR RESULTADOS
# =====================================================

SAIDA.parent.mkdir(
    parents=True,
    exist_ok=True
)

df.to_csv(SAIDA, index=False)

# =====================================================
# RESUMO FINAL
# =====================================================

print("\n" + "=" * 60)
print("RESULTADO DO AGRUPAMENTO")
print("=" * 60)

print("Total de imagens:", len(df))

print("Total de classes:", df["classe"].nunique())

print("Total de grupos:", len(resumo))

print(
    "Grupos individuais:",
    (resumo["quantidade_imagens"] == 1).sum()
)

print(
    "Grupos com multiplas imagens:",
    (resumo["quantidade_imagens"] > 1).sum()
)

print(
    "Maior grupo:",
    resumo["quantidade_imagens"].max()
)

print(
    "Grupos com conflito de classes:",
    len(conflitos)
)

print(
    "Imagens sem grupo:",
    (df["grupo_experimental"] == "").sum()
)

if not conflitos.empty:

    print("\nATENCAO: GRUPOS COM CONFLITOS")

    for grupo_id in conflitos.index:

        grupo = df[
            df["grupo_experimental"] == grupo_id
        ]

        print("\nGrupo:", grupo_id)

        print(
            "Classes:",
            grupo["classe"].unique().tolist()
        )

print("\nArquivo salvo:", SAIDA)

print("Nenhuma imagem original foi modificada.")

print("Nenhuma divisao de dados foi realizada.")