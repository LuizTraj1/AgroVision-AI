import csv
from pathlib import Path
from collections import Counter

ENTRADA = Path(
    "results/inspecao_classes_diretas/indice_imagens.csv"
)

SAIDA = Path(
    "results/auditoria_visual_classes_diretas.csv"
)

MAPEAMENTO = {
    "Apple Scab Leaf":
        "Apple___Apple_scab",

    "Corn Gray leaf spot":
        "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",

    "Potato leaf early blight":
        "Potato___Early_blight",

    "Potato leaf late blight":
        "Potato___Late_blight",

    "Squash Powdery mildew leaf":
        "Squash___Powdery_mildew",

    "Tomato Early blight leaf":
        "Tomato___Early_blight",

    "Tomato Septoria leaf spot":
        "Tomato___Septoria_leaf_spot",

    "Tomato leaf bacterial spot":
        "Tomato___Bacterial_spot",

    "Tomato leaf late blight":
        "Tomato___Late_blight",

    "Tomato leaf mosaic virus":
        "Tomato___Tomato_mosaic_virus",

    "grape leaf black rot":
        "Grape___Black_rot"
}

C = "COMPATIVEL"
S = "SUSPEITA"
I = "INCONCLUSIVA"
F = "FORMATO_INADEQUADO"

AVALIACOES = {

    # APPLE SCAB LEAF

    "D01-01": (C, "Manchas difusas verde-oliva e marrons."),
    "D01-02": (C, "Numerosas lesoes escuras e necroticas."),
    "D01-03": (C, "Lesoes escuras irregulares e confluentes."),
    "D01-04": (S, "Lesoes avermelhadas pouco caracteristicas."),
    "D01-05": (S, "Lesoes circulares escuras de etiologia incerta."),
    "D01-06": (F, "Material didatico revela o nome da doenca e do agente."),
    "D01-07": (C, "Numerosas manchas escuras e areas cloroticas."),
    "D01-08": (C, "Manchas escuras e verde-oliva distribuidas na folha."),
    "D01-09": (I, "Imagem de baixa resolucao com lesoes escuras."),
    "D01-10": (C, "Manchas difusas verde-oliva e amareladas."),

    # CORN GRAY LEAF SPOT

    "D02-01": (S, "Lesao larga e alongada; possivel Northern leaf blight."),
    "D02-02": (C, "Numerosas lesoes estreitas e retangulares."),
    "D02-03": (C, "Lesoes alongadas delimitadas pelas nervuras."),

    # POTATO LEAF EARLY BLIGHT

    "D03-01": (S, "Texto identifica Phytophthora infestans, associado a Late blight."),
    "D03-02": (C, "Lesoes marrons circulares com padrao concentricamente organizado."),
    "D03-03": (S, "Lesoes concentricas; possivel inconsistencia da especie vegetal."),
    "D03-04": (I, "Lesao isolada sem padrao diagnostico suficientemente claro."),
    "D03-05": (I, "Necrose extensa e lesoes pouco especificas."),
    "D03-06": (C, "Lesao circular marrom com borda escura."),

    # POTATO LEAF LATE BLIGHT

    "D04-01": (S, "Necrose marginal; morfologia sugere possivel folha de tomateiro."),
    "D04-02": (C, "Lesao escura irregular com area de transicao."),
    "D04-03": (I, "Lesao pequena e pouco especifica."),
    "D04-04": (C, "Necrose irregular e deterioracao foliar extensa."),
    "D04-05": (C, "Lesao necrotica irregular e extensa."),

    # SQUASH POWDERY MILDEW LEAF

    "D05-01": (C, "Numerosas manchas brancas pulverulentas."),
    "D05-02": (C, "Areas esbranquicadas superficiais e deformacao foliar."),
    "D05-03": (C, "Cobertura pulverulenta branca extensa."),
    "D05-04": (C, "Manchas brancas distribuidas pela superficie foliar."),
    "D05-05": (C, "Cobertura esbranquicada generalizada."),
    "D05-06": (C, "Colonias brancas pulverulentas localizadas."),

    # TOMATO EARLY BLIGHT LEAF

    "D06-01": (F, "Material didatico menciona Early blight e Septoria."),
    "D06-02": (C, "Lesoes circulares com aneis concentricos."),
    "D06-03": (C, "Lesoes circulares necroticas e amarelecimento."),
    "D06-04": (I, "Lesao isolada pouco especifica."),
    "D06-05": (I, "Clorose e necrose; detalhes das lesoes insuficientes."),
    "D06-06": (C, "Lesoes marrons com halos amarelos e necrose."),
    "D06-07": (I, "Baixa resolucao dificulta identificar aneis concentricos."),
    "D06-08": (C, "Lesoes marrons com clorose e padrao concentrico."),
    "D06-09": (I, "Necrose avancada sem detalhes diagnosticos claros."),

    # TOMATO SEPTORIA LEAF SPOT

    "D07-01": (F, "Material didatico revela explicitamente a doenca."),
    "D07-02": (C, "Lesoes circulares com centros claros e bordas escuras."),
    "D07-03": (C, "Numerosas manchas circulares em folhas cloroticas."),
    "D07-04": (C, "Numerosas pequenas manchas escuras e amarelecimento."),
    "D07-05": (C, "Manchas pequenas e numerosas distribuidas na folha."),
    "D07-06": (C, "Lesoes circulares com bordas escuras."),
    "D07-07": (C, "Pequenas manchas foliares; texto revela o diagnostico."),
    "D07-08": (C, "Numerosas lesoes escuras em foliolos."),
    "D07-09": (I, "Imagem escura e lesoes pouco definidas."),
    "D07-10": (C, "Manchas circulares com bordas escuras e necrose."),

    # TOMATO LEAF BACTERIAL SPOT

    "D08-01": (F, "Material didatico agrupa Bacterial spot e Bacterial speck."),
    "D08-02": (C, "Manchas necroticas escuras e halos cloroticos."),
    "D08-03": (I, "Composicao de folha e fruto; sintomas foliares pouco claros."),
    "D08-04": (C, "Numerosas manchas escuras e deformacao foliar."),
    "D08-05": (C, "Lesoes necroticas pequenas acompanhadas de clorose."),
    "D08-06": (S, "Morfologia sugere possivel folha de pimentao."),
    "D08-07": (C, "Lesoes escuras irregulares e halos amarelados."),

    # TOMATO LEAF LATE BLIGHT

    "D09-01": (C, "Lesao necrotica extensa com borda de transicao."),
    "D09-02": (C, "Area necrotica irregular na face inferior."),
    "D09-03": (S, "Lesoes circulares e necrose pouco caracteristicas."),
    "D09-04": (C, "Necrose irregular e deterioracao foliar."),
    "D09-05": (C, "Lesoes irregulares extensas e necrose."),
    "D09-06": (I, "Lesoes escuras e clorose sem detalhes suficientes."),
    "D09-07": (C, "Lesao extensa com transicao entre tecido verde e necrotico."),
    "D09-08": (C, "Areas irregulares descoloridas e necroticas."),
    "D09-09": (C, "Lesoes escuras extensas e irregulares."),

    # TOMATO LEAF MOSAIC VIRUS

    "D10-01": (C, "Deformacao foliar e alteracoes de pigmentacao."),
    "D10-02": (C, "Mosaico de coloracao e manchas cloroticas."),
    "D10-03": (I, "Baixa resolucao e alteracoes de pigmentacao pouco definidas."),
    "D10-04": (C, "Padrao de mosaico verde e amarelo."),
    "D10-05": (I, "Deformacao foliar sem mosaico suficientemente evidente."),
    "D10-06": (F, "Material didatico mistura diferentes virus e culturas."),
    "D10-07": (C, "Alteracoes de pigmentacao sugestivas de mosaico."),
    "D10-08": (I, "Alteracoes discretas; diagnostico visual limitado."),
    "D10-09": (C, "Mosaico acentuado e deformacao foliar."),
    "D10-10": (I, "Deformacao intensa sem confirmacao visual especifica."),

    # GRAPE LEAF BLACK ROT

    "D11-01": (C, "Manchas circulares claras; composicao de folha e frutos."),
    "D11-02": (C, "Pequenas lesoes circulares avermelhadas."),
    "D11-03": (C, "Lesoes marrons com bordas escuras."),
    "D11-04": (C, "Lesoes circulares marrons bem delimitadas."),
    "D11-05": (C, "Numerosas lesoes circulares distribuidas na folha."),
    "D11-06": (C, "Lesoes circulares marrons e necrose."),
    "D11-07": (C, "Lesoes marrons; composicao de folha e frutos."),
    "D11-08": (I, "Pequenas manchas e clorose pouco especificas.")
}

TEXTO_DIAGNOSTICO = {
    "D01-06",
    "D03-01",
    "D06-01",
    "D07-01",
    "D07-07",
    "D08-01",
    "D10-06"
}

with ENTRADA.open(encoding="utf-8") as f:
    registros = list(csv.DictReader(f))

ids = [item["id"] for item in registros]

assert len(registros) == 83, "Quantidade inesperada."
assert len(set(ids)) == 83, "Identificadores duplicados."
assert set(ids) == set(AVALIACOES), "Identificadores divergentes."

assert TEXTO_DIAGNOSTICO <= set(ids)

classes_esperadas = {
    f"D{i:02d}": classe
    for i, classe in enumerate(MAPEAMENTO, start=1)
}

resultados = []

for item in registros:

    identificador = item["id"]
    classe = item["classe_original"]

    prefixo = identificador.split("-")[0]

    assert classes_esperadas[prefixo] == classe, (
        f"Classe divergente: {identificador}"
    )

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
        "metodo": "TRIAGEM_VISUAL_ASSISTIDA_POR_IA",
        "texto_diagnostico_visivel": (
            "SIM" if identificador in TEXTO_DIAGNOSTICO
            else "NAO_IDENTIFICADO"
        )
    })

contagem = Counter(
    item["avaliacao_visual"]
    for item in resultados
)

assert contagem == {
    C: 54,
    S: 8,
    I: 16,
    F: 5
}, "Contagem divergente da auditoria."

assert len(set(
    item["imagem"] for item in resultados
)) == 83, "Caminhos duplicados."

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
print("AUDITORIA VISUAL DAS CLASSES DIRETAS")
print("=" * 65)

print("Total de classes:", len(MAPEAMENTO))
print("Total de imagens:", len(resultados))

for categoria in [C, S, I, F]:

    quantidade = contagem[categoria]
    percentual = quantidade / len(resultados) * 100

    print(
        f"{categoria}: "
        f"{quantidade} ({percentual:.2f}%)"
    )

print("\nIMAGENS COM TEXTO DIAGNOSTICO:")
print("Total:", len(TEXTO_DIAGNOSTICO))

for identificador in sorted(TEXTO_DIAGNOSTICO):
    print(identificador)

print("\nRESULTADOS POR CLASSE:")

for classe in MAPEAMENTO:

    resumo = Counter(
        item["avaliacao_visual"]
        for item in resultados
        if item["classe_plantdoc"] == classe
    )

    print(f"\n{classe}")

    for categoria in [C, S, I, F]:
        print(f"  {categoria}: {resumo[categoria]}")

print("\nRELATORIO SALVO EM:")
print(SAIDA)

print("\nNenhum rotulo original foi modificado.")
print("Nenhuma imagem foi excluida.")
