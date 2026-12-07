from pathlib import Path
import pandas as pd

PASTA_TESTE = Path("datasets/plantdoc/test")

ARQUIVO_EXCLUSOES = Path(
    "results/exclusoes_plantdoc_test.csv"
)

ARQUIVO_SAIDA = Path(
    "results/manifesto_teste_externo_limpo.csv"
)

# Carregar imagens que devem ser excluídas
df_exclusoes = pd.read_csv(ARQUIVO_EXCLUSOES)

excluidas = set(df_exclusoes["imagem_teste"])

# Localizar todas as imagens do teste original
extensoes = {".jpg", ".jpeg", ".png"}

registros = []

for imagem in sorted(PASTA_TESTE.rglob("*")):

    if not imagem.is_file():
        continue

    if imagem.suffix.lower() not in extensoes:
        continue

    caminho = str(imagem)

    if caminho in excluidas:
        continue

    registros.append({
        "imagem": caminho,
        "classe": imagem.parent.name,
        "conjunto": "PlantDoc",
        "split": "external_test"
    })

# Criar manifesto
df = pd.DataFrame(registros)

df.to_csv(ARQUIVO_SAIDA, index=False)

print("=" * 55)
print("MANIFESTO DO TESTE EXTERNO LIMPO")
print("=" * 55)

print(f"Imagens no manifesto: {len(df)}")
print(f"Classes encontradas: {df['classe'].nunique()}")
print(f"Arquivo salvo: {ARQUIVO_SAIDA}")
print("Arquivos originais preservados.")