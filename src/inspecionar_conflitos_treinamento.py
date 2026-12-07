
import csv
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


# =====================================================
# CONFIGURAÇÕES
# =====================================================

ENTRADA = Path("results/auditoria_consolidada_plantdoc.csv")
SAIDA = Path("results/inspecao_conflitos_treinamento.png")

LARGURA = 1200
ALTURA_IMAGEM = 230
ALTURA_TEXTO = 100
ESPACO = 20
MARGEM = 25

LARGURA_COLUNA = (LARGURA - 3 * MARGEM) // 2


# =====================================================
# FONTES
# =====================================================

try:
    fonte_titulo = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22
    )
    fonte_texto = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15
    )
    fonte_destaque = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16
    )
except OSError:
    fonte_titulo = ImageFont.load_default()
    fonte_texto = ImageFont.load_default()
    fonte_destaque = ImageFont.load_default()


# =====================================================
# LER OS PARES COM CONFLITO
# =====================================================

pares = []

with ENTRADA.open("r", encoding="utf-8") as arquivo:
    leitor = csv.DictReader(arquivo)

    for linha in leitor:
        if linha["decisao"] not in (
            "DUPLICATA EXATA CONFIRMADA",
            "DUPLICATA VISUAL CONFIRMADA",
        ):
            continue

        if linha["conflito_rotulo"].lower() == "true":
            pares.append(linha)


if not pares:
    raise RuntimeError("Nenhum par com conflito foi encontrado.")


# =====================================================
# FUNÇÕES AUXILIARES
# =====================================================

def carregar_imagem(caminho):
    caminho = Path(caminho)

    with Image.open(caminho) as original:
        imagem = ImageOps.exif_transpose(original).convert("RGB")
        imagem.thumbnail((LARGURA_COLUNA - 20, ALTURA_IMAGEM - 15))
        return imagem.copy()


def desenhar_imagem(draw, caminho, x, y):
    try:
        imagem = carregar_imagem(caminho)

        fundo = Image.new(
            "RGB",
            (LARGURA_COLUNA, ALTURA_IMAGEM),
            "white"
        )

        pos_x = (LARGURA_COLUNA - imagem.width) // 2
        pos_y = (ALTURA_IMAGEM - imagem.height) // 2

        fundo.paste(imagem, (pos_x, pos_y))

        draw.rectangle(
            [x, y, x + LARGURA_COLUNA, y + ALTURA_IMAGEM],
            outline="#888888",
            width=2
        )

        tela.paste(fundo, (x, y))

    except Exception as erro:
        draw.rectangle(
            [x, y, x + LARGURA_COLUNA, y + ALTURA_IMAGEM],
            outline="red",
            width=2
        )
        draw.text(
            (x + 10, y + 10),
            f"Erro ao abrir imagem:\n{erro}",
            fill="red",
            font=fonte_texto
        )


# =====================================================
# DIMENSIONAR A FOLHA
# =====================================================

ALTURA_LINHA = ALTURA_IMAGEM + ALTURA_TEXTO + ESPACO

ALTURA_TOTAL = (
    MARGEM * 2
    + 100
    + len(pares) * ALTURA_LINHA
)

tela = Image.new(
    "RGB",
    (LARGURA, ALTURA_TOTAL),
    "#eeeeee"
)

draw = ImageDraw.Draw(tela)


# =====================================================
# TÍTULO
# =====================================================

draw.text(
    (MARGEM, MARGEM),
    "INSPEÇÃO VISUAL - CONFLITOS DE RÓTULO",
    fill="#111111",
    font=fonte_titulo
)

draw.text(
    (MARGEM, MARGEM + 40),
    f"Total de pares analisados: {len(pares)}",
    fill="#333333",
    font=fonte_texto
)


# =====================================================
# GERAR PAINEL
# =====================================================

for indice, par in enumerate(pares):

    y = MARGEM + 100 + indice * ALTURA_LINHA

    x_teste = MARGEM
    x_treino = 2 * MARGEM + LARGURA_COLUNA

    # Cabeçalhos
    draw.text(
        (x_teste, y),
        "IMAGEM DO TESTE",
        fill="#1b5e20",
        font=fonte_destaque
    )

    draw.text(
        (x_treino, y),
        "IMAGEM DO TREINAMENTO",
        fill="#0d47a1",
        font=fonte_destaque
    )

    y_imagem = y + 25

    # Imagens
    desenhar_imagem(
        draw,
        par["imagem_teste"],
        x_teste,
        y_imagem
    )

    desenhar_imagem(
        draw,
        par["imagem_treino"],
        x_treino,
        y_imagem
    )

    # Informações do par
    y_texto = y_imagem + ALTURA_IMAGEM + 8

    classe_teste = par["classe_teste"]
    classe_treino = par["classe_treino"]

    draw.text(
        (x_teste, y_texto),
        "Classe: " + classe_teste,
        fill="#222222",
        font=fonte_texto
    )

    draw.text(
        (x_treino, y_texto),
        "Classe: " + classe_treino,
        fill="#222222",
        font=fonte_texto
    )

    draw.text(
        (x_teste, y_texto + 25),
        "Arquivo: " + Path(par["imagem_teste"]).name[:55],
        fill="#555555",
        font=fonte_texto
    )

    draw.text(
        (x_treino, y_texto + 25),
        "Arquivo: " + Path(par["imagem_treino"]).name[:55],
        fill="#555555",
        font=fonte_texto
    )

    draw.line(
        (MARGEM, y + ALTURA_LINHA - 5,
         LARGURA - MARGEM, y + ALTURA_LINHA - 5),
        fill="#aaaaaa",
        width=2
    )


# =====================================================
# SALVAR
# =====================================================

SAIDA.parent.mkdir(parents=True, exist_ok=True)

tela.save(SAIDA)

print("\nINSPEÇÃO VISUAL GERADA")
print("=" * 50)
print(f"Pares com conflito: {len(pares)}")
print(f"Imagem salva em: {SAIDA}")
print("Nenhum arquivo original foi modificado.")
