
import csv
from pathlib import Path
from collections import defaultdict

ENTRADA = Path("results/auditoria_consolidada_plantdoc.csv")
SAIDA = Path("results/analise_conflitos_duplicatas.csv")

grupos = defaultdict(list)

with ENTRADA.open("r", encoding="utf-8") as arquivo:
    leitor = csv.DictReader(arquivo)

    for linha in leitor:
        if linha["decisao"] not in (
            "DUPLICATA EXATA CONFIRMADA",
            "DUPLICATA VISUAL CONFIRMADA",
        ):
            continue

        grupos[linha["imagem_teste"]].append(linha)

resultados = []

for imagem_teste, pares in grupos.items():
    classes_treino = sorted({
        p["classe_treino"] for p in pares
    })

    classes_teste = sorted({
        p["classe_teste"] for p in pares
    })

    conflito = (
        len(set(classes_teste + classes_treino)) > 1
    )

    resultados.append({
        "imagem_teste": imagem_teste,
        "classe_teste": " | ".join(classes_teste),
        "classes_encontradas_treino": " | ".join(classes_treino),
        "quantidade_pares": len(pares),
        "conflito_rotulo": conflito,
        "imagens_treino": " | ".join(
            sorted({p["imagem_treino"] for p in pares})
        ),
    })

campos = [
    "imagem_teste",
    "classe_teste",
    "classes_encontradas_treino",
    "quantidade_pares",
    "conflito_rotulo",
    "imagens_treino",
]

with SAIDA.open("w", newline="", encoding="utf-8") as arquivo:
    escritor = csv.DictWriter(arquivo, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(resultados)

print("\nANÁLISE DE DUPLICATAS POR IMAGEM DE TESTE")
print("=" * 55)
print(f"Imagens únicas: {len(resultados)}")
print(f"Com conflito de rótulo: {sum(r['conflito_rotulo'] for r in resultados)}")
print(f"Sem conflito de rótulo: {sum(not r['conflito_rotulo'] for r in resultados)}")

print("\nDETALHAMENTO:")
for r in resultados:
    print("\nImagem:", Path(r["imagem_teste"]).name)
    print("Classe no teste:", r["classe_teste"])
    print("Classes no treino:", r["classes_encontradas_treino"])
    print("Pares relacionados:", r["quantidade_pares"])
    print("Conflito:", r["conflito_rotulo"])

print(f"\nRelatório salvo em: {SAIDA}")
