# Experimento complementar: 10 versus 20 épocas

## Objetivo

Investigar se o prolongamento do treinamento melhora
o desempenho interno e a generalização externa dos
modelos AgroVision AI.

O protocolo principal E1–E5 usou 10 épocas e as sementes 42, 123 e 2026. Todas as tabelas deste documento comparam somente a semente 42. A extensão contínua R02/R03 até 50 épocas pertence a outra investigação. [Resultados principais](../README.md#8-resultados-científicos) · [Protocolo contínuo](E4_FINAL_50_EPOCAS.md)

## Metodologia

- Experimentos: E1, E4 e E5.
- Semente: 42.
- Treinamento desde os pesos iniciais do ImageNet.
- Mesmos manifestos e divisões experimentais.
- Mesma arquitetura e hiperparâmetros.
- Alteração experimental: 10 para 20 épocas.
- Seleção pelo F1 macro de validação.
- Resultados originais preservados.

## Reprodutibilidade

A comparação confirmou divergência de 0,000000
ponto percentual no F1 macro de validação durante
as primeiras dez épocas, na precisão reportada.

O único campo diferente nas configurações
experimentais foi o número de épocas.

## Resultados de validação

| Modelo | F1 10 épocas (%) | F1 20 épocas (%) | Ganho (p.p.) |
|---|---:|---:|---:|
| E1 | 96.973127 | 97.145903 | 0.172776 |
| E4 | 98.269129 | 98.347867 | 0.078738 |
| E5 | 99.771827 | 99.808544 | 0.036716 |

## Melhores épocas

| Modelo | Original | Complementar |
|---|---:|---:|
| E1 | 9 | 20 |
| E4 | 8 | 13 |
| E5 | 9 | 15 |

## Síntese da validação

Na semente 42, os três modelos tiveram F1 de validação ligeiramente maior com 20 épocas. As seções seguintes apresentam os resultados nos testes interno e externo.

## Localização dos resultados

    results/experimentos_20_epocas/

Job Slurm: 2317284.

As três tarefas foram concluídas com sucesso.

## Avaliação do identificador vegetal E5

Comparação controlada utilizando a semente 42.

### Teste interno — PlantVillage

| Métrica | 10 épocas (%) | 20 épocas (%) | Delta (p.p.) |
|---|---:|---:|---:|
| Acurácia | 99.6071 | 99.6685 | +0.0614 |
| Top-3 | 99.9877 | 99.9263 | -0.0614 |
| Precisão macro | 99.4439 | 99.5583 | +0.1143 |
| Recall macro | 99.5945 | 99.6580 | +0.0635 |
| F1 macro | 99.5165 | 99.6028 | +0.0863 |

### Teste externo — PlantDoc

| Métrica | 10 épocas (%) | 20 épocas (%) | Delta (p.p.) |
|---|---:|---:|---:|
| Acurácia | 56.7568 | 58.5586 | +1.8018 |
| Top-3 | 80.6306 | 82.4324 | +1.8018 |
| Precisão macro | 52.3082 | 54.5526 | +2.2445 |
| Recall macro | 49.4060 | 51.9361 | +2.5301 |
| F1 macro | 47.7153 | 50.6866 | +2.9713 |

### Gap de generalização

- 10 épocas: 51.8013 pontos percentuais.
- 20 épocas: 48.9162 pontos percentuais.
- Redução: aproximadamente 2.8850 pontos percentuais.

### Interpretação

Nesta semente, os valores das cinco métricas externas do E5 foram maiores na execução de 20 épocas.

A quantidade de identificações corretas aumentou
de 126 para 130 entre as 222 imagens externas.

Entretanto, permanece uma diferença expressiva
entre os desempenhos interno e externo.

Os resultados são exploratórios, limitados à semente 42
e ao conjunto externo previamente analisado.

Job de avaliação: 2318539.
Estado: COMPLETED.

## Classificação de doenças e folhas saudáveis

### F1 macro — cenário externo A

| Modelo | 10 épocas (%) | 20 épocas (%) | Delta (p.p.) |
|---|---:|---:|---:|
| E1 | 32.9760 | 29.9625 | -3.0136 |
| E4 | 36.4432 | 34.0252 | -2.4179 |

Os dois classificadores apresentaram redução do
F1 macro nos seis cenários externos avaliados.

### Gap de generalização — cenário A

| Modelo | 10 épocas (p.p.) | 20 épocas (p.p.) |
|---|---:|---:|
| E1 | 63.7251 | 67.1579 |
| E4 | 61.2443 | 63.9716 |

## Calibração

O Expected Calibration Error foi calculado utilizando
10 faixas de confiança da predição, conforme a metodologia
experimental original.

| Modelo | Cenário | ECE 10 épocas (%) | ECE 20 épocas (%) |
|---|---|---:|---:|
| E1 | A | 46.8127 | 55.5802 |
| E1 | B | 46.0350 | 54.3079 |
| E1 | C | 45.4897 | 52.6894 |
| E4 | A | 48.2131 | 52.1469 |
| E4 | B | 48.5450 | 53.1064 |
| E4 | C | 44.8898 | 51.9080 |

O ECE observado foi maior nas execuções de 20 épocas nos cenários externos A, B e C.

A taxa de erro entre previsões com confiança igual
ou superior a 90% aumentou no E1 e diminuiu no E4.

Esses indicadores representam aspectos diferentes
do comportamento de calibração.

## Classificação hierárquica

Foram avaliadas 24 combinações em três cenários externos. Para cada
um dos dois classificadores de imagens de folhas, a análise cruzou
as duas durações de treino do classificador com as duas do
identificador vegetal.

### F1 macro global (%)

| Combinação | Cenário A | Cenário B | Cenário C |
|---|---:|---:|---:|
| E1-10 + E5-10 | 27.6318 | 27.0517 | 26.3417 |
| E1-10 + E5-20 | 37.6250 | 34.7589 | 29.5230 |
| E1-20 + E5-10 | 28.9034 | 27.2814 | 27.1239 |
| E1-20 + E5-20 | 37.8766 | 34.5818 | 29.7606 |
| E4-10 + E5-10 | 34.1499 | 34.6412 | 33.8997 |
| E4-10 + E5-20 | 40.2057 | 41.3518 | 36.7295 |
| E4-20 + E5-10 | 36.2675 | 34.4480 | 34.0303 |
| E4-20 + E5-20 | 42.0454 | 39.8868 | 37.1071 |

O F1 macro foi maior com o E5 de 20 épocas em todos os pares em que variou apenas o tempo de treino do identificador.

## Avaliação seletiva — cenário externo A

| Combinação | F1 global (%) | Cobertura (%) | Acurácia seletiva (%) | Acertos aceitos |
|---|---:|---:|---:|---:|
| E1-10 + E5-10 | 27.63 | 53.01 | 29.55 | 13/44 |
| E1-10 + E5-20 | 37.63 | 56.63 | 36.17 | 17/47 |
| E1-20 + E5-10 | 28.90 | 49.40 | 29.27 | 12/41 |
| E1-20 + E5-20 | 37.88 | 55.42 | 32.61 | 15/46 |
| E4-10 + E5-10 | 34.15 | 55.42 | 34.78 | 16/46 |
| E4-10 + E5-20 | 40.21 | 53.01 | 40.91 | 18/44 |
| E4-20 + E5-10 | 36.27 | 53.01 | 34.09 | 15/44 |
| E4-20 + E5-20 | 42.05 | 46.99 | 41.03 | 16/39 |

A combinação E4-20 + E5-20 obteve o maior F1 macro global no cenário A.
Já a combinação E4-10 + E5-20 teve o maior número de acertos entre as
previsões aceitas.

As métricas globais incluem as classes candidatas
sinalizadas como inconclusivas.

As regras de rejeição foram mantidas e as referências
originais foram reproduzidas.

## Conclusão final

Na semente 42, a execução de 20 épocas teve F1 macro de validação maior nos três modelos. No cenário A, E1 e E4 tiveram F1 externo menor e ECE maior. Nas 222 imagens do PlantDoc, o E5 passou de 126 para 130 identificações corretas. Esse contraste descreve execuções individuais em um teste externo previamente analisado.

O cenário A contém 83 imagens e 11 classes de referência. Dois e três acertos líquidos equivalem a 2,41 e 3,61 p.p. de acurácia. A variação de F1 macro depende também da classe em que cada previsão muda. [Tabelas de comparação](../scientific_results/comparacao_10_20_epocas/)

## Encerramento experimental

- 15 modelos dos experimentos principais.
- 3 modelos dos experimentos complementares.
- 18 modelos contando apenas o protocolo principal e este complemento.
- 24 combinações hierárquicas complementares.
- 24 avaliações seletivas complementares.

Nenhum novo treinamento está previsto para a
entrega acadêmica atual.
