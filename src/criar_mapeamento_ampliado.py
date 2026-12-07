from pathlib import Path
import pandas as pd

# =====================================================
# CONFIGURACOES
# =====================================================

PASTA_TREINO = Path("datasets/plantdoc/train")
PASTA_TESTE = Path("datasets/plantdoc/test")
PASTA_PLANTVILLAGE = Path("datasets/plantvillage/raw/color")

MAPEAMENTO_ANTERIOR = Path(
    "results/mapeamento_classes_revisado.csv"
)

MANIFESTO_TESTE = Path(
    "results/manifesto_teste_externo_limpo.csv"
)

SAIDA = Path(
    "results/mapeamento_classes_ampliado.csv"
)

EXTENSOES = {".jpg", ".jpeg", ".png"}

# =====================================================
# CARREGAR INFORMACOES ANTERIORES
# =====================================================

anterior = pd.read_csv(MAPEAMENTO_ANTERIOR)
teste_limpo = pd.read_csv(MANIFESTO_TESTE)

contagens_teste = teste_limpo["classe"].value_counts()

mapeamento = {}

# Recuperar as 15 correspondencias anteriores
for _, linha in anterior.iterrows():

    mapeamento[linha["classe_plantdoc"]] = (
        linha["classe_plantvillage"],
        "CANDIDATA",
        "Correspondencia nominal registrada anteriormente."
    )

# =====================================================
# NOVAS CORRESPONDENCIAS CANDIDATAS
# =====================================================

mapeamento.update({

    "Apple leaf": (
        "Apple___healthy",
        "AMBIGUA",
        "Categoria generica com imagens de frutos."
    ),

    "Bell_pepper leaf": (
        "Pepper,_bell___healthy",
        "AMBIGUA",
        "Categoria generica com possiveis alteracoes foliares."
    ),

    "Bell_pepper leaf spot": (
        "Pepper,_bell___Bacterial_spot",
        "CANDIDATA",
        "Manchas foliares sem confirmacao do agente causal."
    ),

    "Blueberry leaf": (
        "Blueberry___healthy",
        "AMBIGUA",
        "Amostras com diferentes coloracoes foliares."
    ),

    "Cherry leaf": (
        "Cherry_(including_sour)___healthy",
        "CANDIDATA",
        "Amostras predominantemente verdes."
    ),

    "Corn leaf blight": (
        "Corn_(maize)___Northern_Leaf_Blight",
        "CANDIDATA",
        "Lesoes alongadas compativeis, sem confirmacao etiologica."
    ),

    "Peach leaf": (
        "Peach___healthy",
        "AMBIGUA",
        "Presenca de fotografias com frutos em destaque."
    ),

    "Raspberry leaf": (
        "Raspberry___healthy",
        "AMBIGUA",
        "Presenca de folhas com manchas e amarelamento."
    ),

    "Soyabean leaf": (
        "Soybean___healthy",
        "AMBIGUA",
        "Algumas amostras apresentam alteracoes de coloracao."
    ),

    "Strawberry leaf": (
        "Strawberry___healthy",
        "CANDIDATA",
        "Amostras predominantemente verdes."
    ),

    "Tomato leaf": (
        "Tomato___healthy",
        "AMBIGUA",
        "Categoria generica com folhas, frutos e plantas inteiras."
    ),

    "grape leaf": (
        "Grape___healthy",
        "CANDIDATA",
        "Amostras predominantemente verdes."
    ),

    "Tomato two spotted spider mites leaf": (
        "Tomato___Spider_mites Two-spotted_spider_mite",
        "DIRETA",
        "Correspondencia nominal especifica, sem imagens no teste."
    )

})

# =====================================================
# CORRESPONDENCIAS NOMINAIS ESPECIFICAS
# =====================================================

classes_diretas = {

    "Apple Scab Leaf",
    "Corn Gray leaf spot",
    "Potato leaf early blight",
    "Potato leaf late blight",
    "Squash Powdery mildew leaf",
    "Tomato Early blight leaf",
    "Tomato Septoria leaf spot",
    "Tomato leaf bacterial spot",
    "Tomato leaf late blight",
    "Tomato leaf mosaic virus",
    "grape leaf black rot"

}

for classe in classes_diretas:

    destino, _, _ = mapeamento[classe]

    mapeamento[classe] = (
        destino,
        "DIRETA",
        "Correspondencia nominal especifica entre os datasets."
    )

# =====================================================
# FUNCAO PARA CONTAGEM DE IMAGENS
# =====================================================

def contar_imagens(pasta):

    if not pasta.is_dir():
        return 0

    return sum(
        1 for p in pasta.iterdir()
        if p.is_file()
        and p.suffix.lower() in EXTENSOES
    )

# =====================================================
# CONSTRUIR MAPEAMENTO COMPLETO
# =====================================================

registros = []

classes_plantdoc = sorted({
    p.name
    for raiz in (PASTA_TREINO, PASTA_TESTE)
    for p in raiz.iterdir()
    if p.is_dir()
})

for classe in classes_plantdoc:

    destino, status, justificativa = mapeamento.get(
        classe,
        ("", "SEM_CORRESPONDENCIA", "Nao mapeada.")
    )

    quantidade_treino = contar_imagens(
        PASTA_TREINO / classe
    )

    quantidade_teste = contar_imagens(
        PASTA_TESTE / classe
    )

    quantidade_teste_limpo = int(
        contagens_teste.get(classe, 0)
    )

    quantidade_plantvillage = (
        contar_imagens(PASTA_PLANTVILLAGE / destino)
        if destino else 0
    )

    registros.append({

        "classe_plantdoc": classe,
        "classe_plantvillage": destino,

        "plantdoc_treino": quantidade_treino,
        "plantdoc_teste_original": quantidade_teste,
        "plantdoc_teste_limpo": quantidade_teste_limpo,

        "plantvillage": quantidade_plantvillage,

        "destino_existe": bool(destino) and (
            PASTA_PLANTVILLAGE / destino
        ).is_dir(),

        "status": status,
        "justificativa": justificativa,

        "validacao_semantica": "PENDENTE"

    })

# =====================================================
# SALVAR RESULTADO
# =====================================================

df = pd.DataFrame(registros)

df.to_csv(SAIDA, index=False)

print("=" * 60)
print("MAPEAMENTO AMPLIADO DO PLANTDOC")
print("=" * 60)

print("Classes analisadas:", len(df))

print("\nDISTRIBUICAO DAS CORRESPONDENCIAS:")
print(df["status"].value_counts().to_string())

print("\nTOTAL DE IMAGENS:")

print("PlantDoc treino:",
      df["plantdoc_treino"].sum())

print("PlantDoc teste original:",
      df["plantdoc_teste_original"].sum())

print("PlantDoc teste limpo:",
      df["plantdoc_teste_limpo"].sum())

print("\nDestinos inexistentes:",
      (~df["destino_existe"]).sum())

print("\nArquivo salvo:", SAIDA)
print("Arquivos anteriores preservados.")