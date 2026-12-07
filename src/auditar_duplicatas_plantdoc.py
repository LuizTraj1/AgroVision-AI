import csv
from pathlib import Path
from collections import defaultdict

arquivo_entrada = Path("results/duplicatas.csv")
arquivo_saida = Path("results/auditoria_plantdoc.csv")

grupos = defaultdict(list)

# Lê o relatório anterior
with arquivo_entrada.open("r", encoding="utf-8") as arquivo:
    leitor = csv.DictReader(arquivo)

    for linha in leitor:
        if linha["conjunto"] in ["PlantDoc_train", "PlantDoc_test"]:
            grupos[linha["hash"]].append(linha)

resultados = []

print("\nAUDITORIA DE DUPLICATAS DO PLANTDOC")
print("=" * 75)

for hash_imagem, arquivos in grupos.items():

    treino = [
        item for item in arquivos
        if item["conjunto"] == "PlantDoc_train"
    ]

    teste = [
        item for item in arquivos
        if item["conjunto"] == "PlantDoc_test"
    ]

    for item_treino in treino:
        for item_teste in teste:

            classe_treino = Path(item_treino["caminho"]).parent.name
            classe_teste = Path(item_teste["caminho"]).parent.name

            conflito = classe_treino != classe_teste

            status = (
                "ROTULOS DIFERENTES"
                if conflito else "MESMO ROTULO"
            )

            print(f"\nImagem: {Path(item_teste['caminho']).name}")
            print(f"Classe no treino: {classe_treino}")
            print(f"Classe no teste:  {classe_teste}")
            print(f"Resultado: {status}")

            resultados.append({
                "hash": hash_imagem,
                "imagem": Path(item_teste["caminho"]).name,
                "classe_treino": classe_treino,
                "classe_teste": classe_teste,
                "conflito": conflito,
                "status": status,
            })

with arquivo_saida.open("w", newline="", encoding="utf-8") as arquivo:
    campos = [
        "hash",
        "imagem",
        "classe_treino",
        "classe_teste",
        "conflito",
        "status",
    ]

    escritor = csv.DictWriter(arquivo, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(resultados)

print("\n" + "=" * 75)
print(f"Grupos entre treino e teste: {len(resultados)}")
print(f"Rótulos diferentes: {sum(r['conflito'] for r in resultados)}")
print(f"Mesmo rótulo: {sum(not r['conflito'] for r in resultados)}")
print(f"\nRelatório salvo em: {arquivo_saida}")