import csv
from pathlib import Path
from collections import Counter

ENTRADA = Path(
    "results/inspecao_classes_saudaveis/indice_imagens.csv"
)

SAIDA = Path(
    "results/auditoria_visual_classes_saudaveis.csv"
)

MAPEAMENTO = {
    "Apple leaf": "Apple___healthy",
    "Bell_pepper leaf": "Pepper,_bell___healthy",
    "Blueberry leaf": "Blueberry___healthy",
    "Cherry leaf": "Cherry_(including_sour)___healthy",
    "Peach leaf": "Peach___healthy",
    "Raspberry leaf": "Raspberry___healthy",
    "Soyabean leaf": "Soybean___healthy",
    "Strawberry leaf": "Strawberry___healthy",
    "Tomato leaf": "Tomato___healthy",
    "grape leaf": "Grape___healthy"
}

H = "APARENTEMENTE_SAUDAVEL"
S = "SUSPEITA"
I = "INCONCLUSIVA"
F = "FORMATO_INADEQUADO"

AVALIACOES = {

    # APPLE LEAF

    "H01-01": (H, "Folha verde sem lesoes relevantes evidentes."),
    "H01-02": (H, "Folha verde com gotas de agua."),
    "H01-03": (H, "Folha verde sem sintomas evidentes."),
    "H01-04": (H, "Folha isolada com fundo branco e marca-dagua."),
    "H01-05": (H, "Folha verde com gotas de agua e fruto em destaque."),
    "H01-06": (H, "Folha verde isolada com marca-dagua."),
    "H01-07": (I, "Coloracao heterogenea e margem irregular."),
    "H01-08": (H, "Folha verde escura com marca-dagua."),
    "H01-09": (H, "Folha verde sobre fundo branco."),

    # BELL PEPPER LEAF

    "H02-01": (H, "Folha verde isolada com marca-dagua."),
    "H02-02": (S, "Amarelecimento generalizado."),
    "H02-03": (S, "Amarelecimento intenso e manchas escuras."),
    "H02-04": (S, "Pequenas manchas claras distribuidas na folha."),
    "H02-05": (H, "Face inferior verde sem lesoes relevantes."),
    "H02-06": (S, "Alteracoes de pigmentacao entre as nervuras."),
    "H02-07": (H, "Folha verde sem sintomas evidentes."),
    "H02-08": (S, "Coloracao amarelada heterogenea."),

    # BLUEBERRY LEAF

    "H03-01": (S, "Pequenas alteracoes de coloracao e manchas."),
    "H03-02": (S, "Amarelecimento e manchas foliares."),
    "H03-03": (S, "Pequenas lesoes circulares e dano foliar."),
    "H03-04": (H, "Folhas verdes com fundo artificial e marca-dagua."),
    "H03-05": (S, "Folha avermelhada com pontos escuros; possivel senescencia."),
    "H03-06": (H, "Folhas verdes com marca-dagua."),
    "H03-07": (H, "Folha verde isolada com marca-dagua."),
    "H03-08": (H, "Composicao de faces foliares com marca-dagua."),
    "H03-09": (H, "Folhas verdes em ambiente natural."),
    "H03-10": (H, "Folhas verdes sem sintomas relevantes."),

    # CHERRY LEAF

    "H04-01": (H, "Folha verde sobre fundo branco."),
    "H04-02": (H, "Folhas claras sem lesoes relevantes."),
    "H04-03": (H, "Folha verde isolada."),
    "H04-04": (H, "Folha verde escura sobre fundo branco."),
    "H04-05": (H, "Folhas verdes com marca-dagua."),
    "H04-06": (H, "Folha verde em ambiente natural."),
    "H04-07": (S, "Mancha marrom proxima a extremidade da folha."),
    "H04-08": (H, "Folha verde sem lesoes relevantes evidentes."),
    "H04-09": (I, "Coloracao avermelhada; possivel alteracao sazonal."),
    "H04-10": (I, "Folhas verdes, amarelas e marrons; possivel senescencia."),

    # PEACH LEAF

    "H05-01": (H, "Folha verde; imagem com texto informativo sobre a especie."),
    "H05-02": (I, "Folha escura e parcialmente curvada; avaliacao limitada."),
    "H05-03": (H, "Folha verde escura com marca-dagua."),
    "H05-04": (H, "Folha verde isolada com marca-dagua."),
    "H05-05": (H, "Folha verde sobre fundo branco e marca-dagua."),
    "H05-06": (H, "Duas folhas verdes com marca-dagua."),
    "H05-07": (H, "Folha verde em ambiente natural."),
    "H05-08": (H, "Folha verde com gotas de agua e marca-dagua."),
    "H05-09": (H, "Folha verde isolada com marca-dagua."),

    # RASPBERRY LEAF

    "H06-01": (I, "Coloracao pouco uniforme e folha curvada."),
    "H06-02": (H, "Folha verde com marca-dagua."),
    "H06-03": (H, "Foliolos verdes sem lesoes relevantes."),
    "H06-04": (H, "Foliolos verdes com fundo artificial e marca-dagua."),
    "H06-05": (S, "Amarelecimento acentuado entre as nervuras."),
    "H06-06": (H, "Foliolos verdes com marca-dagua."),
    "H06-07": (S, "Coloracao amarelada entre as nervuras."),

    # SOYABEAN LEAF

    "H07-01": (S, "Pequenas manchas avermelhadas distribuidas na folha."),
    "H07-02": (H, "Foliolos verdes sobre fundo quadriculado."),
    "H07-03": (H, "Folha verde isolada com marca-dagua."),
    "H07-04": (I, "Morfologia foliar exige confirmacao da especie."),
    "H07-05": (I, "Composicao de folha e imagem ampliada; avaliacao limitada."),
    "H07-06": (H, "Foliolos verdes com marca-dagua."),
    "H07-07": (H, "Foliolos verdes sobre fundo branco."),
    "H07-08": (H, "Foliolos verdes com marca-dagua."),

    # STRAWBERRY LEAF

    "H08-01": (H, "Foliolos verdes com fundo branco e marca-dagua."),
    "H08-02": (H, "Foliolos verdes isolados com marca-dagua."),
    "H08-03": (H, "Folhas verdes em fotografia comercial."),
    "H08-04": (H, "Composicao de folhas verdes com marca-dagua."),
    "H08-05": (H, "Folhas verdes e fruto com marca-dagua."),
    "H08-06": (H, "Folhas verdes e fruto; possivel relacao com H08-07."),
    "H08-07": (H, "Folhas verdes e fruto; possivel relacao com H08-06."),
    "H08-08": (H, "Foliolos verdes com marca-dagua."),

    # TOMATO LEAF

    "H09-01": (H, "Folhas verdes sobre fundo uniforme."),
    "H09-02": (I, "Coloracao artificialmente intensa dificulta avaliacao."),
    "H09-03": (H, "Folha verde sem lesoes relevantes."),
    "H09-04": (I, "Morfologia foliar exige confirmacao da especie."),
    "H09-05": (H, "Folha verde sem sintomas evidentes."),
    "H09-06": (H, "Planta com folhas verdes e flores."),
    "H09-07": (H, "Folha iluminada por tras, sem lesoes relevantes."),
    "H09-08": (H, "Folhas verdes com fundo artificial e marca-dagua."),

    # GRAPE LEAF

    "H10-01": (S, "Coloracao heterogenea com areas amarronzadas."),
    "H10-02": (H, "Folha verde iluminada por tras."),
    "H10-03": (H, "Folha verde em ambiente natural."),
    "H10-04": (H, "Folha verde sem lesoes relevantes."),
    "H10-05": (H, "Folha verde isolada com marca-dagua."),
    "H10-06": (H, "Folha verde sobre fundo branco e marca-dagua."),
    "H10-07": (H, "Folha verde isolada em fotografia comercial."),
    "H10-08": (H, "Folha verde sobre fundo branco."),
    "H10-09": (H, "Folhas verdes em ambiente natural."),
    "H10-10": (H, "Folha verde com fundo artificial e marca-dagua."),
    "H10-11": (I, "Coloracao amarelada com avaliacao limitada."),
    "H10-12": (H, "Folha verde em ambiente natural.")
}

with ENTRADA.open(encoding="utf-8") as f:
    registros = list(csv.DictReader(f))

ids = [item["id"] for item in registros]

assert len(registros) == 89, "Quantidade inesperada."
assert len(set(ids)) == 89, "Identificadores duplicados."
assert set(ids) == set(AVALIACOES), "Identificadores divergentes."

resultados = []

for item in registros:

    identificador = item["id"]
    classe = item["classe_original"]

    avaliacao, observacao = AVALIACOES[identificador]

    assert Path(item["imagem"]).is_file(), (
        f"Imagem inexistente: {item['imagem']}"
    )

    resultados.append({
        "id": identificador,
        "classe_plantdoc": classe,
        "classe_plantvillage_proposta": MAPEAMENTO[classe],
        "imagem": item["imagem"],
        "avaliacao_visual": avaliacao,
        "observacao": observacao,
        "confirmacao_etiologica": "NAO_REALIZADA",
        "metodo": "TRIAGEM_VISUAL_ASSISTIDA_POR_IA"
    })

contagem = Counter(
    item["avaliacao_visual"]
    for item in resultados
)

assert contagem == {
    H: 65,
    S: 14,
    I: 10
}, "Contagem divergente da auditoria."

assert len(set(
    item["imagem"] for item in resultados
)) == 89, "Caminhos duplicados."

with SAIDA.open(
    "x",
    encoding="utf-8",
    newline=""
) as f:

    escritor = csv.DictWriter(
        f,
        fieldnames=list(resultados[0].keys())
    )

    escritor.writeheader()
    escritor.writerows(resultados)

print("=" * 65)
print("AUDITORIA VISUAL DAS CLASSES SAUDAVEIS")
print("=" * 65)

print("Total de classes:", len(MAPEAMENTO))
print("Total de imagens:", len(resultados))

for categoria in [H, S, I, F]:

    quantidade = contagem[categoria]
    percentual = quantidade / len(resultados) * 100

    print(
        f"{categoria}: "
        f"{quantidade} ({percentual:.2f}%)"
    )

print("\nRESULTADOS POR CLASSE:")

for classe in MAPEAMENTO:

    resumo = Counter(
        item["avaliacao_visual"]
        for item in resultados
        if item["classe_plantdoc"] == classe
    )

    print(f"\n{classe}")

    for categoria in [H, S, I, F]:
        print(f"  {categoria}: {resumo[categoria]}")

print("\nRELATORIO SALVO EM:")
print(SAIDA)

print("\nNenhum rotulo original foi modificado.")
print("Nenhuma imagem foi excluida.")
