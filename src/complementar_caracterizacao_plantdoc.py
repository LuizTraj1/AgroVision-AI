import csv
import unicodedata
from pathlib import Path
from collections import Counter

ENTRADA = Path(
    "results/caracterizacao_aquisicao_plantdoc_preliminar.csv"
)

SAIDA = Path(
    "results/caracterizacao_visual_plantdoc.csv"
)


def normalizar(texto):

    texto = unicodedata.normalize("NFKD", texto.lower())

    return "".join(
        c for c in texto
        if not unicodedata.combining(c)
    )


def identificar(texto, termos):

    return (
        "IDENTIFICADO"
        if any(termo in texto for termo in termos)
        else "NAO_DOCUMENTADO"
    )


CRITERIOS = {

    "evidencia_marca_dagua": [
        "marca-dagua",
        "marca d'agua",
        "marca d-agua",
        "marca dagua",
        "watermark"
    ],

    "evidencia_fundo_uniforme": [
        "fundo branco",
        "fundo artificial",
        "fundo uniforme",
        "fundo quadriculado"
    ],

    "evidencia_vegetacao_entorno": [
        "ambiente natural",
        "vegetacao no entorno"
    ],

    "evidencia_composicao": [
        "composicao",
        "duas faces foliares"
    ],

    "evidencia_material_didatico": [
        "material didatico",
        "material cientifico"
    ],

    "evidencia_fotografia_comercial": [
        "fotografia comercial"
    ]
}

with ENTRADA.open(encoding="utf-8", newline="") as f:
    registros = list(csv.DictReader(f))

assert len(registros) == 222
assert len({r["id"] for r in registros}) == 222

resultados = []

for item in registros:

    observacao = normalizar(
        item["observacao"] + " " +
        item["observacao_aquisicao"]
    )

    caracteristicas = {
        campo: identificar(observacao, termos)
        for campo, termos in CRITERIOS.items()
    }

    if item["avaliacao_visual"] == "FORMATO_INADEQUADO":

        caracteristicas[
            "evidencia_material_didatico"
        ] = "IDENTIFICADO"

    menor_dimensao = min(
        int(item["largura_pixels"]),
        int(item["altura_pixels"])
    )

    resultados.append({
        **item,
        **caracteristicas,
        "menor_dimensao_pixels": menor_dimensao,
        "necessita_ampliacao_resize256": (
            "SIM" if menor_dimensao < 256 else "NAO"
        ),
        "fonte_caracterizacao_visual":
            "OBSERVACOES_DA_AUDITORIA_PREVIA"
    })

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
print("CARACTERIZACAO VISUAL COMPLEMENTAR")
print("=" * 65)

print("Total de imagens:", len(resultados))

for campo in CRITERIOS:

    contagem = Counter(
        item[campo] for item in resultados
    )

    print("\n" + campo.upper())

    for categoria, quantidade in contagem.items():

        print(
            f"  {categoria}: {quantidade} "
            f"({quantidade/222*100:.2f}%)"
        )

print("\nTEXTOS DIAGNOSTICOS IDENTIFICADOS:")

print(sum(
    item["texto_diagnostico_visivel"] == "SIM"
    for item in resultados
))

print("\nIMAGENS QUE NECESSITAM DE AMPLIACAO:")

print(sum(
    item["necessita_ampliacao_resize256"] == "SIM"
    for item in resultados
))

print("\nRELATORIO SALVO EM:")
print(SAIDA)

print("\nCaracteristicas podem coexistir.")
print("NAO_DOCUMENTADO nao significa ausencia.")
print("Nenhuma imagem ou rotulo foi modificado.")
