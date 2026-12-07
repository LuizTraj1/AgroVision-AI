
from pathlib import Path
from PIL import Image, ImageDraw
import random

# Pasta do conjunto de treinamento
pasta_dataset = Path("datasets/plantdoc/train")

# Onde a imagem de inspeção será salva
pasta_resultados = Path("results")
pasta_resultados.mkdir(exist_ok=True)

# Classes que precisam de validação
classes = [
    "Apple leaf",
    "Bell_pepper leaf",
    "Bell_pepper leaf spot",
    "Blueberry leaf",
    "Cherry leaf",
    "Corn leaf blight",
    "Peach leaf",
    "Raspberry leaf",
    "Soyabean leaf",
    "Strawberry leaf",
    "Tomato leaf",
    "grape leaf"
]

extensoes = {".jpg", ".jpeg", ".png", ".bmp"}

# Configuração da grade
largura_imagem = 300
altura_imagem = 210
altura_titulo = 45
altura_linha = altura_imagem + altura_titulo
colunas = 3

grade = Image.new(
    "RGB",
    (colunas * largura_imagem, len(classes) * altura_linha),
    "white"
)

desenho = ImageDraw.Draw(grade)

random.seed(42)

for indice, classe in enumerate(classes):

    pasta_classe = pasta_dataset / classe

    arquivos = [
        arquivo for arquivo in pasta_classe.iterdir()
        if arquivo.suffix.lower() in extensoes
    ]

    # Selecionar até 3 imagens
    amostras = random.sample(
        arquivos,
        min(3, len(arquivos))
    )

    y_base = indice * altura_linha

    desenho.text(
        (10, y_base + 10),
        f"{classe} ({len(arquivos)} imagens)",
        fill="black"
    )

    for coluna, arquivo in enumerate(amostras):

        try:
            imagem = Image.open(arquivo).convert("RGB")
            imagem.thumbnail((largura_imagem, altura_imagem))

            x = coluna * largura_imagem
            y = y_base + altura_titulo

            grade.paste(imagem, (x, y))

            desenho.text(
                (x + 5, y + altura_imagem - 20),
                arquivo.name[:35],
                fill="red"
            )

        except Exception as erro:
            print(f"Erro ao abrir {arquivo}: {erro}")

    print(f"{classe}: {len(amostras)} imagens selecionadas")

# Salvar resultado
arquivo_saida = pasta_resultados / "plantdoc_amostras.png"
grade.save(arquivo_saida)

print("\nInspeção concluída!")
print(f"Imagem salva em: {arquivo_saida}")
