
import csv
from pathlib import Path
from collections import defaultdict

ENTRADA = Path("results/auditoria_consolidada_plantdoc.csv")
SAIDA = Path("results/exclusoes_plantdoc_test.csv")

DECISOES_CONFIRMADAS = {
    "DUPLICATA EXATA CONFIRMADA",
    "DUPLICATA VISUAL CONFIRMADA",
}

# Agrupa todas as relações por imagem de teste
grupos = defaultdict(list)

with ENTRADA.open("r", encoding="utf-8") as arquivo:
    leitor = csv.DictReader(arquivo)

    for linha in leitor:
        if linha["decisao"] in DECISOES_CONFIRMADAS:
            grupos[linha["imagem_teste"]].append(linha)


resultados = []

for imagem_teste, pares in grupos.items():

    classe_teste = pares[0]["classe_teste"]

    classes_treino = sorted({
        p["classe_treino"] for p in pares
    })

    caminhos_treino = sorted({
        p["imagem_treino"] for p in pares
    })

    motivos = sorted({
        p["decisao"] for p in pares
    })

    conflito = any(
        classe != classe_teste
        for classe in classes_treino
    )

    resultados.append({
        "imagem_teste": imagem_teste,
        "classe_teste": classe_teste,
        "classes_encontradas_treino": " | ".join(classes_treino),
        "imagens_treino_relacionadas": " | ".join(caminhos_treino),
        "quantidade_pares": len(pares),
        "conflito_rotulo": conflito,
        "motivos": " | ".join(motivos),
        "decisao": "EXCLUIR DO TESTE EXTERNO",
    })


campos = [
    "imagem_teste",
    "classe_teste",
    "classes_encontradas_treino",
    "imagens_treino_relacionadas",
    "quantidade_pares",
    "conflito_rotulo",
    "motivos",
    "decisao",
]

SAIDA.parent.mkdir(parents=True, exist_ok=True)

with SAIDA.open("w", newline="", encoding="utf-8") as arquivo:
    escritor = csv.DictWriter(arquivo, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(resultados)


total_conflitos = sum(
    r["conflito_rotulo"] for r in resultados
)

print("\nMANIFESTO DE EXCLUSÃO DO PLANTDOC")
print("=" * 55)
print(f"Imagens únicas identificadas: {len(resultados)}")
print(f"Com conflito de rótulo: {total_conflitos}")
print(f"Sem conflito de rótulo: {len(resultados) - total_conflitos}")
print(f"Relatório salvo em: {SAIDA}")

print("\nNenhuma imagem original foi apagada.")
