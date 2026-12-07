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
| analise_calibracao | Confiança, calibração e intervalos de confiança |
| analise_erros_classes | Desempenho por classe e decomposição dos erros |
| avaliacao_identificacao_vegetal | Métricas do identificador E5 |
| metricas_hierarquicas | Comparação entre os três modos de classificação |
| graficos_cientificos | Figuras científicas em PNG e SVG |

## 3. Configuração experimental

- Arquitetura: EfficientNet-B0.
- Experimentos: E1, E2, E3, E4 e E5.
- Sementes: 42, 123 e 2026.
- Total de modelos treinados: 15.
- Modelos de classificação foliar: 12.
- Identificadores vegetais: 3.
- Previsões foliares avaliadas: 100.392.
- Previsões de identificação vegetal: 25.098.
- Avaliações hierárquicas individuais: 360.
- Estatísticas hierárquicas agregadas: 120.
- Gaps hierárquicos calculados: 108.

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

### Classificação foliar — cenário A

| Experimento | F1 interno | F1 externo |
|---|---:|---:|
| E1 | 96,46% | 33,64% |
| E2 | 95,07% | 30,55% |
| E3 | 98,06% | 29,27% |
| E4 | 97,73% | 31,97% |

### Identificação vegetal — E5

| Métrica | Interno | Externo |
|---|---:|---:|
| Acurácia | 99,57% | 57,21% |
| Top-3 | 99,95% | 80,93% |
| F1 macro | 99,47% | 47,86% |

### Classificação hierárquica — cenário externo A

| Experimento | Direto | Hierárquico | Oracle |
|---|---:|---:|---:|
| E1 | 33,64% | 29,16% | 51,98% |
| E2 | 30,55% | 26,55% | 49,02% |
| E3 | 29,27% | 31,01% | 53,56% |
| E4 | 31,97% | 33,71% | 60,82% |

Valores apresentados em F1-score macro médio.

O modo Oracle utiliza o grupo vegetal verdadeiro.
Não representa uma identificação automática.

As métricas consideram as classes candidatas,
inclusive aquelas sinalizadas como inconclusivas.

## 6. Figuras científicas

- Figura 01: curvas de aprendizado.
- Figura 02: gap de generalização.
- Figura 03: comparação dos cenários externos.
- Figura 04: análise de calibração.
- Figura 05: decomposição dos erros.
- Figura 06: F1-score por classe.
- Figura 07: matrizes de confusão dos experimentos E1–E4.

## 7. Interpretação estatística

Os resultados agregados utilizam a média e o
desvio-padrão amostral das três sementes.

As métricas expressam o desempenho experimental
nos conjuntos avaliados.

Não constituem garantia de desempenho em novas
plantações ou condições ambientais.

## 8. Conclusão

Os resultados evidenciam limitações importantes
de generalização entre PlantVillage e PlantDoc.

O conhecimento correto do grupo vegetal melhora
a classificação foliar nos experimentos realizados.

Entretanto, a identificação automática também
está sujeita à mudança de domínio.

O AgroVision AI é um protótipo acadêmico experimental,
não um sistema de diagnóstico agronômico validado.

## Encerramento da otimização do E4

[e4_encerramento_seed42](e4_encerramento_seed42/) contém as tabelas, figuras e hashes da comparação entre E4 histórico de 10 e 20 épocas e os dois braços contínuos de 50 épocas. A avaliação foi feita com a semente 42. A comparação externa é exploratória. Os resultados históricos acima pertencem aos respectivos protocolos originais.

- `resumo_treino.csv` e `curvas_treino.csv` registram métricas de treino e validação.
- `metricas.csv`, `gaps.csv` e `comparacao_historica.csv` descrevem desempenho e diferenças por cenário.
- `matrizes_confusao.csv` preserva as 38 classes de saída e `calibracao_10_bins.csv` registra suporte, confiança e acurácia por intervalo.
- `proveniencia.json` registra a semente e os hashes dos manifestos. `SHA256SUMS` verifica a integridade dos artefatos publicados.

A metodologia e as limitações estão no [guia de avaliação final](../docs/AVALIACAO_FINAL_E4.md).
