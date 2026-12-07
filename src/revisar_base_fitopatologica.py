import json
import re
import shutil

from pathlib import Path
from collections import Counter

RAIZ = Path(__file__).resolve().parents[1]

ARQUIVO = RAIZ / "knowledge" / "doencas.json"

BACKUP = (
    RAIZ / "results" / "backups"
    / "doencas_antes_revisao.json"
)

with ARQUIVO.open(encoding="utf-8") as f:
    base = json.load(f)

assert len(base) == 38

classes_originais = {
    chave: ficha["indice_classe"]
    for chave, ficha in base.items()
}

# =====================================================
# CORRECAO ORTOGRAFICA
# =====================================================

correcoes = dict(
    item.split(":")
    for item in """
    doenca:doença
    doencas:doenças
    lesao:lesão
    lesoes:lesões
    fungico:fúngico
    fungica:fúngica
    fungicas:fúngicas
    fungicos:fúngicos
    disseminacao:disseminação
    prevencao:prevenção
    classificacao:classificação
    classificacoes:classificações
    diagnostico:diagnóstico
    hipotese:hipótese
    nao:não
    agua:água
    acaro:ácaro
    acaros:ácaros
    bacteria:bactéria
    bacterias:bactérias
    virus:vírus
    saudavel:saudável
    saudaveis:saudáveis
    aparencia:aparência
    compativel:compatível
    nutricao:nutrição
    irrigacao:irrigação
    avaliacao:avaliação
    orientacao:orientação
    orientacoes:orientações
    ventilacao:ventilação
    circulacao:circulação
    rotacao:rotação
    reducao:redução
    presenca:presença
    ausencia:ausência
    concentricos:concêntricos
    aneis:anéis
    necroticas:necróticas
    necroticos:necróticos
    necrotica:necrótica
    necrotico:necrótico
    areas:áreas
    pustulas:pústulas
    hibridos:híbridos
    residuos:resíduos
    junipero:junípero
    juniperos:juníperos
    pimentao:pimentão
    abobora:abóbora
    oidio:oídio
    podridao:podridão
    psilideo:psilídeo
    assimetrico:assimétrico
    sistemica:sistêmica
    infeccao:infecção
    infeccoes:infecções
    tecnica:técnica
    tecnicas:técnicas
    tecnico:técnico
    visiveis:visíveis
    celulas:células
    espacamento:espaçamento
    transmissao:transmissão
    mecanica:mecânica
    maos:mãos
    rapido:rápido
    rapida:rápida
    periodos:períodos
    condicao:condição
    condicoes:condições
    favoraveis:favoráveis
    suscetiveis:suscetíveis
    nutricionais:nutricionais
    necrose:necrose
    clinica:clínica
    confianca:confiança
    confirmacao:confirmação
    generalizacao:generalização
    numerica:numérica
    informacao:informação
    informacoes:informações
    uniao:união
    historico:histórico
    especie:espécie
    especies:espécies
    caracteristicas:características
    producao:produção
    distribuicao:distribuição
    esbranquiçado:esbranquiçado
    esbranquicado:esbranquiçado
    """.split()
)


def corrigir_texto(texto):

    def substituir(match):

        original = match.group(0)

        corrigido = correcoes.get(
            original.lower(),
            original
        )

        if original.isupper():
            return corrigido.upper()

        if original[0].isupper():
            return corrigido.capitalize()

        return corrigido

    return re.sub(
        r"\b[^\W\d_]+\b",
        substituir,
        texto,
        flags=re.UNICODE
    )


campos_textuais = [
    "cultura",
    "nome",
    "tipo",
    "descricao",
    "sintomas",
    "condicoes_favoraveis",
    "disseminacao",
    "prevencao",
    "aviso"
]

for ficha in base.values():

    for campo in campos_textuais:

        valor = ficha[campo]

        if isinstance(valor, str):

            ficha[campo] = corrigir_texto(valor)

        elif isinstance(valor, list):

            ficha[campo] = [
                corrigir_texto(item)
                for item in valor
            ]


# =====================================================
# PADRONIZACAO DOS NOMES
# =====================================================

nomes = {
    "Potato___Early_blight":
        "Pinta-preta da batateira",

    "Tomato___Early_blight":
        "Pinta-preta do tomateiro",

    "Potato___Late_blight":
        "Requeima da batateira",

    "Tomato___Late_blight":
        "Requeima do tomateiro"
}

for classe, nome in nomes.items():

    base[classe]["nome"] = nome


# =====================================================
# REVISAO DAS REFERENCIAS
# =====================================================

base[
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)"
]["referencias"] = [
    "https://www.infoteca.cnptia.embrapa.br/handle/doc/1060452",
    "https://www.infectario.ufv.br/doencas-da-videira/"
]

base[
    "Cherry_(including_sour)___Powdery_mildew"
]["referencias"] = [
    "https://extension.usu.edu/planthealth/research/cherry-powdery-mildew-in-utah"
]

base["Apple___Black_rot"]["referencias"] = [
    "https://extension.unh.edu/resource/frogeye-leaf-spot-black-rot-apple-0"
]


# =====================================================
# AGENTES ASSOCIADOS A PINTA-PRETA
# =====================================================

for classe in [
    "Potato___Early_blight",
    "Tomato___Early_blight"
]:

    base[classe]["agentes_associados"] = [
        "Alternaria spp.",
        "Alternaria solani",
        "Alternaria tomatophila"
    ]


# =====================================================
# VALIDACOES
# =====================================================

assert len(base) == 38

assert classes_originais == {
    chave: ficha["indice_classe"]
    for chave, ficha in base.items()
}

for chave, ficha in base.items():

    assert ficha["classe_original"] == chave

    if ficha["tipo"] != "Saudável":

        assert ficha["agentes_associados"]
        assert ficha["referencias"]

        assert all(
            url.startswith("https://")
            for url in ficha["referencias"]
        )

tipos = Counter(
    ficha["tipo"]
    for ficha in base.values()
)

assert tipos["Saudável"] == 12

# =====================================================
# BACKUP E SALVAMENTO
# =====================================================

BACKUP.parent.mkdir(
    parents=True,
    exist_ok=True
)

if not BACKUP.exists():
    shutil.copy2(ARQUIVO, BACKUP)

temporario = ARQUIVO.with_suffix(".json.tmp")

temporario.write_text(
    json.dumps(
        base,
        ensure_ascii=False,
        indent=4
    ) + "\n",
    encoding="utf-8"
)

temporario.replace(ARQUIVO)

print("=" * 60)
print("REVISAO FITOPATOLOGICA - AGROVISION AI")
print("=" * 60)

print("Total de fichas:", len(base))
print("Classes originais: PRESERVADAS")
print("Indices das classes: PRESERVADOS")
print("Correcao ortografica: APLICADA")
print("Padronizacao dos nomes: APLICADA")
print("Atualizacao das referencias: APLICADA")

print("\nTIPOS DE CONDICAO")

for tipo, quantidade in sorted(tipos.items()):
    print(f"{tipo}: {quantidade}")

print("\nBackup:", BACKUP)
print("Arquivo atualizado:", ARQUIVO)

print("\nVALIDACOES APROVADAS")
