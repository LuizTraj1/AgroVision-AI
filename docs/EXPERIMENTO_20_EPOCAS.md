# Experimento complementar: 10 versus 20 épocas

## Objetivo

Investigar se o prolongamento do treinamento melhora
o desempenho interno e a generalização externa dos
modelos AgroVision AI.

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

## Conclusão preliminar

O aumento do número de épocas produziu pequenas
melhorias no F1 macro de validação dos três modelos.

A melhoria na generalização externa ainda precisa
ser investigada.

Este experimento é complementar e exploratório,
utilizando uma única semente e um conjunto externo
previamente analisado.

Não substitui os resultados principais obtidos
com três sementes independentes de treinamento.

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

O prolongamento do treinamento produziu melhorias
em todas as métricas externas do identificador vegetal.

A quantidade de identificações corretas aumentou
de 126 para 130 entre as 222 imagens externas.

Entretanto, permanece uma diferença expressiva
entre os desempenhos interno e externo.

Os resultados são exploratórios, limitados à semente 42
e ao conjunto externo previamente analisado.

Job de avaliação: 2318539.
Estado: COMPLETED.

## Avaliação dos classificadores foliares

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
10 intervalos de confiança, conforme a metodologia
experimental original.

| Modelo | Cenário | ECE 10 épocas (%) | ECE 20 épocas (%) |
|---|---|---:|---:|
| E1 | A | 46.8127 | 55.5802 |
| E1 | B | 46.0350 | 54.3079 |
| E1 | C | 45.4897 | 52.6894 |
| E4 | A | 48.2131 | 52.1469 |
| E4 | B | 48.5450 | 53.1064 |
| E4 | C | 44.8898 | 51.9080 |

O treinamento prolongado aumentou o ECE em todos
os cenários avaliados.

A taxa de erro entre previsões com confiança igual
ou superior a 90% aumentou no E1 e diminuiu no E4.

Esses indicadores representam aspectos diferentes
do comportamento de calibração.

## Classificação hierárquica

Foram avaliadas 24 combinações, considerando dois
classificadores foliares, duas durações de treinamento
foliar, duas durações de treinamento do identificador
vegetal e três cenários externos.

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

A utilização do E5 de 20 épocas melhorou o F1
macro de todas as combinações hierárquicas
avaliadas em relação ao respectivo E5 de 10 épocas.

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

A combinação E4-20 + E5-20 apresentou o maior F1
macro global no cenário A.

Entretanto, a combinação E4-10 + E5-20 apresentou
a maior quantidade de previsões corretas aceitas.

As métricas globais incluem as classes candidatas
sinalizadas como inconclusivas.

As regras de rejeição foram mantidas e as referências
originais foram reproduzidas.

## Conclusão final

O aumento do número de épocas produziu pequenas
melhorias na validação interna dos três modelos.

Entretanto, o prolongamento do treinamento dos
classificadores foliares não resolveu a mudança
de domínio, apresentando redução do desempenho
externo e aumento do erro de calibração.

O identificador vegetal apresentou comportamento
distinto, com melhoria no desempenho externo e
benefícios para a classificação hierárquica.

Os resultados evidenciam que o efeito da duração
do treinamento depende da tarefa e da estratégia
de classificação utilizada.

A investigação complementar foi limitada à
semente 42 e ao conjunto externo previamente
analisado.

Não houve validação independente em campo.

Os modelos originais permanecem no aplicativo,
preservando o protocolo experimental principal.

## Encerramento experimental

- 15 modelos dos experimentos principais.
- 3 modelos dos experimentos complementares.
- 18 modelos treinados no total.
- 24 combinações hierárquicas complementares.
- 24 avaliações seletivas complementares.

Nenhum novo treinamento está previsto para a
entrega acadêmica atual.
