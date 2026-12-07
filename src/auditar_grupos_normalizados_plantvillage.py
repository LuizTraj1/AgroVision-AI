
import csv
import re

from pathlib import Path
from collections import defaultdict, Counter
from decimal import Decimal, InvalidOperation


# =====================================================
# 1. CONFIGURACOES
# =====================================================

MANIFESTO = Path(
    "results/manifesto_plantvillage_38_classes.csv"
)

RELATORIO = Path(
    "results/auditoria_grupos_normalizados_plantvillage.csv"
)

DETALHAMENTO = Path(
    "results/imagens_grupos_normalizados_plantvillage.csv"
)


# =====================================================
# 2. NORMALIZACAO DOS IDENTIFICADORES
# =====================================================

def normalizar_classe(classe):

    classe = re.sub(
        r"\s+",
        "",
        classe.strip().casefold()
    )

    aliases = {
        "apple_frogeyespot": "apple___black_rot"
    }

    return aliases.get(classe, classe)


def normalizar_numero(numero):

    numero = numero.strip()

    try:

        valor = Decimal(numero)

        if not valor.is_finite():
            return numero

        return format(valor.normalize(), "f")

    except InvalidOperation:

        return numero


def normalizar_leaf_id(leaf_id):

    leaf_id = leaf_id.strip()

    if not leaf_id:

        return None

    if ":::" not in leaf_id:

        return None

    classe, numero = leaf_id.rsplit(":::", 1)

    if not classe.strip() or not numero.strip():

        return None

    classe = normalizar_classe(classe)

    numero = normalizar_numero(numero)

    return f"{classe}:::{numero}"


# =====================================================
# 3. CARREGAR MANIFESTO
# =====================================================

assert MANIFESTO.exists(), (
    f"Manifesto nao encontrado: {MANIFESTO}"
)

with MANIFESTO.open(
    encoding="utf-8"
) as arquivo:

    registros = list(
        csv.DictReader(arquivo)
    )

print("=" * 65)
print("AUDITORIA DE GRUPOS NORMALIZADOS - PLANTVILLAGE")
print("=" * 65)

print("Total de imagens:", len(registros))

assert len(registros) == 54305

assert len({
    r["caminho"]
    for r in registros
}) == len(registros)

assert len({
    r["classe"]
    for r in registros
}) == 38

assert {
    r["split"]
    for r in registros
} == {"train", "val", "test"}


# =====================================================
# 4. AGRUPAR IDENTIFICADORES NORMALIZADOS
# =====================================================

grupos_normalizados = defaultdict(list)

sem_identificador = 0

identificadores_invalidos = 0

classes_divergentes = 0

for registro in registros:

    leaf_id = registro["leaf_id"].strip()

    if not leaf_id:

        sem_identificador += 1
        continue

    normalizado = normalizar_leaf_id(leaf_id)

    if normalizado is None:

        identificadores_invalidos += 1
        continue

    classe_leaf = normalizado.rsplit(":::", 1)[0]

    classe_imagem = normalizar_classe(
        registro["classe"]
    )

    if classe_leaf != classe_imagem:

        classes_divergentes += 1

    grupos_normalizados[normalizado].append(
        registro
    )


# =====================================================
# 5. ANALISAR INCONSISTENCIAS
# =====================================================

variantes_identificadores = 0

grupos_fragmentados = 0

grupos_entre_splits = 0

imagens_afetadas = set()

imagens_fragmentadas = set()

distribuicao_afetadas = Counter()

relatorio = []

detalhes = []

for leaf_id, imagens in sorted(
    grupos_normalizados.items()
):

    ids_originais = {
        r["leaf_id"]
        for r in imagens
    }

    grupos = {
        r["grupo_experimental"]
        for r in imagens
    }

    splits = {
        r["split"]
        for r in imagens
    }

    classes = {
        r["classe"]
        for r in imagens
    }

    possui_variantes = len(ids_originais) > 1

    fragmentado = len(grupos) > 1

    entre_splits = len(splits) > 1

    if possui_variantes:

        variantes_identificadores += 1

    if fragmentado:

        grupos_fragmentados += 1

        imagens_fragmentadas.update(
            r["caminho"]
            for r in imagens
        )

    if entre_splits:

        grupos_entre_splits += 1

        for registro in imagens:

            imagens_afetadas.add(
                registro["caminho"]
            )

            distribuicao_afetadas[
                registro["split"]
            ] += 1

    if not (
        possui_variantes
        or fragmentado
        or entre_splits
    ):

        continue

    if entre_splits:

        situacao = "POSSIVEL_VAZAMENTO"

    elif fragmentado:

        situacao = "GRUPO_FRAGMENTADO_MESMO_SPLIT"

    else:

        situacao = "VARIANTES_JA_AGRUPADAS"

    relatorio.append({

        "leaf_id_normalizado": leaf_id,

        "ids_originais": " | ".join(
            sorted(ids_originais)
        ),

        "classes": " | ".join(
            sorted(classes)
        ),

        "grupos_experimentais": " | ".join(
            sorted(grupos)
        ),

        "splits": " | ".join(
            sorted(splits)
        ),

        "quantidade_imagens": len(imagens),

        "quantidade_grupos": len(grupos),

        "quantidade_splits": len(splits),

        "situacao": situacao

    })

    for registro in imagens:

        detalhes.append({

            "caminho": registro["caminho"],

            "classe": registro["classe"],

            "leaf_id_original": registro["leaf_id"],

            "leaf_id_normalizado": leaf_id,

            "grupo_experimental":
                registro["grupo_experimental"],

            "split": registro["split"],

            "situacao": situacao

        })


# =====================================================
# 6. SALVAR RELATORIOS
# =====================================================

campos_relatorio = [

    "leaf_id_normalizado",
    "ids_originais",
    "classes",
    "grupos_experimentais",
    "splits",
    "quantidade_imagens",
    "quantidade_grupos",
    "quantidade_splits",
    "situacao"

]

with RELATORIO.open(
    "w",
    encoding="utf-8",
    newline=""
) as arquivo:

    escritor = csv.DictWriter(
        arquivo,
        fieldnames=campos_relatorio
    )

    escritor.writeheader()

    escritor.writerows(relatorio)


campos_detalhes = [

    "caminho",
    "classe",
    "leaf_id_original",
    "leaf_id_normalizado",
    "grupo_experimental",
    "split",
    "situacao"

]

with DETALHAMENTO.open(
    "w",
    encoding="utf-8",
    newline=""
) as arquivo:

    escritor = csv.DictWriter(
        arquivo,
        fieldnames=campos_detalhes
    )

    escritor.writeheader()

    escritor.writerows(detalhes)


# =====================================================
# 7. RESULTADOS
# =====================================================

print("\nCOBERTURA DOS IDENTIFICADORES")
print("=" * 65)

print(
    "Imagens com leaf_id interpretavel:",
    sum(
        len(imagens)
        for imagens in grupos_normalizados.values()
    )
)

print(
    "Imagens sem leaf_id:",
    sem_identificador
)

print(
    "Identificadores invalidos:",
    identificadores_invalidos
)

print(
    "Divergencias de classe apos normalizacao:",
    classes_divergentes
)

print(
    "Total de leaf_ids normalizados:",
    len(grupos_normalizados)
)

print("\nRESULTADOS DA AUDITORIA")
print("=" * 65)

print(
    "Leaf_ids com variantes de escrita:",
    variantes_identificadores
)

print(
    "Leaf_ids em multiplos grupos experimentais:",
    grupos_fragmentados
)

print(
    "Imagens em grupos fragmentados:",
    len(imagens_fragmentadas)
)

print(
    "Leaf_ids compartilhados entre splits:",
    grupos_entre_splits
)

print(
    "Imagens potencialmente afetadas:",
    len(imagens_afetadas)
)

print("\nDISTRIBUICAO DAS IMAGENS AFETADAS")

for split in ["train", "val", "test"]:

    print(
        f"{split}:",
        distribuicao_afetadas[split]
    )

print("\nCONCLUSAO PRELIMINAR")
print("=" * 65)

if grupos_entre_splits > 0:

    print("ATENCAO: POSSIVEL VAZAMENTO DETECTADO.")

    print(
        "Necessaria investigacao dos grupos "
        "antes de alterar o manifesto."
    )

else:

    print(
        "Nenhum compartilhamento entre splits "
        "detectado pelo criterio de normalizacao."
    )

print("\nRelatorio:", RELATORIO)

print("Detalhamento:", DETALHAMENTO)

print("\nAUDITORIA CONCLUIDA")
