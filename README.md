# AgroVision AI

## Classificação de doenças foliares e análise de generalização de modelos de aprendizado profundo

**Universidade Federal do Rio Grande do Norte — UFRN**

**Escola de Ciências e Tecnologia — ECT**

**Disciplina:** Aprendizado Profundo — 2026.2

**Professor:** Helton Maia

**Autor:** Luiz Fernando Pereira Trajano

---

## 1. Apresentação

O AgroVision AI é um projeto acadêmico de visão computacional que usa
redes neurais convolucionais para identificar grupos vegetais e
classificar imagens de folhas. A classificação abrange tanto doenças
em plantas quanto folhas saudáveis.

O treinamento e o teste interno usam conjuntos distintos de imagens
do PlantVillage, obtidas principalmente em condições controladas.
Para avaliar a generalização, o estudo compara o desempenho dos modelos
nesse teste com o desempenho no PlantDoc, que reúne imagens capturadas
em ambientes mais variados.

O projeto também inclui um protótipo de auxílio ao diagnóstico vegetal
com interface web, aplicativo Android, API de inferência e mapas
Grad-CAM para visualizar as regiões que influenciam as previsões.

## 2. Pergunta de pesquisa

Até que ponto modelos de aprendizado profundo treinados com imagens
obtidas em condições controladas mantêm seu desempenho ao classificar
imagens de plantas em ambientes mais próximos aos de campo?

## 3. Objetivos

- Avaliar a generalização entre PlantVillage e PlantDoc.
- Comparar estratégias de transferência de aprendizado.
- Investigar os efeitos de Data Augmentation e Fine-tuning.
- Analisar erros, confiança e calibração dos modelos.
- Avaliar a identificação automática de grupos vegetais.
- Comparar abordagens direta e hierárquica de classificação.
- Desenvolver um protótipo demonstrativo de auxílio ao diagnóstico.

## 4. Datasets

### PlantVillage

- 54.305 imagens de folhas.
- 38 classes que combinam o grupo vegetal com uma doença ou com a indicação de folha saudável.
- 14 grupos vegetais.
- Imagens predominantemente obtidas em condições controladas.

Divisão experimental:

| Conjunto | Imagens |
|---|---:|
| Treinamento | 38.005 |
| Validação | 8.156 |
| Teste interno | 8.144 |
| Total | 54.305 |

Fonte:
https://github.com/spMohanty/PlantVillage-Dataset

### PlantDoc

- 2.342 imagens no conjunto original de treinamento.
- 236 imagens no conjunto original de teste.
- 222 imagens de teste após auditoria de duplicatas.
- 27 classes originais presentes no teste após auditoria.

O PlantDoc foi utilizado para avaliação externa,
sem participar do treinamento dos modelos E1 a E5.

Fonte:
https://github.com/pratikkayal/PlantDoc-Dataset

Os datasets não são redistribuídos neste repositório.

## 5. Auditoria dos dados

Foram realizadas verificações de:

- Integridade das imagens.
- Duplicatas exatas.
- Similaridades perceptuais.
- Conflitos entre rótulos.
- Correspondência entre classes dos datasets.
- Agrupamento de imagens relacionadas à mesma folha.
- Separação dos conjuntos experimentais.

A avaliação externa foi organizada em três cenários:

| Cenário | Imagens | Característica |
|---|---:|---|
| A | 83 | Correspondências diretas de classes |
| B | 113 | Correspondências ampliadas |
| C | 222 | Conjunto externo após auditoria |

O cenário A é a principal referência para a avaliação externa dos modelos E1–E4.
Os cenários B e C complementam a análise, mas há mais incerteza
na correspondência entre os rótulos dos dois conjuntos de dados.

## 6. Arquitetura e experimentos

Todos os experimentos utilizam a arquitetura EfficientNet-B0
com pesos inicializados a partir do ImageNet.

| Experimento | Data Augmentation | Fine-tuning | Objetivo |
|---|---|---|---|
| E1 | Não | Não | Baseline |
| E2 | Sim | Não | Avaliar aumento de dados |
| E3 | Não | Sim | Avaliar ajuste fino |
| E4 | Sim | Sim | Avaliar combinação das técnicas |
| E5 | Sim | Sim | Identificação vegetal |

### Protocolos experimentais

| Protocolo | Tarefa e duração | Sementes | Como ler os resultados |
|---|---|---|---|
| Principal E1–E5 | E1–E4 classificam imagens de folhas em 38 classes. E5 identifica 14 grupos vegetais. Cada treino tem 10 épocas. | 42, 123 e 2026 | 15 modelos. Média e desvio-padrão amostral por tarefa e configuração. |
| Complemento de 20 épocas | E1, E4 e E5 treinados novamente desde os pesos ImageNet | 42 | Comparação com a execução de 10 épocas da mesma semente. |
| Otimização exploratória do E4 | R02 até 10 épocas, extensão R03 do controle até a época 20 e dois braços contínuos até 50 | 42 | Comparação descritiva. Controle 50 e Plateau 50 compartilham as primeiras 20 épocas. |

As seções 8.1 a 8.4 apresentam o protocolo principal. As seções 8.5 e 8.6 apresentam cada investigação complementar com suas próprias referências.

### Configuração do protocolo principal

- Épocas: 10 no protocolo principal; 20 e 50 nos experimentos complementares.
- Batch size: 32.
- Resolução de entrada: 224 x 224 pixels.
- Otimizador: Adam.
- Função de perda: CrossEntropyLoss.
- Taxa de aprendizado do classificador: 0,001.
- Taxa de aprendizado das camadas descongeladas: 0,0001.
- Seleção de checkpoint pelo F1-score macro de validação.

## 7. Ambiente computacional

Os experimentos foram executados utilizando a infraestrutura
do Núcleo de Processamento de Alto Desempenho da UFRN (NPAD).

- Python 3.11.4
- PyTorch 2.0.1
- Torchvision 0.15.2
- CUDA 11.7
- GPUs NVIDIA Tesla V100
- Gerenciamento de tarefas com Slurm

## 8. Resultados científicos

### 8.1 Generalização dos modelos E1 a E4

F1 macro da classificação direta, em porcentagem. Cada célula mostra a média ± o desvio-padrão amostral (DP) das sementes 42, 123 e 2026.

| Modelo | Interno completo (8.144 imagens, 38 classes) | Interno A (1.995 imagens, 11 classes) | Externo A (83 imagens, 11 classes) | Gap A pareado (p.p.) |
|---|---:|---:|---:|---:|
| E1 | 97,2277 ± 0,0735 | 96,4635 ± 0,2107 | 33,6391 ± 2,1616 | 62,8244 ± 2,1831 |
| E2 | 95,9725 ± 0,0825 | 95,0710 ± 0,4832 | 30,5539 ± 3,4942 | 64,5171 ± 3,2234 |
| E3 | 98,6254 ± 0,0447 | 98,0611 ± 0,2029 | 29,2682 ± 5,6794 | 68,7929 ± 5,8480 |
| E4 | 98,1279 ± 0,2794 | 97,7298 ± 0,2954 | 31,9669 ± 4,0536 | 65,7629 ± 4,0135 |

O gap A é a diferença entre o F1 interno A e o externo A na mesma semente, resumida sobre as três diferenças. Os quatro modelos obtiveram F1 menor no PlantDoc. [Métricas individuais](scientific_results/metricas_avaliacao/metricas_individuais.csv) · [Gaps por semente](scientific_results/metricas_avaliacao/gaps_generalizacao_individuais.csv)

**Como ler as diferenças externas.** As três sementes avaliam as mesmas 83 imagens. Uma classificação correta a mais vale 100/83 ≈ 1,20 ponto percentual de acurácia. Uma diferença de 2 a 4 p.p. corresponde a cerca de dois ou três acertos líquidos (2,41 ou 3,61 p.p.). No F1 macro, cada classe tem o mesmo peso e o efeito de uma imagem depende de quais classes ganham ou perdem acertos e falsos positivos. Não há conversão fixa de F1 em imagens. O DP mede a variabilidade entre treinamentos no teste fixo. Não é um intervalo de confiança. As diferenças entre modelos são descritivas.

![F1 macro nos subconjuntos interno A e externo A, com barras de um desvio-padrão amostral](scientific_results/graficos_cientificos/fig02_gap_generalizacao.png)

### 8.2 Identificação vegetal — E5

O E5 identifica o grupo vegetal. O teste interno contém os 14 grupos e o teste externo contém 13, com ausência da laranjeira. As métricas macro usam os grupos representados em cada teste.

| Métrica (%) · média ± DP, 10 épocas | PlantVillage (8.144 imagens) | PlantDoc completo (222 imagens) |
|---|---:|---:|
| Acurácia | 99,5702 ± 0,0535 | 57,2072 ± 2,0642 |
| Acurácia top-3 | 99,9509 ± 0,0325 | 80,9309 ± 0,9377 |
| Precisão macro | 99,4215 ± 0,0989 | 54,2141 ± 2,0957 |
| Recall macro | 99,5227 ± 0,0682 | 49,6200 ± 0,3346 |
| F1 macro | 99,4690 ± 0,0751 | 47,8620 ± 1,1750 |

O gap de F1 macro foi de 51,6070 ± 1,2424 p.p. [Avaliações E5 por semente](scientific_results/avaliacao_identificacao_vegetal/)

### 8.3 Classificação hierárquica

Foram comparadas três abordagens:

1. Na classificação direta, o modelo escolhe entre as 38 classes.
2. Na classificação hierárquica, o modelo escolhe apenas entre as classes
   do grupo vegetal identificado pelo E5.
3. Na referência experimental Oracle, a escolha se limita às classes
   do grupo vegetal verdadeiro.

F1 macro global no cenário externo A original (83 imagens, 11 classes), em porcentagem (média ± DP das três sementes, 10 épocas).

| Modelo | Direto | Hierárquico | Oracle |
|---|---:|---:|---:|
| E1 | 33,6391 ± 2,1616 | 29,1551 ± 2,0831 | 51,9767 ± 2,4736 |
| E2 | 30,5539 ± 3,4942 | 26,5492 ± 2,4032 | 49,0189 ± 2,1088 |
| E3 | 29,2682 ± 5,6794 | 31,0090 ± 3,2789 | 53,5613 ± 4,0415 |
| E4 | 31,9669 ± 4,0536 | 33,7052 ± 2,7265 | 60,8166 ± 3,3601 |

O F1 global inclui a classe candidata mesmo nas respostas sinalizadas como inconclusivas. A auditoria reproduziu a acurácia e o F1 macro das **36 avaliações originais** (4 modelos × 3 sementes × 3 modos).

#### Cenário A sem grupos unitários

Em **6 das 83 imagens (7,2289%)**, todas de abóbora, o Oracle acertava automaticamente. O PlantVillage oferece uma única condição para esse grupo. A exclusão das mesmas seis imagens nos três modos deixou **77 imagens e 10 classes de referência**, sem acertos automáticos no Oracle.

F1 macro filtrado e ganho pareado do Oracle sobre o direto, com média ± DP amostral das sementes 42, 123 e 2026. O ganho foi calculado em cada semente antes da agregação.

| Modelo | Direto (%) | Hierárquico (%) | Oracle (%) | Oracle − direto (p.p.) |
|---|---:|---:|---:|---:|
| E1 | 32,4679 ± 2,4046 | 27,3523 ± 1,7214 | 47,1744 ± 2,7209 | +14,7065 ± 4,9516 |
| E2 | 27,6707 ± 3,7562 | 24,4468 ± 2,5125 | 43,9208 ± 2,3197 | +16,2500 ± 2,9129 |
| E3 | 26,5612 ± 7,4916 | 29,2540 ± 3,3196 | 48,9174 ± 4,4457 | +22,3562 ± 8,9461 |
| E4 | 29,1588 ± 3,0862 | 32,3705 ± 2,5319 | 56,8983 ± 3,6961 | +27,7395 ± 2,0354 |

![F1 macro de E1 a E4 nos três modos antes e depois da exclusão das seis imagens de abóbora. As barras mostram ±1 DP amostral.](scientific_results/revisao_cientifica/fig08_oracle_A_dp.svg)

O ganho do Oracle permaneceu positivo nos quatro modelos. O Oracle recebe o grupo verdadeiro, um cenário idealizado. As diferenças observadas não demonstram superioridade estatística nem garantem o mesmo ganho com a identificação automática pelo E5.

A exclusão muda a composição de 11 para 10 classes e pode alterar os falsos positivos das classes retidas. Como cada classe tem o mesmo peso, a variação do F1 macro não é diretamente decomponível pelo número de imagens excluídas. Os 7,2289% representam a fração de imagens com acerto automático.

[Auditoria e método](docs/AUDITORIA_ORACLE_A.md) · [Médias e DP](scientific_results/auditoria_oracle_A/medias_dp.csv) · [Ganhos pareados](scientific_results/auditoria_oracle_A/ganhos_oracle_direto_medias_dp.csv)

### 8.4 Avaliação seletiva

No cenário externo A original, com 83 imagens, o E4 hierárquico apresentou os seguintes resultados.

- Cobertura média: 57,43%.
- Resultados inconclusivos: 42,57%.
- Acurácia entre resultados aceitos: 34,88%.

Nas três sementes, a acurácia hierárquica global média do E4 foi de 29,32%. A acurácia seletiva de 34,88% descreve apenas as respostas aceitas.

Esses resultados não demonstram segurança suficiente
para utilização como diagnóstico agronômico autônomo.

### 8.5 Experimento complementar — 20 épocas

Foram realizados três treinamentos adicionais,
utilizando E1, E4 e E5 com a semente 42.

| Modelo | F1 externo 10 épocas | F1 externo 20 épocas |
|---|---:|---:|
| E1 | 32,98% | 29,96% |
| E4 | 36,44% | 34,03% |
| E5 | 47,72% | 50,69% |

E1 e E4 foram comparados no cenário externo A.
E5 foi avaliado no conjunto externo completo.

Nesta semente, E1 e E4 tiveram ECE maior e F1 macro menor no cenário A com 20 épocas. No E5, o F1 macro externo passou de 47,72% para 50,69% nas 222 imagens.

A combinação hierárquica E4-20 + E5-20 atingiu
F1 macro global de 42,05% no cenário externo A.

A investigação é exploratória e não substitui
os resultados principais.

O protocolo original e seu complemento totalizaram 18 modelos.

Documentação completa:
[Experimento de 20 épocas](docs/EXPERIMENTO_20_EPOCAS.md).

### 8.6 Investigação exploratória do E4 — R02/R03 e 50 épocas (semente 42)

A R02 comparou taxa fixa, aquecimento do classificador e descongelamento progressivo com 10 épocas e semente 42. O controle foi adotado como referência operacional pelo F1 macro de validação. A R03 continuou esse controle até a época 20 e, a partir do mesmo checkpoint, estendeu dois braços até 50 épocas. Ambos herdaram pesos, otimizador, estados aleatórios e histórico. A partir da época 21, um braço manteve as taxas fixas e o outro passou a usar ReduceLROnPlateau monitorando o F1 macro de validação. A avaliação usou os checkpoints escolhidos por essa métrica: época 50 no Controle e 45 no Plateau.

Todas as células das duas tabelas a seguir correspondem à semente 42, inclusive as referências históricas.

| Modelo | F1 interno completo | F1 externo A | F1 externo B | F1 externo C |
|---|---:|---:|---:|---:|
| E4 histórico 10 | 98,4421% | 36,4432% | 31,6037% | 30,7967% |
| E4 histórico 20 | 98,3152% | 34,0252% | 30,6449% | 30,3193% |
| Controle 50 | 98,9459% | 34,1963% | 29,6522% | 28,9790% |
| Plateau 50 | 99,0040% | 36,0813% | 36,5059% | 29,8846% |

| Modelo | ECE externo A | ECE externo B | ECE externo C |
|---|---:|---:|---:|
| E4 histórico 10 | 48,2131% | 48,5450% | 44,8898% |
| E4 histórico 20 | 52,1469% | 53,1064% | 51,9080% |
| Controle 50 | 60,0485% | 61,6136% | 60,1833% |
| Plateau 50 | 55,8988% | 53,3330% | 58,2342% |

No teste interno completo, o Plateau 50 teve **99,25% de acurácia** (8.083 acertos em 8.144 imagens) e **99,0040% de F1 macro**, com o checkpoint da época 45 e a semente 42. No cenário A dessa semente, o F1 macro foi de 36,0813% no Plateau 50, 34,1963% no Controle 50 e 36,4432% no E4 histórico de 10 épocas. O ECE foi maior nos dois braços de 50 épocas do que na referência de 10 épocas nos três cenários externos. [CSV da avaliação final](scientific_results/e4_encerramento_seed42/metricas.csv)

A otimização final utilizou somente a semente 42. A avaliação externa é exploratória, usa um teste já analisado e reúne cenários sobrepostos. O Controle 50 foi selecionado provisoriamente pelo F1 macro de validação. Os modelos dos aplicativos permanecem inalterados.

![Comparação de generalização e calibração no PlantDoc](scientific_results/e4_encerramento_seed42/generalizacao_calibracao.png)

[Protocolo final](docs/E4_FINAL_50_EPOCAS.md) · [Avaliação final](docs/AVALIACAO_FINAL_E4.md) · [Tabelas e gráficos](scientific_results/e4_encerramento_seed42/) · [Reprodução](docs/REPRODUCAO.md)

## 9. Aplicação AgroVision AI

O protótipo oferece:

- Interface Web desenvolvida com Streamlit.
- Aplicativo Android desenvolvido com Flutter.
- API de inferência desenvolvida com FastAPI.
- Classificação direta.
- Seleção manual da planta.
- Identificação automática pelo E5.
- Comparação das previsões dos quatro classificadores.
- Visualização Grad-CAM.
- Informações fitopatológicas de referência.
- Avisos de resultados inconclusivos.
- Exportação de relatórios PDF na interface Web.

Os mapas Grad-CAM destacam as regiões da imagem que influenciam
a classificação. Eles não delimitam nem confirmam lesões.

## 10. Estrutura do projeto

    AgroVision-AI/
    ├── app/                 # Interface Web e API
    ├── mobile/              # Aplicativo Flutter para Android
    ├── src/                 # Pipeline experimental
    ├── configs/             # Configurações R02 e R03
    ├── jobs/                # Scripts Slurm
    ├── tests/               # Testes automatizados
    ├── slurm/               # Scripts de avaliação
    ├── knowledge/           # Base de conhecimento
    ├── scientific_results/  # Métricas e gráficos
    └── README.md

Os datasets, checkpoints e resultados experimentais
completos permanecem separados do código-fonte.

As instruções estão no [guia de reprodução](docs/REPRODUCAO.md).

## 11. Limitações

- Mudança de domínio entre os datasets.
- Número reduzido de imagens no teste externo.
- Desequilíbrio entre classes.
- Incerteza na correspondência de alguns rótulos.
- Agrupamento incompleto de imagens da mesma folha.
- Propagação de erros da identificação vegetal.
- Pontuações elevadas em classificações incorretas.
- Grupos vegetais representados por apenas uma condição.
- Ausência de validação fitopatológica especializada.
- Ausência de validação clínica ou agronômica em campo.

O AgroVision AI é um protótipo acadêmico experimental.
Não substitui a avaliação de profissionais especializados
e não deve fundamentar isoladamente decisões de tratamento.

## 12. Conclusão

Os modelos tiveram desempenho elevado em condições controladas,
mas o F1 macro caiu no conjunto externo avaliado.

Conhecer o grupo vegetal pode ajudar o modelo a classificar as imagens
de folhas. A identificação automática do grupo também está sujeita
à mudança de domínio e pode introduzir erros na classificação.

A generalização, a calibração e a qualidade dos dados
são aspectos fundamentais para o desenvolvimento de
sistemas confiáveis de inteligência artificial aplicada
à agricultura.

## 13. Referências

MOHANTY, S. P.; HUGHES, D. P.; SALATHÉ, M.
Using Deep Learning for Image-Based Plant Disease Detection.
Frontiers in Plant Science, 2016.
https://doi.org/10.3389/fpls.2016.01419

SINGH, D. et al.
PlantDoc: A Dataset for Visual Plant Disease Detection.
CoDS-COMAD, 2020.
https://arxiv.org/abs/1911.10317

TAN, M.; LE, Q.
EfficientNet: Rethinking Model Scaling for Convolutional
Neural Networks. ICML, 2019.
https://proceedings.mlr.press/v97/tan19a.html

SELVARAJU, R. R. et al.
Grad-CAM: Visual Explanations from Deep Networks
via Gradient-Based Localization. ICCV, 2017.
https://arxiv.org/abs/1610.02391

## 14. Agradecimentos

Universidade Federal do Rio Grande do Norte (UFRN),
Escola de Ciências e Tecnologia (ECT) e Núcleo de
Processamento de Alto Desempenho (NPAD),
pela infraestrutura e pelo suporte acadêmico.

