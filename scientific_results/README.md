# Resultados científicos — AgroVision AI

Universidade Federal do Rio Grande do Norte — UFRN
Escola de Ciências e Tecnologia — ECT

Disciplina: Aprendizado Profundo — 2026.2
Professor: Helton Maia
Autor: Luiz Fernando Pereira Trajano

## 1. Apresentação

Este diretório reúne os resultados científicos selecionados
dos experimentos realizados no projeto AgroVision AI.

Os arquivos foram copiados dos resultados originais,
com verificação de integridade por SHA-256.

## 2. Organização dos resultados

| Diretório | Conteúdo |
|---|---|
| consolidacao_treinamento | Histórico e métricas dos treinamentos E1–E4 |
| metricas_avaliacao | Avaliações internas e externas |
| analise_generalizacao | Comparações experimentais e análise de sensibilidade |
| analise_calibracao | Calibração por faixas de confiança da predição |
| analise_erros_classes | Desempenho por classe e decomposição dos erros |
| avaliacao_identificacao_vegetal | Métricas do identificador E5 |
| metricas_hierarquicas | Comparação entre os três modos de classificação |
| graficos_cientificos | Figuras científicas históricas em PNG e SVG |
| [auditoria_oracle_A](auditoria_oracle_A/) | Auditoria das 36 avaliações, composição, métricas e ganhos pareados antes e depois do filtro, com SHA-256 |
| [revisao_cientifica](revisao_cientifica/) | Figuras 05, 06 e 08 com barras de DP e SHA-256 |

## 3. Protocolo principal de 10 épocas

- Arquitetura: EfficientNet-B0.
- Experimentos: E1, E2, E3, E4 e E5.
- Sementes: 42, 123 e 2026.
- Modelos deste protocolo: 15.
- Classificadores de doenças e folhas saudáveis: 12.
- Identificadores vegetais: 3.
- Previsões avaliadas na classificação de imagens de folhas: 100.392.
- Previsões de identificação vegetal: 25.098.
- Avaliações hierárquicas individuais: 360.
- Estatísticas hierárquicas agregadas: 120.
- Gaps hierárquicos calculados: 108.

O complemento de 20 épocas recomeçou E1, E4 e E5 desde ImageNet apenas com a semente 42. A investigação exploratória R02/R03 do E4 também utilizou somente a semente 42 e incluiu duas trajetórias contínuas até a época 50. Cada protocolo possui seu próprio conjunto de resultados. [Complemento de 20 épocas](../docs/EXPERIMENTO_20_EPOCAS.md) · [Protocolo R02/R03 e 50 épocas](../docs/E4_FINAL_50_EPOCAS.md)

As previsões originais E1–E4 foram reproduzidas
sem divergências na classificação Top-1.

## 4. Cenários experimentais

| Cenário | Teste interno | Teste externo |
|---|---:|---:|
| A | 1.995 | 83 |
| B | 3.131 | 113 |
| C | 5.526 | 222 |
| Interno completo | 8.144 | — |

O cenário A é a avaliação principal, por apresentar
as correspondências de classes mais confiáveis.

Os cenários B e C representam análises complementares
com maior incerteza semântica.

## 5. Principais resultados

### Classificação de doenças e folhas saudáveis — E1–E4

F1 macro (%) e gap A (p.p.), média ± desvio-padrão amostral das três sementes.

| Modelo | Interno completo (8.144 imagens, 38 classes) | Interno A (1.995 imagens, 11 classes) | Externo A (83 imagens, 11 classes) | Gap A pareado (p.p.) |
|---|---:|---:|---:|---:|
| E1 | 97,2277 ± 0,0735 | 96,4635 ± 0,2107 | 33,6391 ± 2,1616 | 62,8244 ± 2,1831 |
| E2 | 95,9725 ± 0,0825 | 95,0710 ± 0,4832 | 30,5539 ± 3,4942 | 64,5171 ± 3,2234 |
| E3 | 98,6254 ± 0,0447 | 98,0611 ± 0,2029 | 29,2682 ± 5,6794 | 68,7929 ± 5,8480 |
| E4 | 98,1279 ± 0,2794 | 97,7298 ± 0,2954 | 31,9669 ± 4,0536 | 65,7629 ± 4,0135 |

O gap A é a diferença entre o F1 interno A e o externo A na mesma semente, resumida sobre as três diferenças. Os quatro modelos obtiveram F1 menor no PlantDoc. [Métricas individuais](metricas_avaliacao/metricas_individuais.csv) · [Gaps por semente](metricas_avaliacao/gaps_generalizacao_individuais.csv)

### Identificação vegetal — E5

O E5 avalia 14 grupos internos e os 13 representados no teste externo completo.

| Métrica (%) · média ± DP, 10 épocas | PlantVillage (8.144 imagens) | PlantDoc completo (222 imagens) |
|---|---:|---:|
| Acurácia | 99,5702 ± 0,0535 | 57,2072 ± 2,0642 |
| Acurácia top-3 | 99,9509 ± 0,0325 | 80,9309 ± 0,9377 |
| Precisão macro | 99,4215 ± 0,0989 | 54,2141 ± 2,0957 |
| Recall macro | 99,5227 ± 0,0682 | 49,6200 ± 0,3346 |
| F1 macro | 99,4690 ± 0,0751 | 47,8620 ± 1,1750 |

O gap de F1 macro foi de 51,6070 ± 1,2424 p.p. [Avaliações E5 por semente](avaliacao_identificacao_vegetal/)

### Classificação hierárquica — cenário A original

F1 macro global (%) em 83 imagens e 11 classes de referência, média ± DP amostral das três sementes. A métrica inclui a candidata de cada resposta inconclusiva.

| Modelo | Direto | Hierárquico | Oracle |
|---|---:|---:|---:|
| E1 | 33,6391 ± 2,1616 | 29,1551 ± 2,0831 | 51,9767 ± 2,4736 |
| E2 | 30,5539 ± 3,4942 | 26,5492 ± 2,4032 | 49,0189 ± 2,1088 |
| E3 | 29,2682 ± 5,6794 | 31,0090 ± 3,2789 | 53,5613 ± 4,0415 |
| E4 | 31,9669 ± 4,0536 | 33,7052 ± 2,7265 | 60,8166 ± 3,3601 |

### Cenário A sem grupos unitários

A [validação](auditoria_oracle_A/validacao_original.csv) reproduziu as 36 avaliações originais. As seis imagens de abóbora (7,2289% de A) eram acertos automáticos no Oracle. Sem elas, restaram 77 imagens, 10 classes de referência e nenhum acerto automático. A tabela apresenta o F1 macro e a diferença pareada por semente, com média ± DP amostral.

| Modelo | Direto (%) | Hierárquico (%) | Oracle (%) | Oracle − direto (p.p.) |
|---|---:|---:|---:|---:|
| E1 | 32,4679 ± 2,4046 | 27,3523 ± 1,7214 | 47,1744 ± 2,7209 | +14,7065 ± 4,9516 |
| E2 | 27,6707 ± 3,7562 | 24,4468 ± 2,5125 | 43,9208 ± 2,3197 | +16,2500 ± 2,9129 |
| E3 | 26,5612 ± 7,4916 | 29,2540 ± 3,3196 | 48,9174 ± 4,4457 | +22,3562 ± 8,9461 |
| E4 | 29,1588 ± 3,0862 | 32,3705 ± 2,5319 | 56,8983 ± 3,6961 | +27,7395 ± 2,0354 |

[Composição](auditoria_oracle_A/composicao.csv) · [Métricas por execução](auditoria_oracle_A/individuais.csv) · [Médias e DP](auditoria_oracle_A/medias_dp.csv) · [Ganhos por semente](auditoria_oracle_A/ganhos_oracle_direto.csv) · [Ganhos agregados](auditoria_oracle_A/ganhos_oracle_direto_medias_dp.csv) · [Hashes](auditoria_oracle_A/SHA256SUMS)

## 6. Figuras científicas

- Figura 01. As faixas nas curvas de validação representam ±1 DP amostral em cada época.
- Figuras 02–04. As barras de erro mostram ±1 DP amostral do F1 interno/externo A, do F1 externo A/B/C e do ECE, respectivamente. Os SVGs e o gerador histórico contêm essas barras. [Figuras originais](graficos_cientificos/) · [Gerador](../src/gerar_graficos_cientificos.py)
- Figuras 05–06. As versões para apresentação mostram média e barras de ±1 DP na decomposição das classificações e no F1 por classe. [Decomposição em A](revisao_cientifica/fig05_decomposicao_dp.svg) · [F1 por classe em A](revisao_cientifica/fig06_f1_por_classe_dp.svg)
- Figura 07. As matrizes históricas acumulam as contagens das três execuções. São 83 imagens avaliadas três vezes por modelo.
- Figura 08. [F1 macro nos três modos antes e depois do filtro](revisao_cientifica/fig08_oracle_A_dp.svg), com barras de ±1 DP amostral das três sementes, calculado a partir de [medias_dp.csv](auditoria_oracle_A/medias_dp.csv).

As barras das figuras 05–06 vêm das colunas de DP de cada categoria ou classe. A figura 06 mostra a extensão completa da barra mesmo quando média menos DP cai abaixo de zero. Para reproduzir os SVGs em um novo diretório, execute `python3 src/gerar_figuras_revisao.py --saida results/figuras_revisao_v1` na raiz do projeto. As figuras de 50 épocas representam uma única semente, que não permite estimar o DP entre treinamentos. [Estatísticas da decomposição](analise_erros_classes/estatisticas_decomposicao_erros.csv) · [Estatísticas por classe](analise_erros_classes/estatisticas_por_classe.csv)

## 7. Interpretação estatística

No cenário A, 83 imagens representam 11 classes. Cada acerto líquido equivale a 1,20 p.p. de acurácia. Diferenças de 2 a 4 p.p. correspondem a cerca de dois ou três acertos líquidos. O F1 macro dá peso igual às classes, de modo que a conversão depende dos rótulos verdadeiros e previstos. As três sementes usam as mesmas imagens. O DP amostral descreve a dispersão entre treinamentos. A avaliação não estimou intervalos de confiança para as diferenças nem estabeleceu superioridade estatística.

## 8. Conclusão

No cenário A, os quatro classificadores tiveram F1 macro menor no PlantDoc do que no subconjunto correspondente do PlantVillage. Mesmo após a exclusão dos grupos unitários, o Oracle manteve um ganho médio sobre a classificação direta nos quatro modelos. O Oracle representa um cenário idealizado em que o grupo vegetal verdadeiro é conhecido. Na classificação hierárquica, o E5 precisa identificar esse grupo.

A exclusão muda a composição das classes e pode alterar o número de falsos positivos por classe. Por isso, a contagem de imagens removidas, por si só, não explica a variação do F1 macro. [Auditoria do Oracle e limitações](../docs/AUDITORIA_ORACLE_A.md)

## Encerramento da otimização do E4

[e4_encerramento_seed42](e4_encerramento_seed42/) contém as tabelas, figuras e hashes da comparação entre E4 histórico de 10 e 20 épocas e os dois braços contínuos de 50 épocas. A avaliação foi feita com a semente 42. A comparação externa é exploratória. Os resultados históricos acima pertencem aos respectivos protocolos originais.

- `resumo_treino.csv` e `curvas_treino.csv` registram métricas de treino e validação.
- `metricas.csv`, `gaps.csv` e `comparacao_historica.csv` descrevem desempenho e diferenças por cenário.
- `matrizes_confusao.csv` preserva as 38 classes de saída e `calibracao_10_bins.csv` registra suporte, confiança e acurácia por intervalo.
- `proveniencia.json` registra a semente e os hashes dos manifestos. `SHA256SUMS` verifica a integridade dos artefatos publicados.

A metodologia e as limitações estão no [guia de avaliação final](../docs/AVALIACAO_FINAL_E4.md).
