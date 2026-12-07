import csv
import json
from pathlib import Path
from collections import Counter

RAIZ = Path(__file__).resolve().parents[1]

SAIDA = RAIZ / "knowledge" / "doencas.json"

MANIFESTO = (
    RAIZ / "results" / "manifestos_avaliacao"
    / "interno_completo.csv"
)

BASE = {}

DATA_CONSULTA = "2026-12-05"

AVISO = (
    "A classificacao por imagem representa uma hipotese. "
    "O agente causador nao foi confirmado por exames "
    "fitopatologicos ou laboratoriais."
)

CULTURAS = {
    "Apple": "Macieira",
    "Blueberry": "Mirtilo",
    "Cherry_(including_sour)": "Cerejeira",
    "Corn_(maize)": "Milho",
    "Grape": "Videira",
    "Orange": "Laranjeira",
    "Peach": "Pessegueiro",
    "Pepper,_bell": "Pimentao",
    "Potato": "Batateira",
    "Raspberry": "Framboeseira",
    "Soybean": "Soja",
    "Squash": "Abobora",
    "Strawberry": "Morangueiro",
    "Tomato": "Tomateiro"
}

UMN = (
    "https://extension.umn.edu/"
    "agriculture/specialty-crops/"
    "vegetable-farming/disease-management/"
)

UMN_FRUTAS = (
    "https://extension.umn.edu/"
    "garden-and-home/yard-and-garden/"
    "gardening-in-minnesota/yard-and-garden-problems/"
)

UMN_MILHO = (
    "https://extension.umn.edu/"
    "agriculture/crop-production/corn/"
)

UC = "https://ipm.ucanr.edu/agriculture/"

REFERENCIAS = {
    "sarna": UMN_FRUTAS + "apple-scab",

    "podridao_maca":
        "https://blogs.cornell.edu/applevarietydatabase/"
        "fact-sheet-frogeye-leaf-spot-black-rot/",

    "ferrugem_maca":
        "https://content.ces.ncsu.edu/cedar-apple-rusts",

    "oidio_cereja":
        "https://extension.usu.edu/planthealth/"
        "research/organic-cherry-pest-management",

    "mancha_milho":
        UMN_MILHO + "gray-leaf-spot-on-corn",

    "ferrugem_milho":
        UMN_MILHO + "common-rust-on-corn",

    "queima_milho":
        UMN_MILHO + "northern-corn-leaf-blight",

    "podridao_uva":
        "https://www.uaex.uada.edu/yard-garden/"
        "plant-health-clinic/disease-notes/posts/"
        "grape-black-rot.aspx",

    "esca": UC + "grape/esca-black-measles/",

    "mancha_uva":
        "https://content.ces.ncsu.edu/"
        "north-carolina-winegrape-growers-guide/"
        "chapter-8-pest-management",

    "greening":
        "https://www.fundecitrus.com.br/"
        "pragas-e-doencas/greening-e-psilideo/",

    "greening_uc":
        UC + "citrus/huanglongbing/",

    "bacteriose_pessego":
        "https://www.cnpuv.embrapa.br/"
        "uzum/pessego/bacteriose.html",

    "mancha_bacteriana":
        UMN + "bacterial-spot-of-tomato-and-pepper",

    "pinta_preta":
        UMN + "early-blight-in-tomato-and-potato",

    "requeima": UMN + "late-blight",

    "oidio_abobora":
        UMN + "powdery-mildew-of-cucurbits",

    "queima_morango":
        "https://content.ces.ncsu.edu/"
        "leaf-scorch-of-strawberry",

    "mofo_tomate": UMN + "tomato-leaf-mold",

    "septoriose":
        "https://content.ces.ncsu.edu/"
        "septoria-leaf-spot-of-tomato",

    "acaro":
        "https://ipm.cahnr.uconn.edu/tomato-spider-mites/",

    "mancha_alvo":
        "https://ask.ifas.ufl.edu/publication/pp351",

    "virus_amarelo":
        UC + "tomato/tomato-yellow-leaf-curl/",

    "mosaico": UMN + "tomato-viruses"
}


def adicionar(
    classe,
    nome,
    tipo,
    agentes,
    descricao,
    sintomas,
    condicoes,
    disseminacao,
    prevencao,
    fontes
):

    assert classe not in BASE

    cultura = classe.split("___", 1)[0]

    BASE[classe] = {
        "classe_original": classe,
        "cultura": CULTURAS[cultura],
        "nome": nome,
        "tipo": tipo,
        "agentes_associados": agentes,
        "descricao": descricao,
        "sintomas": sintomas,
        "condicoes_favoraveis": condicoes,
        "disseminacao": disseminacao,
        "prevencao": prevencao,
        "referencias": [
            REFERENCIAS[f] for f in fontes
        ],
        "data_consulta": DATA_CONSULTA,
        "aviso": AVISO
    }


# =====================================================
# MACIEIRA
# =====================================================

adicionar(
    "Apple___Apple_scab",
    "Sarna da macieira",
    "Fungo",
    ["Venturia inaequalis"],
    "Doenca que afeta folhas e frutos da macieira.",
    [
        "Manchas verde-oliva que escurecem.",
        "Lesoes foliares irregulares.",
        "Queda prematura de folhas."
    ],
    ["Chuvas", "Molhamento foliar prolongado"],
    "Esporos produzidos em tecidos infectados, "
    "dispersos pelo vento e pela agua.",
    [
        "Manejar folhas infectadas caidas.",
        "Melhorar a ventilacao da copa.",
        "Utilizar cultivares resistentes."
    ],
    ["sarna"]
)

adicionar(
    "Apple___Black_rot",
    "Podridao negra da macieira",
    "Fungo",
    ["Diplodia seriata (Botryosphaeria obtusa)"],
    "Doenca capaz de provocar manchas foliares, "
    "podridao dos frutos e cancros.",
    [
        "Manchas com centro claro e margem escura.",
        "Lesoes em frutos.",
        "Cancros em ramos."
    ],
    ["Umidade", "Presenca de tecidos mortos"],
    "Esporos provenientes de tecidos infectados.",
    [
        "Remover frutos mumificados.",
        "Manejar ramos mortos e infectados.",
        "Higienizar ferramentas de poda."
    ],
    ["podridao_maca"]
)

adicionar(
    "Apple___Cedar_apple_rust",
    "Ferrugem da macieira associada ao junipero",
    "Fungo",
    ["Gymnosporangium juniperi-virginianae"],
    "Ferrugem que alterna seu ciclo entre "
    "macieiras e juniperos suscetiveis.",
    [
        "Manchas amarelas ou alaranjadas.",
        "Estruturas fungicas nas folhas."
    ],
    ["Umidade", "Presenca de hospedeiros alternativos"],
    "Esporos transportados pelo vento.",
    [
        "Utilizar variedades resistentes.",
        "Monitorar hospedeiros alternativos."
    ],
    ["ferrugem_maca"]
)


# =====================================================
# CEREJEIRA
# =====================================================

adicionar(
    "Cherry_(including_sour)___Powdery_mildew",
    "Oidio da cerejeira",
    "Fungo",
    ["Podosphaera cerasi"],
    "Doenca que produz crescimento fungico "
    "superficial nas folhas.",
    [
        "Revestimento esbranquicado.",
        "Enrolamento das folhas.",
        "Reducao do vigor."
    ],
    ["Copas densas", "Umidade elevada"],
    "Esporos dispersos pelo vento.",
    [
        "Melhorar a ventilacao da copa.",
        "Utilizar cultivares menos suscetiveis."
    ],
    ["oidio_cereja"]
)


# =====================================================
# MILHO
# =====================================================

adicionar(
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    "Mancha cinzenta do milho",
    "Fungo",
    ["Cercospora zeae-maydis", "Cercospora zeina"],
    "Doenca foliar conhecida como cercosporiose.",
    [
        "Lesoes alongadas e retangulares.",
        "Manchas acinzentadas limitadas pelas nervuras.",
        "Necrose foliar."
    ],
    ["Umidade elevada", "Molhamento foliar"],
    "Esporos e residuos culturais infectados.",
    [
        "Realizar rotacao de culturas.",
        "Utilizar hibridos resistentes.",
        "Monitorar a severidade da doenca."
    ],
    ["mancha_milho"]
)

adicionar(
    "Corn_(maize)___Common_rust_",
    "Ferrugem comum do milho",
    "Fungo",
    ["Puccinia sorghi"],
    "Ferrugem que afeta a superficie das folhas.",
    [
        "Pustulas marrons ou avermelhadas.",
        "Pustulas em ambas as faces foliares."
    ],
    ["Temperaturas moderadas", "Umidade"],
    "Esporos transportados pelo vento.",
    [
        "Utilizar hibridos resistentes.",
        "Monitorar o aparecimento de pustulas."
    ],
    ["ferrugem_milho"]
)

adicionar(
    "Corn_(maize)___Northern_Leaf_Blight",
    "Helmintosporiose do milho",
    "Fungo",
    ["Exserohilum turcicum"],
    "Doenca foliar conhecida como northern leaf blight.",
    [
        "Lesoes alongadas semelhantes a charutos.",
        "Manchas cinzentas ou marrons.",
        "Secamento do tecido foliar."
    ],
    ["Umidade", "Temperaturas moderadas"],
    "Esporos originados de residuos infectados.",
    [
        "Utilizar hibridos resistentes.",
        "Realizar rotacao de culturas."
    ],
    ["queima_milho"]
)


# =====================================================
# VIDEIRA
# =====================================================

adicionar(
    "Grape___Black_rot",
    "Podridao negra da videira",
    "Fungo",
    ["Phyllosticta ampelicida (Guignardia bidwellii)"],
    "Doenca que pode afetar folhas, brotos e frutos.",
    [
        "Manchas foliares marrons.",
        "Pequenos pontos escuros nas lesoes.",
        "Frutos escurecidos e mumificados."
    ],
    ["Chuvas", "Molhamento prolongado"],
    "Esporos provenientes de frutos e tecidos infectados.",
    [
        "Remover frutos mumificados.",
        "Melhorar a ventilacao da vegetacao."
    ],
    ["podridao_uva"]
)

adicionar(
    "Grape___Esca_(Black_Measles)",
    "Esca da videira",
    "Complexo fungico",
    [
        "Phaeomoniella chlamydospora",
        "Phaeoacremonium spp.",
        "Outros fungos associados a doencas do lenho"
    ],
    "Complexo de doencas associado ao lenho "
    "e a sintomas foliares da videira.",
    [
        "Faixas necroticas entre nervuras.",
        "Aspecto de listras nas folhas.",
        "Declinio ou perda de vigor."
    ],
    ["Ferimentos de poda", "Historico de infeccao"],
    "Infeccoes associadas ao lenho e a ferimentos.",
    [
        "Utilizar material propagativo sadio.",
        "Adotar boas praticas de poda.",
        "Solicitar avaliacao especializada do lenho."
    ],
    ["esca"]
)

adicionar(
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",
    "Mancha das folhas da videira",
    "Fungo",
    ["Pseudocercospora vitis (Isariopsis clavispora)"],
    "Doenca foliar conhecida como mancha de Isariopsis.",
    [
        "Manchas irregulares avermelhadas ou marrons.",
        "Escurecimento e necrose das lesoes."
    ],
    ["Umidade", "Vegetacao pouco ventilada"],
    "Esporos produzidos em tecidos infectados.",
    [
        "Melhorar a circulacao de ar.",
        "Monitorar folhas e sintomas."
    ],
    ["mancha_uva"]
)


# =====================================================
# CITROS
# =====================================================

adicionar(
    "Orange___Haunglongbing_(Citrus_greening)",
    "Huanglongbing (Greening dos citros)",
    "Bacteria",
    [
        "Candidatus Liberibacter asiaticus",
        "Candidatus Liberibacter americanus"
    ],
    "Doenca sistemica dos citros que compromete "
    "o desenvolvimento e a produtividade.",
    [
        "Amarelecimento assimetrico das folhas.",
        "Frutos deformados.",
        "Reducao do vigor da planta."
    ],
    ["Presenca do psilideo vetor", "Plantas infectadas"],
    "Transmissao principalmente pelo psilideo "
    "Diaphorina citri e material propagativo infectado.",
    [
        "Utilizar mudas certificadas.",
        "Monitorar o psilideo.",
        "Comunicar a suspeita a assistencia tecnica "
        "ou defesa fitossanitaria."
    ],
    ["greening", "greening_uc"]
)


# =====================================================
# PESSEGUEIRO
# =====================================================

adicionar(
    "Peach___Bacterial_spot",
    "Mancha bacteriana do pessegueiro",
    "Bacteria",
    ["Xanthomonas arboricola pv. pruni"],
    "Bacteriose que pode afetar folhas, ramos e frutos.",
    [
        "Pequenas manchas escuras.",
        "Perfuracoes nas folhas.",
        "Lesoes nos frutos."
    ],
    ["Chuvas", "Umidade", "Cultivares suscetiveis"],
    "Dispersao por respingos de agua e tecidos infectados.",
    [
        "Utilizar material propagativo sadio.",
        "Evitar desequilibrios nutricionais.",
        "Monitorar a ocorrencia da bacteriose."
    ],
    ["bacteriose_pessego"]
)


# =====================================================
# PIMENTAO E TOMATE - MANCHA BACTERIANA
# =====================================================

for cultura, classe in [
    ("pimentao", "Pepper,_bell___Bacterial_spot"),
    ("tomateiro", "Tomato___Bacterial_spot")
]:

    adicionar(
        classe,
        f"Mancha bacteriana do {cultura}",
        "Bacteria",
        ["Xanthomonas spp."],
        "Doenca bacteriana capaz de afetar "
        "folhas e frutos.",
        [
            "Pequenas manchas escuras.",
            "Lesoes foliares necroticas.",
            "Manchas e lesoes nos frutos."
        ],
        ["Calor", "Umidade elevada"],
        "Sementes, mudas, respingos de agua "
        "e contato com plantas infectadas.",
        [
            "Utilizar sementes e mudas sadias.",
            "Evitar molhamento foliar.",
            "Higienizar ferramentas."
        ],
        ["mancha_bacteriana"]
    )


# =====================================================
# BATATA E TOMATE - PINTA-PRETA E REQUEIMA
# =====================================================

for cultura, chave in [
    ("batateira", "Potato"),
    ("tomateiro", "Tomato")
]:

    adicionar(
        f"{chave}___Early_blight",
        f"Pinta-preta da cultura: {cultura}",
        "Fungo",
        ["Alternaria spp.", "Alternaria solani"],
        "Doenca fungica que provoca lesoes "
        "foliares necroticas.",
        [
            "Manchas marrons com aneis concentricos.",
            "Amarelecimento ao redor das lesoes.",
            "Sintomas frequentes em folhas mais velhas."
        ],
        ["Umidade", "Temperaturas moderadas a elevadas"],
        "Esporos, residuos infectados e respingos.",
        [
            "Realizar rotacao de culturas.",
            "Utilizar material propagativo sadio.",
            "Evitar molhamento prolongado das folhas."
        ],
        ["pinta_preta"]
    )

    adicionar(
        f"{chave}___Late_blight",
        f"Requeima da cultura: {cultura}",
        "Oomiceto",
        ["Phytophthora infestans"],
        "Doenca capaz de causar necrose extensa "
        "e rapido comprometimento da planta.",
        [
            "Lesoes irregulares de aspecto umido.",
            "Manchas marrons ou escuras.",
            "Crescimento esbranquicado sob alta umidade."
        ],
        ["Temperaturas amenas", "Umidade elevada"],
        "Estruturas infecciosas dispersas pelo vento "
        "e material vegetal infectado.",
        [
            "Utilizar material propagativo sadio.",
            "Monitorar periodos favoraveis a infeccao.",
            "Buscar orientacao tecnica rapidamente."
        ],
        ["requeima"]
    )


# =====================================================
# ABOBORA
# =====================================================

adicionar(
    "Squash___Powdery_mildew",
    "Oidio da abobora",
    "Fungo",
    ["Podosphaera xanthii"],
    "Doenca caracterizada pelo crescimento "
    "superficial do fungo nas folhas.",
    [
        "Manchas brancas pulverulentas.",
        "Amarelecimento.",
        "Secamento prematuro das folhas."
    ],
    ["Vegetacao densa", "Condicoes favoraveis ao fungo"],
    "Esporos dispersos pelo vento.",
    [
        "Utilizar cultivares resistentes.",
        "Manter espacamento adequado.",
        "Monitorar as folhas regularmente."
    ],
    ["oidio_abobora"]
)


# =====================================================
# MORANGUEIRO
# =====================================================

adicionar(
    "Strawberry___Leaf_scorch",
    "Queima foliar do morangueiro",
    "Fungo",
    ["Diplocarpon earlianum"],
    "Doenca que provoca lesoes foliares "
    "e pode reduzir o vigor da planta.",
    [
        "Pequenas manchas arroxeadas.",
        "Uniao de lesoes.",
        "Aspecto de queimadura foliar."
    ],
    ["Umidade", "Molhamento foliar"],
    "Esporos provenientes de tecidos infectados.",
    [
        "Utilizar mudas sadias.",
        "Melhorar a ventilacao.",
        "Evitar molhamento prolongado das folhas."
    ],
    ["queima_morango"]
)


# =====================================================
# TOMATEIRO - DEMAIS CONDICOES
# =====================================================

adicionar(
    "Tomato___Leaf_Mold",
    "Mofo foliar do tomateiro",
    "Fungo",
    ["Passalora fulva (Fulvia fulva)"],
    "Doenca frequentemente associada a "
    "ambientes protegidos e umidos.",
    [
        "Manchas amareladas na face superior.",
        "Crescimento verde-oliva na face inferior."
    ],
    ["Umidade relativa elevada", "Pouca ventilacao"],
    "Esporos e material infectado.",
    [
        "Melhorar a ventilacao.",
        "Reduzir a umidade excessiva.",
        "Utilizar cultivares resistentes."
    ],
    ["mofo_tomate"]
)

adicionar(
    "Tomato___Septoria_leaf_spot",
    "Septoriose do tomateiro",
    "Fungo",
    ["Septoria lycopersici"],
    "Doenca foliar que frequentemente se inicia "
    "nas folhas inferiores.",
    [
        "Pequenas manchas circulares.",
        "Centro claro e bordas escuras.",
        "Pequenos pontos negros nas lesoes."
    ],
    ["Umidade", "Molhamento foliar"],
    "Respingos de agua e residuos infectados.",
    [
        "Realizar rotacao de culturas.",
        "Evitar irrigacao sobre as folhas.",
        "Manejar residuos infectados."
    ],
    ["septoriose"]
)

adicionar(
    "Tomato___Spider_mites Two-spotted_spider_mite",
    "Acaro-rajado",
    "Acaro",
    ["Tetranychus urticae"],
    "Praga que se alimenta do conteudo "
    "das celulas vegetais.",
    [
        "Pontuacoes claras nas folhas.",
        "Amarelecimento ou bronzeamento.",
        "Presenca de teias em infestacoes intensas."
    ],
    ["Calor", "Tempo seco"],
    "Deslocamento dos acaros entre plantas.",
    [
        "Inspecionar a face inferior das folhas.",
        "Preservar inimigos naturais.",
        "Monitorar a populacao da praga."
    ],
    ["acaro"]
)

adicionar(
    "Tomato___Target_Spot",
    "Mancha-alvo do tomateiro",
    "Fungo",
    ["Corynespora cassiicola"],
    "Doenca fungica capaz de provocar "
    "lesoes em folhas e frutos.",
    [
        "Manchas marrons.",
        "Lesoes com padrao concentricamente zonado.",
        "Necrose foliar."
    ],
    ["Calor", "Umidade elevada"],
    "Esporos provenientes de hospedeiros "
    "e tecidos infectados.",
    [
        "Monitorar sintomas.",
        "Melhorar a ventilacao.",
        "Adotar manejo orientado por profissional."
    ],
    ["mancha_alvo"]
)

adicionar(
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Virus do enrolamento amarelo do tomateiro",
    "Virus",
    ["Tomato yellow leaf curl virus (TYLCV)"],
    "Doenca viral que compromete o crescimento "
    "e a produtividade do tomateiro.",
    [
        "Enrolamento das folhas para cima.",
        "Amarelecimento das margens foliares.",
        "Reducao do crescimento."
    ],
    ["Presenca de moscas-brancas vetoras"],
    "Transmissao por moscas-brancas do complexo "
    "Bemisia tabaci.",
    [
        "Utilizar mudas sadias.",
        "Monitorar moscas-brancas.",
        "Utilizar cultivares resistentes quando disponiveis."
    ],
    ["virus_amarelo"]
)

adicionar(
    "Tomato___Tomato_mosaic_virus",
    "Mosaico do tomateiro",
    "Virus",
    ["Tomato mosaic virus (ToMV)"],
    "Doenca viral que pode alterar a coloracao "
    "e o desenvolvimento foliar.",
    [
        "Padrao de mosaico verde-claro e verde-escuro.",
        "Deformacao das folhas.",
        "Reducao do vigor."
    ],
    ["Contato com material contaminado"],
    "Transmissao mecanica, ferramentas "
    "e sementes contaminadas.",
    [
        "Utilizar sementes sadias.",
        "Higienizar maos e ferramentas.",
        "Utilizar cultivares resistentes."
    ],
    ["mosaico"]
)


# =====================================================
# CLASSES SAUDAVEIS
# =====================================================

for cultura in [
    "Apple",
    "Blueberry",
    "Cherry_(including_sour)",
    "Corn_(maize)",
    "Grape",
    "Peach",
    "Pepper,_bell",
    "Potato",
    "Raspberry",
    "Soybean",
    "Strawberry",
    "Tomato"
]:

    adicionar(
        f"{cultura}___healthy",
        "Aparencia foliar saudavel",
        "Saudavel",
        [],
        "A rede classificou a imagem na categoria "
        "saudavel da cultura prevista.",
        [
            "A classe representa uma aparencia "
            "foliar compativel com o rotulo saudavel."
        ],
        [],
        "Nao se aplica.",
        [
            "Monitorar regularmente a planta.",
            "Manter irrigacao e nutricao adequadas.",
            "Investigar novos sintomas caso aparecam."
        ],
        []
    )

    BASE[f"{cultura}___healthy"]["aviso"] = (
        "A classificacao como saudavel nao exclui "
        "infeccoes latentes, doencas nao contempladas "
        "ou problemas nao visiveis na fotografia."
    )


# =====================================================
# VALIDAR AS 38 CLASSES
# =====================================================

with MANIFESTO.open(encoding="utf-8") as f:

    classes_modelo = {
        int(r["indice_classe"]): r["classe_plantvillage"]
        for r in csv.DictReader(f)
    }

assert len(classes_modelo) == 38
assert set(classes_modelo) == set(range(38))

faltantes = set(classes_modelo.values()) - set(BASE)
extras = set(BASE) - set(classes_modelo.values())

assert not faltantes, f"Classes faltantes: {faltantes}"
assert not extras, f"Classes extras: {extras}"

assert len(BASE) == 38

BASE_ORDENADA = {
    classe: {
        "indice_classe": indice,
        **BASE[classe]
    }
    for indice, classe in sorted(classes_modelo.items())
}

tipos = Counter(
    ficha["tipo"] for ficha in BASE.values()
)

assert tipos["Saudavel"] == 12

for ficha in BASE.values():

    if ficha["tipo"] != "Saudavel":

        assert ficha["agentes_associados"]
        assert ficha["referencias"]

        assert all(
            url.startswith("https://")
            for url in ficha["referencias"]
        )


# =====================================================
# SALVAR BASE DE CONHECIMENTO
# =====================================================

SAIDA.parent.mkdir(parents=True, exist_ok=True)

with SAIDA.open("x", encoding="utf-8") as f:

    json.dump(
        BASE_ORDENADA,
        f,
        ensure_ascii=False,
        indent=4
    )

print("=" * 60)
print("BASE FITOPATOLOGICA - AGROVISION AI")
print("=" * 60)

print("Total de classes:", len(BASE))
print("Culturas:", len(CULTURAS))

print("\nTIPOS DE CONDICAO")

for tipo, quantidade in sorted(tipos.items()):
    print(f"{tipo}: {quantidade}")

print("\nFichas de doencas e pragas:", 38 - tipos["Saudavel"])
print("Fichas saudaveis:", tipos["Saudavel"])

print("\nClasses faltantes:", len(faltantes))
print("Classes extras:", len(extras))

print("\nArquivo gerado:", SAIDA)
print("Todas as validacoes foram aprovadas.")
