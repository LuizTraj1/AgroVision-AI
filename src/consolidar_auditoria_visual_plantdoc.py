import csv
from pathlib import Path
from collections import Counter

RESULTS = Path("results")

MANIFESTO = RESULTS / "manifesto_teste_externo_limpo.csv"

MAPEAMENTO = RESULTS / "mapeamento_classes_ampliado.csv"

SAIDA = RESULTS / "auditoria_visual_plantdoc_consolidada.csv"

ARQUIVOS = {
    "CANDIDATAS_DOENCAS": (
        RESULTS / "auditoria_visual_classes_candidatas.csv",
        50
    ),
    "PROPOSTAS_SAUDAVEIS": (
        RESULTS / "auditoria_visual_classes_saudaveis.csv",
        89
    ),
    "CORRESPONDENCIA_DIRETA": (
        RESULTS / "auditoria_visual_classes_diretas.csv",
        83
    )
}

TEXTOS_DIAGNOSTICOS = {
    "C02-03",
    "C06-03",
    "D01-06",
    "D03-01",
    "D06-01",
    "D07-01",
    "D07-07",
    "D08-01",
    "D10-06"
}


def ler_csv(caminho):
    with caminho.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def normalizar_caminho(caminho):
    return str(Path(caminho).resolve())


print("=" * 65)
print("CONSOLIDACAO GERAL DA AUDITORIA VISUAL")
print("=" * 65)

# =====================================================
# LEITURA DO MANIFESTO
# =====================================================

manifesto = ler_csv(MANIFESTO)

assert len(manifesto) == 222, (
    "Quantidade inesperada no manifesto."
)

manifesto_por_imagem = {
    normalizar_caminho(item["imagem"]): item
    for item in manifesto
}

assert len(manifesto_por_imagem) == 222, (
    "Caminhos duplicados no manifesto."
)

# =====================================================
# LEITURA DO MAPEAMENTO
# =====================================================

registros_mapeamento = ler_csv(MAPEAMENTO)

mapa = {
    item["classe_plantdoc"]: item
    for item in registros_mapeamento
}

assert len(mapa) == len(registros_mapeamento)

# =====================================================
# CONSOLIDACAO DOS TRES RELATORIOS
# =====================================================

resultados = []

for grupo, (arquivo, quantidade_esperada) in ARQUIVOS.items():

    registros = ler_csv(arquivo)

    assert len(registros) == quantidade_esperada, (
        f"Quantidade divergente: {arquivo}"
    )

    print(f"\n{grupo}: {len(registros)} registros")

    for item in registros:

        identificador = item["id"]
        classe = item["classe_plantdoc"]
        caminho = normalizar_caminho(item["imagem"])

        assert caminho in manifesto_por_imagem, (
            f"Imagem ausente no manifesto: {caminho}"
        )

        assert Path(caminho).is_file(), (
            f"Imagem inexistente: {caminho}"
        )

        assert manifesto_por_imagem[caminho]["classe"] == classe, (
            f"Classe original divergente: {identificador}"
        )

        assert classe in mapa, (
            f"Classe ausente no mapeamento: {classe}"
        )

        assert (
            item["classe_plantvillage_proposta"]
            == mapa[classe]["classe_plantvillage"]
        ), f"Mapeamento divergente: {identificador}"

        resultados.append({
            "id": identificador,
            "grupo_auditoria": grupo,
            "classe_plantdoc": classe,
            "classe_plantvillage_proposta":
                item["classe_plantvillage_proposta"],
            "imagem": item["imagem"],
            "status_mapeamento_original":
                mapa[classe]["status"],
            "avaliacao_visual":
                item["avaliacao_visual"],
            "observacao": item["observacao"],
            "texto_diagnostico_visivel": (
                "SIM"
                if identificador in TEXTOS_DIAGNOSTICOS
                else "NAO_IDENTIFICADO"
            ),
            "confirmacao_etiologica":
                item["confirmacao_etiologica"],
            "metodo": item["metodo"]
        })

# =====================================================
# VALIDACOES DE INTEGRIDADE
# =====================================================

ids = [item["id"] for item in resultados]

caminhos = [
    normalizar_caminho(item["imagem"])
    for item in resultados
]

assert len(resultados) == 222

assert len(set(ids)) == 222, (
    "Identificadores duplicados."
)

assert len(set(caminhos)) == 222, (
    "Imagens duplicadas na consolidacao."
)

assert set(caminhos) == set(manifesto_por_imagem), (
    "Divergencia entre auditoria e manifesto."
)

classes = set(
    item["classe_plantdoc"]
    for item in resultados
)

assert len(classes) == 27

contagem = Counter(
    item["avaliacao_visual"]
    for item in resultados
)

ESPERADO = {
    "COMPATIVEL": 80,
    "APARENTEMENTE_SAUDAVEL": 65,
    "SUSPEITA": 36,
    "INCONCLUSIVA": 34,
    "FORMATO_INADEQUADO": 7
}

assert contagem == ESPERADO, (
    "Contagem das avaliacoes divergente."
)

assert TEXTOS_DIAGNOSTICOS <= set(ids)

textos_identificados = sum(
    item["texto_diagnostico_visivel"] == "SIM"
    for item in resultados
)

assert textos_identificados == 9

# =====================================================
# SALVAR RELATORIO
# =====================================================

resultados.sort(
    key=lambda item: item["id"]
)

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

# =====================================================
# APRESENTAR RESULTADOS
# =====================================================

print("\n" + "=" * 65)
print("VALIDACOES DE INTEGRIDADE")
print("=" * 65)

print("Total de imagens:", len(resultados))
print("Identificadores unicos:", len(set(ids)))
print("Caminhos unicos:", len(set(caminhos)))
print("Classes presentes:", len(classes))
print("Correspondencia com manifesto: OK")
print("Correspondencia com mapeamento: OK")

print("\n" + "=" * 65)
print("RESULTADOS CONSOLIDADOS")
print("=" * 65)

for categoria, quantidade in ESPERADO.items():

    percentual = quantidade / len(resultados) * 100

    print(
        f"{categoria}: "
        f"{quantidade} ({percentual:.2f}%)"
    )

print("\nTextos diagnosticos identificados:",
      textos_identificados)

print("\nRELATORIO SALVO EM:")
print(SAIDA)

print("\nNenhuma imagem foi excluida.")
print("Nenhum rotulo original foi modificado.")
print("Todas as validacoes foram aprovadas.")
