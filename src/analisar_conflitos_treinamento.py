
import csv
from pathlib import Path
from collections import defaultdict

ENTRADA = Path("results/auditoria_consolidada_plantdoc.csv")
SAIDA = Path("results/conflitos_treinamento_plantdoc.csv")

grupos = defaultdict(list)

# Ler as relações da auditoria consolidada
with ENTRADA.open("r", encoding="utf-8") as arquivo:
    leitor = csv.DictReader(arquivo)

    for linha in leitor:

        if linha["decisao"] not in (
            "DUPLICATA EXATA CONFIRMADA",
            "DUPLICATA VISUAL CONFIRMADA",
        ):
            continue

        if linha["conflito_rotulo"].lower() != "true":
            continue

        caminho_treino = linha["imagem_treino"]

        grupos[caminho_treino].append(linha)


resultados = []

for imagem_treino, pares in grupos.items():

    classes_treino = sorted({
        p["classe_treino"] for p in pares
    })

    classes_teste = sorted({
        p["classe_teste"] for p in pares
    })

    resultados.append({
        "imagem_treino": imagem_treino,
        "classe_treino": " | ".join(classes_treino),
        "classes_teste_relacionadas": " | ".join(classes_teste),
        "quantidade_pares": len(pares),
        "imagens_teste_relacionadas": " | ".join(
            sorted({p["imagem_teste"] for p in pares})
        ),
    })


campos = [
    "imagem_treino",
    "classe_treino",
    "classes_teste_relacionadas",
    "quantidade_pares",
    "imagens_teste_relacionadas",
]

SAIDA.parent.mkdir(parents=True, exist_ok=True)

with SAIDA.open("w", newline="", encoding="utf-8") as arquivo:
    escritor = csv.DictWriter(arquivo, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(resultados)


print("\nANÁLISE DOS CONFLITOS NO TREINAMENTO")
print("=" * 55)

print(f"Imagens únicas de treinamento envolvidas: {len(resultados)}")

print("\nDETALHAMENTO:")

for r in resultados:
    print("\nImagem de treinamento:", Path(r["imagem_treino"]).name)
    print("Classe no treinamento:", r["classe_treino"])
    print("Classes relacionadas no teste:", r["classes_teste_relacionadas"])
    print("Pares relacionados:", r["quantidade_pares"])

print(f"\nRelatório salvo em: {SAIDA}")
