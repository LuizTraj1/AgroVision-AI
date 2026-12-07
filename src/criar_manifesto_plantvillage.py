from pathlib import Path
import random
import pandas as pd

# =====================================================
# CONFIGURACOES
# =====================================================

SEMENTE = 42

ENTRADA = Path(
    "results/grupos_plantvillage.csv"
)

SAIDA = Path(
    "results/manifesto_plantvillage_38_classes.csv"
)

SAIDA_DISTRIBUICAO = Path(
    "results/distribuicao_plantvillage_38_classes.csv"
)

PROPORCOES = {
    "train": 0.70,
    "val": 0.15,
    "test": 0.15
}

rng = random.Random(SEMENTE)

# =====================================================
# CARREGAR DADOS
# =====================================================

df = pd.read_csv(
    ENTRADA,
    keep_default_na=False
)

df = df.sort_values(
    "caminho"
).reset_index(drop=True)

print("=" * 60)
print("DIVISAO EXPERIMENTAL DO PLANTVILLAGE")
print("=" * 60)

print("Total de imagens:", len(df))
print("Total de classes:", df["classe"].nunique())

print(
    "Total de grupos:",
    df["grupo_experimental"].nunique()
)

# =====================================================
# VALIDACOES INICIAIS
# =====================================================

assert len(df) == 54305, "Total de imagens inesperado"

assert df["classe"].nunique() == 38

assert df["caminho"].is_unique

assert (df["grupo_experimental"] != "").all()

classes_por_grupo = df.groupby(
    "grupo_experimental"
)["classe"].nunique()

assert classes_por_grupo.max() == 1, (
    "Existem grupos associados a classes diferentes"
)

# =====================================================
# DIVISAO ESTRATIFICADA POR GRUPOS
# =====================================================

df["split"] = ""

for classe, dados_classe in df.groupby("classe"):

    grupos = list(
        dados_classe.groupby("grupo_experimental")
    )

    total_classe = len(dados_classe)

    metas = {
        split: total_classe * proporcao
        for split, proporcao in PROPORCOES.items()
    }

    contagens = {
        split: 0
        for split in PROPORCOES
    }

    # Embaralhar de maneira reproduzivel
    rng.shuffle(grupos)

    # Distribuir primeiro os grupos maiores
    grupos.sort(
        key=lambda item: len(item[1]),
        reverse=True
    )

    for grupo_id, imagens_grupo in grupos:

        quantidade = len(imagens_grupo)

        # Selecionar o conjunto que minimiza
        # o desvio quadratico em relacao as metas
        def custo(split):

            return sum(
                (
                    contagens[s]
                    + (quantidade if s == split else 0)
                    - metas[s]
                ) ** 2 / metas[s]
                for s in PROPORCOES
            )

        split_escolhido = min(
            PROPORCOES,
            key=custo
        )

        df.loc[
            imagens_grupo.index,
            "split"
        ] = split_escolhido

        contagens[split_escolhido] += quantidade

    print(
        f"\n{classe}"
        f"\n  Train: {contagens['train']}"
        f" | Val: {contagens['val']}"
        f" | Test: {contagens['test']}"
    )

# =====================================================
# VALIDAR A DIVISAO
# =====================================================

assert (df["split"] != "").all()

splits_por_grupo = df.groupby(
    "grupo_experimental"
)["split"].nunique()

grupos_separados = (
    splits_por_grupo > 1
).sum()

assert grupos_separados == 0, (
    "Existem grupos separados entre conjuntos"
)

distribuicao = pd.crosstab(
    df["classe"],
    df["split"]
)

distribuicao = distribuicao.reindex(
    columns=["train", "val", "test"],
    fill_value=0
)

assert (distribuicao > 0).all().all(), (
    "Existe classe ausente em algum conjunto"
)

# =====================================================
# PREPARAR MANIFESTO
# =====================================================

df["dataset"] = "PlantVillage"

df["classe_plantvillage"] = df["classe"]

classes = sorted(df["classe"].unique())

indice_classes = {
    classe: indice
    for indice, classe in enumerate(classes)
}

df["indice_classe"] = df["classe"].map(
    indice_classes
)

# =====================================================
# SALVAR RESULTADOS
# =====================================================

SAIDA.parent.mkdir(
    parents=True,
    exist_ok=True
)

df.to_csv(
    SAIDA,
    index=False
)

distribuicao["total"] = distribuicao.sum(
    axis=1
)

distribuicao.to_csv(
    SAIDA_DISTRIBUICAO
)

# =====================================================
# RESUMO FINAL
# =====================================================

print("\n" + "=" * 60)
print("RESULTADO DA DIVISAO EXPERIMENTAL")
print("=" * 60)

print("Total de imagens:", len(df))

print("Total de classes:", df["classe"].nunique())

print(
    "Total de grupos:",
    df["grupo_experimental"].nunique()
)

for split in PROPORCOES:

    dados_split = df[df["split"] == split]

    quantidade = len(dados_split)

    percentual = quantidade / len(df) * 100

    print(f"\nConjunto: {split}")

    print("  Imagens:", quantidade)

    print(f"  Percentual: {percentual:.2f}%")

    print("  Classes:", dados_split["classe"].nunique())

    print(
        "  Grupos:",
        dados_split["grupo_experimental"].nunique()
    )

print("\nGrupos separados entre conjuntos:", grupos_separados)

print("Imagens sem split:", (df["split"] == "").sum())

print("Semente utilizada:", SEMENTE)

print("\nManifesto salvo em:", SAIDA)

print("Distribuicao salva em:", SAIDA_DISTRIBUICAO)

print("Nenhum arquivo original foi modificado.")