import csv
import hashlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

ARQUIVO = Path("results/duplicatas_perceptuais_plantdoc.csv")
SAIDA = Path("results/inspecao_pares_perceptuais.png")


def sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(65536), b""):
            h.update(bloco)
    return h.hexdigest()


pares = []

with ARQUIVO.open(encoding="utf-8") as f:
    for linha in csv.DictReader(f):
        if sha256(linha["imagem_teste"]) != sha256(linha["imagem_treino"]):
            pares.append(linha)

if not pares:
    print("Nenhum par diferente encontrado.")
    raise SystemExit

fig, eixos = plt.subplots(len(pares), 2, figsize=(14, 4 * len(pares)))

if len(pares) == 1:
    eixos = [eixos]

for i, par in enumerate(pares):
    for coluna, chave in enumerate(("imagem_teste", "imagem_treino")):
        caminho = par[chave]
        imagem = Image.open(caminho).convert("RGB")
        eixos[i][coluna].imshow(imagem)
        classe = par["classe_teste"] if coluna == 0 else par["classe_treino"]
        conjunto = "TESTE" if coluna == 0 else "TREINO"
        eixos[i][coluna].set_title(
            f"{conjunto}: {classe}\n{Path(caminho).name}"
        )
        eixos[i][coluna].axis("off")

    eixos[i][1].set_xlabel(f"Distância pHash: {par['distancia_phash']}")

plt.tight_layout()
plt.savefig(SAIDA, dpi=150, bbox_inches="tight")
plt.close()

print(f"Pares para inspeção visual: {len(pares)}")
print(f"Imagem salva em: {SAIDA}")
