# Modelos treinados — AgroVision AI

## Arquitetura

EfficientNet-B0 com transferência de aprendizado
a partir de pesos do ImageNet.

## Inventário

| Experimento | Configuração | Classes | Modelos |
|---|---|---:|---:|
| E1 | Baseline | 38 | 3 |
| E2 | Data Augmentation | 38 | 3 |
| E3 | Fine-tuning | 38 | 3 |
| E4 | Augmentation + Fine-tuning | 38 | 3 |
| E5 | Identificação vegetal | 14 | 3 |
| Total | | | 15 |

Sementes utilizadas: 42, 123 e 2026.

## Localização original

Os checkpoints estão organizados em:

    results/experimentos/
    ├── baseline/
    ├── augmentation/
    ├── finetuning/
    ├── augmentation_finetuning/
    └── identificacao_vegetal/

Cada experimento possui subdiretórios:

    seed_42/
    seed_123/
    seed_2026/

Cada execução possui seu checkpoint:

    melhor_modelo.pth

As configurações e os metadados originais devem
ser preservados juntamente com os checkpoints.

## Disponibilização

Os pesos treinados não estão incluídos inicialmente
no repositório Git.

Sua eventual distribuição depende da revisão das
condições de uso dos materiais utilizados.

A execução da aplicação exige acesso aos checkpoints
e respectivos arquivos de configuração.

Carregue somente checkpoints de origem confiável.

## Limitações

Os modelos foram desenvolvidos para fins acadêmicos.

O desempenho observado no PlantVillage não representa
necessariamente o desempenho em condições reais.

Nenhum modelo deve ser utilizado isoladamente para
confirmar doenças ou recomendar tratamentos.
