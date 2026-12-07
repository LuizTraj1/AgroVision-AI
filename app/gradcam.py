import argparse
from pathlib import Path

import torch
import torch.nn.functional as F
import numpy as np

from PIL import Image, ImageOps
from matplotlib import colormaps

from app.inferencia import (
    carregar_modelo,
    preparar_imagem,
    classificar,
    TRANSFORMACAO
)


# =====================================================
# GERAR GRAD-CAM
# =====================================================

def gerar_gradcam(
    modelo,
    imagem,
    dispositivo,
    indice_classe=None
):

    modelo.eval()

    tensor = preparar_imagem(imagem)
    tensor = tensor.to(dispositivo)

    # Extrair mapas de caracteristicas.
    with torch.no_grad():
        ativacoes = modelo.features(tensor)

    # Calcular gradientes em relacao aos mapas,
    # inclusive nos modelos com backbone congelado.
    with torch.enable_grad():

        ativacoes = (
            ativacoes.detach().requires_grad_(True)
        )

        saida = modelo.avgpool(ativacoes)

        saida = torch.flatten(saida, 1)

        logits = modelo.classifier(saida)

        if indice_classe is None:

            indice_classe = int(
                logits.argmax(dim=1).item()
            )

        if not 0 <= indice_classe < logits.shape[1]:

            raise ValueError("Classe invalida.")

        pontuacao = logits[0, indice_classe]

        gradientes = torch.autograd.grad(
            outputs=pontuacao,
            inputs=ativacoes
        )[0]

    # Importancia de cada canal.
    pesos = gradientes.mean(
        dim=(2, 3),
        keepdim=True
    )

    # Combinacao ponderada dos mapas.
    mapa = (
        pesos * ativacoes.detach()
    ).sum(
        dim=1,
        keepdim=True
    )

    mapa = F.relu(mapa)

    if not torch.isfinite(mapa).all().item():

        raise RuntimeError(
            "Mapa Grad-CAM numericamente invalido."
        )

    formato_original = tuple(mapa.shape[-2:])

    # Normalizacao entre 0 e 1.
    minimo = mapa.min()
    amplitude = mapa.max() - minimo

    mapa_valido = amplitude.item() > 1e-12

    if mapa_valido:

        mapa = (mapa - minimo) / amplitude

    else:

        mapa = torch.zeros_like(mapa)

    # Redimensionar para a entrada da rede.
    mapa = F.interpolate(
        mapa,
        size=(224, 224),
        mode="bilinear",
        align_corners=False
    )

    mapa = (
        mapa.squeeze()
        .detach()
        .cpu()
        .numpy()
    )

    mapa = np.clip(mapa, 0, 1)

    # Reproduzir exatamente o recorte
    # utilizado pelo modelo.
    recorte = ImageOps.exif_transpose(imagem)
    recorte = recorte.convert("RGB")

    recorte = TRANSFORMACAO.transforms[0](
        recorte
    )

    recorte = TRANSFORMACAO.transforms[1](
        recorte
    )

    original = np.asarray(
        recorte,
        dtype=np.float32
    ) / 255.0

    # Aplicar escala de cores.
    mapa_colorido = colormaps["jet"](
        mapa
    )[:, :, :3]

    # Sobreposicao ponderada pela ativacao.
    alpha = 0.55 * mapa[:, :, None]

    sobreposicao = (
        original * (1 - alpha)
        + mapa_colorido * alpha
    )

    imagem_mapa = Image.fromarray(
        np.uint8(mapa_colorido * 255)
    )

    imagem_sobreposta = Image.fromarray(
        np.uint8(
            np.clip(sobreposicao, 0, 1) * 255
        )
    )

    return {
        "indice_classe": indice_classe,
        "recorte": recorte,
        "mapa_calor": imagem_mapa,
        "sobreposicao": imagem_sobreposta,
        "formato_ativacoes": formato_original,
        "mapa_valido": mapa_valido
    }


# =====================================================
# TESTE FUNCIONAL
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("imagem")

    parser.add_argument(
        "--experimento",
        default="E1"
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42
    )

    args = parser.parse_args()

    dispositivo = (
        "cuda" if torch.cuda.is_available()
        else "cpu"
    )

    modelo, classes = carregar_modelo(
        args.experimento,
        args.seed,
        dispositivo
    )

    with Image.open(args.imagem) as imagem:

        previsao = classificar(
            modelo,
            classes,
            imagem,
            dispositivo
        )[0]

        resultado = gerar_gradcam(
            modelo,
            imagem,
            dispositivo
        )

    assert (
        resultado["indice_classe"]
        == previsao["indice"]
    ), "Classe Grad-CAM divergente."

    assert resultado["mapa_valido"], (
        "Mapa sem contraste espacial."
    )

    pasta = Path("results/gradcam")

    pasta.mkdir(
        parents=True,
        exist_ok=True
    )

    resultado["recorte"].save(
        pasta / "imagem_entrada.png"
    )

    resultado["mapa_calor"].save(
        pasta / "mapa_calor.png"
    )

    resultado["sobreposicao"].save(
        pasta / "sobreposicao.png"
    )

    comparacao = Image.new(
        "RGB",
        (224 * 3, 224)
    )

    comparacao.paste(
        resultado["recorte"], (0, 0)
    )

    comparacao.paste(
        resultado["mapa_calor"], (224, 0)
    )

    comparacao.paste(
        resultado["sobreposicao"], (448, 0)
    )

    comparacao.save(
        pasta / "comparacao.png"
    )

    print("=" * 60)
    print("AGROVISION AI - GRAD-CAM")
    print("=" * 60)

    print("Experimento:", args.experimento)
    print("Semente:", args.seed)
    print("Dispositivo:", dispositivo)

    print("Classe:", previsao["classe"])

    print(
        "Confianca:",
        f'{previsao["probabilidade"] * 100:.2f}%'
    )

    print(
        "Resolucao das ativacoes:",
        resultado["formato_ativacoes"]
    )

    print("Mapa valido:", resultado["mapa_valido"])

    print(
        "Classe consistente com a inferencia: SIM"
    )

    print("\nArquivos gerados:")

    for arquivo in sorted(pasta.glob("*.png")):

        print(arquivo)

    print("\nTESTE GRAD-CAM APROVADO")


if __name__ == "__main__":
    main()
