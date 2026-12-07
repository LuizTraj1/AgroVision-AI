import csv
from pathlib import Path
from collections import Counter

ENTRADA = Path(
    "results/inspecao_classes_candidatas/indice_imagens.csv"
)

SAIDA = Path(
    "results/auditoria_visual_classes_candidatas.csv"
)

MAPEAMENTO = {
    "Apple rust leaf":
        "Apple___Cedar_apple_rust",

    "Bell_pepper leaf spot":
        "Pepper,_bell___Bacterial_spot",

    "Corn leaf blight":
        "Corn_(maize)___Northern_Leaf_Blight",

    "Corn rust leaf":
        "Corn_(maize)___Common_rust_",

    "Tomato leaf yellow virus":
        "Tomato___Tomato_Yellow_Leaf_Curl_Virus",

    "Tomato mold leaf":
        "Tomato___Leaf_Mold"
}

C = "COMPATIVEL"
I = "INCONCLUSIVA"
S = "SUSPEITA"
F = "FORMATO_INADEQUADO"

AVALIACOES = {

    # APPLE RUST LEAF

    "C01-01": (I, "Pequenas manchas claras pouco definidas."),
    "C01-02": (C, "Lesoes circulares alaranjadas e avermelhadas."),
    "C01-03": (C, "Numerosas manchas alaranjadas bem delimitadas."),
    "C01-04": (C, "Manchas amarelas e alaranjadas; baixa resolucao."),
    "C01-05": (C, "Pequenas lesoes amarelo-alaranjadas."),
    "C01-06": (I, "Lesoes marrons circulares pouco especificas."),
    "C01-07": (C, "Lesao circular com halo vermelho e centro escuro."),
    "C01-08": (C, "Lesoes alaranjadas com centros escuros."),
    "C01-09": (C, "Manchas circulares alaranjadas com centros escuros."),
    "C01-10": (I, "Lesoes avermelhadas de identificacao especifica incerta."),

    # BELL PEPPER LEAF SPOT

    "C02-01": (C, "Lesoes necroticas e perfuracoes foliares."),
    "C02-02": (I, "Manchas marrons em imagem desfocada."),
    "C02-03": (F, "Material didatico revela explicitamente a doenca."),
    "C02-04": (C, "Manchas marrons com halos amarelos."),
    "C02-05": (S, "Lesao isolada; nome do arquivo sugere CMV."),
    "C02-06": (S, "Necrose marginal sem manchas tipicas."),
    "C02-07": (C, "Manchas necroticas distribuidas na folha."),
    "C02-08": (C, "Manchas escuras e lesoes com centros claros."),
    "C02-09": (C, "Lesoes marrons; composicao das duas faces foliares."),

    # CORN LEAF BLIGHT

    "C03-01": (C, "Lesao alongada e eliptica."),
    "C03-02": (S, "Lesoes retangulares sugestivas de Gray leaf spot."),
    "C03-03": (S, "Lesoes retangulares e necrose confluente."),
    "C03-04": (C, "Lesoes grandes e alongadas."),
    "C03-05": (S, "Lesoes estreitas e retangulares."),
    "C03-06": (C, "Lesao alongada em formato de charuto."),
    "C03-07": (S, "Lesoes heterogeneas; arquivo menciona Gray leaf spot."),
    "C03-08": (I, "Lesoes alongadas pouco especificas."),
    "C03-09": (S, "Possivel Southern corn leaf blight."),
    "C03-10": (S, "Lesoes retangulares sugestivas de Gray leaf spot."),

    # CORN RUST LEAF

    "C04-01": (C, "Pustulas marrons e alongadas."),
    "C04-02": (C, "Numerosas pustulas marrom-avermelhadas."),
    "C04-03": (S, "Pustulas amarelas; arquivo menciona Southern rust."),
    "C04-04": (S, "Lesoes claras com bordas escurecidas."),
    "C04-05": (S, "Pustulas alaranjadas em faixas longitudinais."),
    "C04-06": (C, "Numerosas pustulas marrom-avermelhadas."),
    "C04-07": (S, "Pustulas alaranjadas pequenas e agrupadas."),
    "C04-08": (I, "Pustulas alaranjadas e marrons pouco especificas."),
    "C04-09": (C, "Pequenas pustulas marrons e alongadas."),
    "C04-10": (C, "Pustulas alongadas e avermelhadas."),

    # TOMATO LEAF YELLOW VIRUS

    "C05-01": (C, "Folhas deformadas e margens amareladas."),
    "C05-02": (I, "Amarelecimento sem enrolamento evidente."),
    "C05-03": (C, "Enrolamento e clorose marginal."),
    "C05-04": (C, "Deformacao foliar e clorose marginal."),
    "C05-05": (S, "Possivel dano por herbicida; arquivo glyphosate.jpg."),

    # TOMATO MOLD LEAF

    "C06-01": (C, "Manchas marrons na face inferior; possivel mesma folha de C06-02."),
    "C06-02": (C, "Manchas amarelas; possivel mesma folha de C06-01."),
    "C06-03": (F, "Material cientifico revela explicitamente a doenca."),
    "C06-04": (S, "Possivel Black Leaf Mold indicado pelo nome do arquivo."),
    "C06-05": (C, "Numerosas manchas marrons na face inferior."),
    "C06-06": (I, "Clorose e necrose sem estruturas fungicas claras.")
}

with ENTRADA.open(encoding="utf-8") as f:
    registros = list(csv.DictReader(f))

ids = [item["id"] for item in registros]

assert len(registros) == 50, "Quantidade inesperada de imagens."

assert len(set(ids)) == 50, "Identificadores duplicados."

assert set(ids) == set(AVALIACOES), "Identificadores divergentes."

resultados = []

for item in registros:

    identificador = item["id"]
    classe = item["classe_original"]

    avaliacao, observacao = AVALIACOES[identificador]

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
    C: 26,
    I: 8,
    S: 14,
    F: 2
}, "Contagem divergente da auditoria."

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
print("AUDITORIA VISUAL CONSOLIDADA")
print("=" * 65)

print("Total de imagens:", len(resultados))

for categoria, quantidade in sorted(contagem.items()):

    percentual = quantidade / len(resultados) * 100

    print(
        f"{categoria}: "
        f"{quantidade} ({percentual:.2f}%)"
    )

print("\nRELATORIO SALVO EM:")
print(SAIDA)

print("\nNenhum rotulo original foi modificado.")
print("Nenhuma imagem foi excluida.")
