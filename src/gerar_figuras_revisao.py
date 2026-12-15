"""Gera as figuras descritivas 05, 06 e 08 em SVG a partir das estatísticas publicadas."""

import argparse
import csv
import json
from pathlib import Path
from xml.etree import ElementTree as ET

RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "scientific_results/analise_erros_classes"
MODELOS = ("E1", "E2", "E3", "E4")
CORES = ("#276181", "#a74e18", "#277152", "#86406b")


def ler(nome):
    with (DADOS / nome).open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def criar_svg(titulo, legenda, largura, altura):
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(largura),
                     height=str(altura), viewBox=f"0 0 {largura} {altura}", role="img")
    ET.SubElement(svg, "title").text = titulo
    ET.SubElement(svg, "desc").text = legenda
    ET.SubElement(svg, "rect", width="100%", height="100%", fill="white")

    def texto(x, y, valor, tamanho=14, ancora="start", negrito=False):
        ET.SubElement(svg, "text", {"x": str(x), "y": str(y), "font-family": "DejaVu Sans, sans-serif",
                      "font-size": str(tamanho), "font-weight": "bold" if negrito else "normal",
                      "text-anchor": ancora, "fill": "#22353c"}).text = valor

    def traco(x1, y1, x2, y2, cor, largura=1):
        ET.SubElement(svg, "line", x1=f"{x1:.3f}", y1=f"{y1:.3f}", x2=f"{x2:.3f}",
                      y2=f"{y2:.3f}", stroke=cor, attrib={"stroke-width": str(largura)})

    texto(16, 34, titulo, 22, negrito=True)
    texto(16, 62, legenda)
    return svg, texto, traco


def figura(titulo, legenda, rotulos, series, minimo):
    """Quatro painéis de pontos e barras horizontais, todos com a mesma escala percentual."""
    esquerda, painel, escala, passo = 360, 193, 1.45, 39
    inicio = 137
    fim = inicio + (len(rotulos) - 1) * passo
    svg, texto, traco = criar_svg(titulo, legenda, esquerda + 4 * painel + 10, fim + 61)
    for i, rotulo in enumerate(rotulos):
        texto(16, inicio + i * passo + 5, rotulo)
    for j, (modelo, cor) in enumerate(zip(MODELOS, CORES)):
        zero = esquerda + painel * j - minimo * escala
        texto(zero + (100 + minimo) * escala / 2, 102, modelo, 17, "middle", True)
        for tick in (0, 50, 100):
            x = zero + tick * escala
            traco(x, inicio - 17, x, fim + 17, "#c1cacd")
            texto(x, fim + 39, f"{tick}%", 13, "middle")
        for i, (media, dp) in enumerate(series[modelo]):
            y = inicio + passo * i
            x = zero + escala * media
            delta = escala * dp
            traco(x - delta, y, x + delta, y, cor, 2)
            for ponta in (x - delta, x + delta):
                traco(ponta, y - 4, ponta, y + 4, cor, 1.6)
            ponto = ET.SubElement(svg, "circle", cx=f"{x:.3f}", cy=str(y), r="4", fill=cor)
            ET.SubElement(ponto, "title").text = f"{modelo} · {rotulos[i]} · {media:.4f} ± {dp:.4f}%"
    ET.indent(svg)
    return ET.tostring(svg, encoding="utf-8", xml_declaration=True)


def percentual(linha, campo):
    if int(linha["n_sementes"]) != 3:
        raise ValueError("A figura exige três sementes.")
    return 100 * float(linha[campo + "_media"]), 100 * float(linha[campo + "_dp"])


def figura_oracle():
    modos = (("direto", "Direto"), ("hierarquico", "Hierárquico"), ("referencia", "Oracle"))
    recortes = (("externo_A", "Original", 83, 11, "#276181"),
                ("externo_A_sem_grupos_unitarios", "Filtrado", 77, 10, "#aa4811"))
    arquivo = RAIZ / "scientific_results/auditoria_oracle_A/medias_dp.csv"
    with arquivo.open(encoding="utf-8", newline="") as entrada:
        linhas = list(csv.DictReader(entrada))
    dados = {(r["cenario"], r["codigo"], r["modo"]): r for r in linhas}
    if len(linhas) != len(dados) or len(dados) != len(MODELOS) * len(modos) * len(recortes):
        raise ValueError("São necessárias 24 combinações distintas de recorte, modelo e modo.")

    svg, texto, traco = criar_svg(
        "F1 macro no PlantDoc A antes e depois da exclusão dos grupos unitários",
        "Média ± 1 DP amostral (%)  ·  10 épocas  ·  sementes 42, 123 e 2026", 1140, 500)
    for k, (_, nome, n, classes, cor) in enumerate(recortes):
        x = 23 + k * 390
        ET.SubElement(svg, "circle", cx=str(x), cy="94", r="6", fill=cor)
        texto(x + 15, 100, f"{nome}  ·  {n} imagens e {classes} classes", 16)
    for j, (modo, titulo) in enumerate(modos):
        inicio = 80 + j * 358
        texto(inicio + 140, 144, titulo, 18, "middle", True)
        for tick in range(10, 71, 10):
            x = inicio + 4 * (tick - 10)
            traco(x, 160, x, 449, "#d5dfe2")
            texto(x, 477, f"{tick}%", 13, "middle")
        for i, modelo in enumerate(MODELOS):
            y = 180 + 75 * i
            if j == 0:
                texto(16, y + 18, modelo, 17, negrito=True)
            for k, (cenario, nome, n, classes, cor) in enumerate(recortes):
                r = dados[cenario, modelo, modo]
                if (int(r["imagens"]), int(r["classes_referencia"]), int(r["sementes"])) != (n, classes, 3):
                    raise ValueError(f"Suporte inesperado para {cenario}, {modelo}, {modo}.")
                media, dp = 100 * float(r["f1_macro_media"]), 100 * float(r["f1_macro_dp"])
                x, cy = inicio + 4 * (media - 10), y + k * 25
                delta = 4 * dp
                traco(x - delta, cy, x + delta, cy, cor, 2)
                for ponta in (x - delta, x + delta):
                    traco(ponta, cy - 5, ponta, cy + 5, cor, 2)
                ponto = ET.SubElement(svg, "circle", cx=f"{x:.3f}", cy=str(cy), r="5", fill=cor)
                valor = f"{media:.4f} ± {dp:.4f}%".replace(".", ",")
                ET.SubElement(ponto, "title").text = f"{modelo} · {titulo} · {nome} · {valor}"
                texto(inicio + 305, cy + 5, f"{media:.2f}".replace(".", ","), 15, "end")
    ET.indent(svg)
    return ET.tostring(svg, encoding="utf-8", xml_declaration=True)


def gerar(saida):
    erros = {(r["codigo"], r["cenario"]): r for r in ler("estatisticas_decomposicao_erros.csv")}
    dominios = (("interno_A", "PlantVillage"), ("externo_A", "PlantDoc"))
    categorias = (("taxa_classificacao_correta", "Classificação correta"),
                  ("taxa_cultura_correta_condicao_errada", "Planta correta, condição errada"),
                  ("taxa_cultura_errada", "Planta errada"))
    rotulos = [f"{nome} · {dominio}" for _, nome in categorias for _, dominio in dominios]
    series = {m: [percentual(erros[m, c], campo) for campo, _ in categorias for c, _ in dominios]
              for m in MODELOS}
    erros_svg = figura("Decomposição das classificações no cenário A",
                       "Porcentagem de previsões · média ± 1 DP amostral · "
                       "10 épocas · sementes 42, 123 e 2026", rotulos, series, 0)

    classes = {(r["codigo"], r["classe"]): r for r in ler("estatisticas_por_classe.csv")
               if r["cenario"] == "externo_A"}
    fichas = json.loads((RAIZ / "knowledge/doencas.json").read_text(encoding="utf-8"))
    ordem = sorted(c for m, c in classes if m == "E1")
    if len(ordem) != 11:
        raise ValueError("A figura exige as 11 classes de referência de A.")
    rotulos = [f"{fichas[c]['nome']} (n={classes['E1', c]['suporte_por_semente']})" for c in ordem]
    series = {m: [percentual(classes[m, c], "f1") for c in ordem] for m in MODELOS}
    classes_svg = figura("F1 por condição foliar no PlantDoc A",
                         "F1 por classe (%) · média ± 1 DP amostral · 83 imagens · "
                         "10 épocas · sementes 42, 123 e 2026", rotulos, series, -10)
    oracle_svg = figura_oracle()
    saida.mkdir(parents=True, exist_ok=False)
    for nome, dados in (("fig05_decomposicao_dp", erros_svg), ("fig06_f1_por_classe_dp", classes_svg),
                        ("fig08_oracle_A_dp", oracle_svg)):
        with (saida / f"{nome}.svg").open("xb") as arquivo:
            arquivo.write(dados)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", required=True, type=Path, help="Novo diretório para as três figuras.")
    gerar(parser.parse_args().saida)
