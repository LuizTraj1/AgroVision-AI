from pathlib import Path
import random
import pandas as pd
from PIL import Image, ImageDraw, ImageFont, ImageOps

# =====================================================
# CONFIGURAÇÕES
# =====================================================

PASTA_TREINO = Path("datasets/plantdoc/train")

MAPEAMENTO = Path("results/mapeamento_classes.csv")

MANIFESTO = Path("results/manifesto_teste_externo_limpo.csv")

SAIDA = Path("results/inspecao_classes_sem_mapeamento.png")

AMOSTRAS_POR_CLASSE = 5
SEMENTE = 42

LARGURA_IMAGEM = 240
ALTURA_IMAGEM = 200
ALTURA_TITULO = 45
ESPACO = 15
MARGEM = 20

random.seed(SEMENTE)

# =====================================================
# IDENTIFICAR CLASSES SEM MAPEAMENTO
# =====================================================

mapeamento = pd.read_csv(MAPEAMENTO)
manifesto = pd.read_csv(MANIFESTO)

classes_mapeadas = set(mapeamento["classe_plantdoc"])
classes_teste = set(manifesto["classe"])

classes_pendentes = sorted(
    classes_teste - classes_mapeadas
)

# =====================================================
# CONFIGURAR PAINEL
# =====================================================

largura = (
    AMOSTRAS_POR_CLASSE * LARGURA_IMAGEM
    + (AMOSTRAS_POR_CLASSE - 1) * ESPACO
    + 2 * MARGEM
)

altura_linha = ALTURA_IMAGEM + ALTURA_TITULO + ESPACO

altura = len(classes_pendentes) * altura_linha + 2 * MARGEM

painel = Image.new(
    "RGB",
    (largura, altura),
    "white"
)

draw = ImageDraw.Draw(painel)

try:
    fonte = ImageFont.truetype("DejaVuSans.ttf", 22)
except OSError:
    fonte = ImageFont.load_default()

# =====================================================
# SELECIONAR E ORGANIZAR IMAGENS
# =====================================================

extensoes = {".jpg", ".jpeg", ".png"}

total_amostras = 0

for indice, classe in enumerate(classes_pendentes):

    pasta = PASTA_TREINO / classe

    imagens = sorted([
        p for p in pasta.iterdir()
        if p.is_file()
        and p.suffix.lower() in extensoes
    ])

    amostras = random.sample(
        imagens,
        min(AMOSTRAS_POR_CLASSE, len(imagens))
    )

    y = MARGEM + indice * altura_linha

    draw.text(
        (MARGEM, y),
        f"{indice + 1}. {classe}",
        fill="black",
        font=fonte
    )

    for coluna, caminho in enumerate(amostras):

        x = MARGEM + coluna * (
            LARGURA_IMAGEM + ESPACO
        )

        with Image.open(caminho) as imagem:

            imagem = ImageOps.exif_transpose(imagem)
            imagem = imagem.convert("RGB")

            imagem = ImageOps.contain(
                imagem,
                (LARGURA_IMAGEM, ALTURA_IMAGEM)
            )

            painel.paste(
                imagem,
                (
                    x + (LARGURA_IMAGEM - imagem.width) // 2,
                    y + ALTURA_TITULO
                    + (ALTURA_IMAGEM - imagem.height) // 2
                )
            )

        total_amostras += 1

    print(f"{classe}: {len(amostras)} amostras")

# =====================================================
# SALVAR RESULTADO
# =====================================================

SAIDA.parent.mkdir(parents=True, exist_ok=True)

painel.save(SAIDA)

print("\n" + "=" * 55)
print("INSPEÇÃO VISUAL CONCLUÍDA")
print("=" * 55)

print(f"Classes analisadas: {len(classes_pendentes)}")
print(f"Total de amostras: {total_amostras}")
print(f"Imagem salva em: {SAIDA}")
print("Nenhum arquivo original foi modificado.")