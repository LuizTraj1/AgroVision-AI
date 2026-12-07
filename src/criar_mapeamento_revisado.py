from pathlib import Path
import pandas as pd

ARQUIVO_MAPEAMENTO = Path("results/mapeamento_classes.csv")
ARQUIVO_TESTE = Path("results/manifesto_teste_externo_limpo.csv")
ARQUIVO_SAIDA = Path("results/mapeamento_classes_revisado.csv")

# Carregar dados
mapeamento = pd.read_csv(ARQUIVO_MAPEAMENTO)
teste = pd.read_csv(ARQUIVO_TESTE)

# Contagem atual de imagens no teste externo
contagens_teste = teste["classe"].value_counts()

# Atualizar informações
mapeamento["plantdoc_teste_atual"] = (
    mapeamento["classe_plantdoc"]
    .map(contagens_teste)
    .fillna(0)
    .astype(int)
)

# Adicionar campos para revisão científica
mapeamento["justificativa"] = ""
mapeamento["validacao_semantica"] = "PENDENTE"

# Salvar novo arquivo
mapeamento.to_csv(ARQUIVO_SAIDA, index=False)

print("=" * 55)
print("MAPEAMENTO REVISADO GERADO")
print("=" * 55)

print("Correspondências registradas:", len(mapeamento))
print(
    "Imagens de teste representadas:",
    mapeamento["plantdoc_teste_atual"].sum()
)
print("Validações pendentes:", len(mapeamento))
print("Arquivo:", ARQUIVO_SAIDA)
print("Arquivo original preservado.")