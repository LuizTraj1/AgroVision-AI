
import csv
import hashlib
from pathlib import Path


# =====================================================
# CONFIGURAÇÕES
# =====================================================

ENTRADA = Path("results/duplicatas_perceptuais_plantdoc.csv")
SAIDA = Path("results/auditoria_consolidada_plantdoc.csv")


# Pares diferentes de arquivos confirmados visualmente.
# Ordem: (nome da imagem de teste, nome da imagem de treino)

confirmados_visualmente = {
    (
        "earlyblightpotato.jpg",
        "earlyblightpotato.jpg",
    ),
    (
        "5816740026_d42ef24413_Phytophthora-Infestans.jpg",
        "tomato-late-blight-foliar-lesions_Scot-Nelson_CC-BY-SA-2.0.jpg",
    ),
    (
        "07.17.18-Common_Tomato_Diseases_Canker-258x300.jpg",
        "bacterial-canker3x2400-2ia1kgd.jpg",
    ),
    (
        "18c.jpg",
        "late_blight1.jpg",
    ),
}


# =====================================================
# FUNÇÃO PARA CALCULAR SHA256
# =====================================================

def sha256(caminho):
    h = hashlib.sha256()

    with open(caminho, "rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1024 * 1024), b""):
            h.update(bloco)

    return h.hexdigest()


# =====================================================
# AUDITORIA
# =====================================================

resultados = []

with ENTRADA.open("r", encoding="utf-8") as arquivo:
    leitor = csv.DictReader(arquivo)

    for linha in leitor:
        caminho_teste = linha["imagem_teste"]
        caminho_treino = linha["imagem_treino"]

        nome_teste = Path(caminho_teste).name
        nome_treino = Path(caminho_treino).name

        hash_teste = sha256(caminho_teste)
        hash_treino = sha256(caminho_treino)

        par = (nome_teste, nome_treino)

        if hash_teste == hash_treino:
            decisao = "DUPLICATA EXATA CONFIRMADA"

        elif par in confirmados_visualmente:
            decisao = "DUPLICATA VISUAL CONFIRMADA"

        else:
            decisao = "SEMELHANÇA NÃO CONFIRMADA"

        conflito = linha["classe_teste"] != linha["classe_treino"]

        resultados.append({
            "imagem_teste": caminho_teste,
            "classe_teste": linha["classe_teste"],
            "imagem_treino": caminho_treino,
            "classe_treino": linha["classe_treino"],
            "distancia_phash": linha["distancia_phash"],
            "sha256_identico": hash_teste == hash_treino,
            "conflito_rotulo": conflito,
            "decisao": decisao,
        })


# =====================================================
# SALVAR RELATÓRIO
# =====================================================

campos = [
    "imagem_teste",
    "classe_teste",
    "imagem_treino",
    "classe_treino",
    "distancia_phash",
    "sha256_identico",
    "conflito_rotulo",
    "decisao",
]

SAIDA.parent.mkdir(parents=True, exist_ok=True)

with SAIDA.open("w", newline="", encoding="utf-8") as arquivo:
    escritor = csv.DictWriter(arquivo, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(resultados)


# =====================================================
# RESUMO
# =====================================================

confirmadas = [
    r for r in resultados
    if r["decisao"] in (
        "DUPLICATA EXATA CONFIRMADA",
        "DUPLICATA VISUAL CONFIRMADA",
    )
]

conflitos = [r for r in confirmadas if r["conflito_rotulo"]]
mesmo_rotulo = [r for r in confirmadas if not r["conflito_rotulo"]]

print("\nAUDITORIA CONSOLIDADA DO PLANTDOC")
print("=" * 55)
print(f"Pares analisados: {len(resultados)}")
print(f"Duplicatas confirmadas: {len(confirmadas)}")
print(f"Conflitos de rótulo: {len(conflitos)}")
print(f"Mesmo rótulo: {len(mesmo_rotulo)}")

print("\nDETALHAMENTO DOS PARES")
print("=" * 55)

for r in resultados:
    print(
        f'{r["decisao"]} | '
        f'{r["classe_teste"]} -> {r["classe_treino"]} | '
        f'{Path(r["imagem_teste"]).name}'
    )

print(f"\nRelatório salvo em: {SAIDA}")
