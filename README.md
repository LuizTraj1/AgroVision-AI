# AgroVision AI

## Classificação de doenças foliares e análise de generalização de modelos de aprendizado profundo

**Universidade Federal do Rio Grande do Norte — UFRN**

**Escola de Ciências e Tecnologia — ECT**

**Disciplina:** Aprendizado Profundo — 2026.2

**Professor:** Helton Maia

**Autor:** Luiz Fernando Pereira Trajano

---

## 1. Apresentação

O AgroVision AI é um projeto acadêmico de visão computacional
aplicado à identificação de plantas e à classificação de condições
foliares por meio de redes neurais convolucionais.

O projeto investiga a capacidade de generalização de modelos
treinados em imagens obtidas em condições controladas quando
aplicados a imagens provenientes de ambientes heterogêneos.

Além da investigação experimental, foi desenvolvido um protótipo
de auxílio ao diagnóstico vegetal, composto por interface Web,
aplicativo Android, API de inferência e mecanismos de
explicabilidade visual.

## 2. Pergunta de pesquisa

Até que ponto modelos de aprendizado profundo treinados em imagens
controladas conseguem generalizar para imagens de plantas obtidas
em condições mais próximas das encontradas no mundo real?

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

- 54.305 imagens.
- 38 classes de condições foliares.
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

O cenário A constitui a avaliação principal.
Os cenários B e C são análises complementares,
com maior incerteza de correspondência semântica.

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

Os experimentos E1 a E4 classificam 38 condições foliares.

O E5 identifica 14 grupos vegetais.

Cada configuração foi executada com três sementes:

- 42
- 123
- 2026

Foram treinados 15 modelos ao todo.

### Configuração experimental

- Épocas: 50.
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

Resultados médios de F1-score macro no cenário A:

| Experimento | Interno | Externo | Gap (p.p.) |
|---|---:|---:|---:|
| E1 | 96,46% | 33,64% | 62,82 |
| E2 | 95,07% | 30,55% | 64,52 |
| E3 | 98,06% | 29,27% | 68,79 |
| E4 | 97,73% | 31,97% | 65,76 |

O elevado desempenho interno não foi reproduzido no teste
externo, evidenciando limitações de generalização.

![Gap de generalização](scientific_results/graficos_cientificos/fig02_gap_generalizacao.png)

### 8.2 Identificação vegetal — E5

Resultados médios de três sementes:

| Métrica | PlantVillage | PlantDoc |
|---|---:|---:|
| Acurácia | 99,57% | 57,21% |
| Acurácia Top-3 | 99,95% | 80,93% |
| Precisão macro | 99,42% | 54,21% |
| Recall macro | 99,52% | 49,62% |
| F1-score macro | 99,47% | 47,86% |

Gap médio de F1-score: 51,61 pontos percentuais.

O teste externo possui 13 dos 14 grupos vegetais,
sem representação da laranjeira.

### 8.3 Classificação hierárquica

Foram comparadas três abordagens:

1. Classificação direta das 38 condições foliares.
2. Identificação vegetal automática pelo E5 seguida
   de restrição das classes candidatas.
3. Classificação condicionada ao grupo vegetal verdadeiro
   (referência experimental Oracle).

Resultados de F1-score macro no cenário externo A:

| Experimento | Direto | Hierárquico | Oracle |
|---|---:|---:|---:|
| E1 | 33,64% | 29,16% | 51,98% |
| E2 | 30,55% | 26,55% | 49,02% |
| E3 | 29,27% | 31,01% | 53,56% |
| E4 | 31,97% | 33,71% | 60,82% |

A identificação vegetal correta demonstrou potencial
para melhorar a classificação foliar.

Entretanto, os erros do identificador automático
limitaram os benefícios da abordagem hierárquica.

Os resultados acima consideram todas as classes candidatas,
inclusive aquelas sinalizadas como inconclusivas.

O modo Oracle é uma referência idealizada, não um
resultado de identificação automática.

### 8.4 Avaliação seletiva

No cenário externo A, o E4 hierárquico apresentou:

- Cobertura média: 57,43%.
- Resultados inconclusivos: 42,57%.
- Acurácia entre resultados aceitos: 34,88%.

A rejeição de resultados inconclusivos aumentou a acurácia
entre as previsões aceitas, mas reduziu a cobertura.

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

O treinamento prolongado agravou o erro de
calibração e reduziu o F1 externo dos classificadores
foliares, mas beneficiou a identificação vegetal.

A combinação hierárquica E4-20 + E5-20 atingiu
F1 macro global de 42,05% no cenário externo A.

A investigação é exploratória e não substitui
os resultados principais.

O protocolo original e seu complemento totalizaram 18 modelos.

Documentação completa:
[Experimento de 20 épocas](docs/EXPERIMENTO_20_EPOCAS.md).

### 8.6 Encerramento da otimização do E4

A R02 comparou taxa fixa, aquecimento do classificador e descongelamento progressivo com 10 épocas e semente 42. O controle foi adotado como referência operacional pelo F1 macro de validação. A R03 continuou esse controle até a época 20 e, a partir do mesmo checkpoint, estendeu dois braços até 50 épocas. Ambos herdaram pesos, otimizador, estados aleatórios e histórico. A partir da época 21, um braço manteve as taxas fixas e o outro passou a usar ReduceLROnPlateau monitorando o F1 macro de validação. A avaliação usou os checkpoints escolhidos por essa métrica: época 50 no Controle e 45 no Plateau.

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

O treinamento prolongado melhorou o F1 interno completo, sem melhoria consistente da generalização externa. O ReduceLROnPlateau elevou o F1 externo nos três cenários frente ao Controle 50 e superou o E4 histórico de 10 épocas no cenário B. Os resultados de A e C e os gaps entre domínios mostram que a mudança de domínio persiste. O ECE, calculado em dez intervalos, aumentou nos três cenários externos para ambos os braços de 50 épocas frente ao E4 histórico de 10 épocas.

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
- Comparação dos quatro experimentos foliares.
- Visualização Grad-CAM.
- Informações fitopatológicas de referência.
- Avisos de resultados inconclusivos.
- Exportação de relatórios PDF na interface Web.

Os mapas Grad-CAM representam regiões relevantes para
a classificação da rede neural, não segmentações
ou confirmações de lesões.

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

Os resultados demonstram que modelos com desempenho elevado
em condições controladas podem apresentar dificuldades
significativas em ambientes heterogêneos.

O conhecimento prévio do grupo vegetal pode contribuir
para a classificação de condições foliares. Entretanto,
a identificação automática também está sujeita à mudança
de domínio e pode introduzir novos erros.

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

