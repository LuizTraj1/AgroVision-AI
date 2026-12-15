# Treinamento recuperável do E4

A R02 integra a investigação exploratória complementar do E4, conduzida na semente 42. As três execuções de 10 épocas da R02 correspondem a três configurações nessa mesma semente. O protocolo principal E1–E5 avaliou cada configuração nas sementes 42, 123 e 2026.

O treinador reutiliza o loader, as transformações e a ordem de classes do E4 original. Usa EfficientNet-B0 com pesos ImageNet, saída de 38 classes e seleção pelo maior F1 macro da validação PlantVillage. Empates preservam a primeira época. O laço usa apenas treino e validação. O loader histórico monta o objeto do teste interno para validar a divisão, mas o treinador não o itera. O PlantDoc permanece reservado para a avaliação final.

## Primeiros contrastes

| Configuração | Épocas 1–2 | Épocas 3–4 | Épocas 5–10 |
|---|---|---|---|
| `configs/e4/controle.json` | Classificador + blocos 7 e 8 | Classificador + blocos 7 e 8 | Classificador + blocos 7 e 8 |
| `configs/e4/aquecimento.json` | Classificador | Classificador + blocos 7 e 8 | Classificador + blocos 7 e 8 |
| `configs/e4/progressivo.json` | Classificador | Classificador + bloco 8 | Classificador + blocos 7 e 8 |

Primeiro compare o controle com o E4 histórico na semente 42. Depois compare aquecimento com controle e progressivo com aquecimento. Os três JSONs diferem apenas no calendário. Confirme o contraste com as sementes 123 e 2026 antes de avaliar os candidatos no teste. As configurações mantêm batch 32, Adam, weight decay zero, dropout 0,2, CrossEntropyLoss sem suavização, taxa do classificador 0,001 e taxa do backbone 0,0001. Scheduler e Early Stopping ficam desativados nos três braços.

**Diferença de execução em relação ao histórico.** O E4 original mantém os workers do loader ativos entre épocas. Aqui eles são recriados para que a semente e a amostragem possam ser restauradas de forma verificável em fronteiras de época. Isso pode mudar a ordem de amostragem e a trajetória das transformações em relação à execução histórica. O controle reproduz os hiperparâmetros e a política de treino e deve ser usado como referência das ablações no novo treinador. A equivalência numérica com a trajetória histórica não foi validada.

## Parâmetros

Execute a partir da raiz com `python -m src.treinar_e4_otimizado --help`. Argumentos explícitos sobrescrevem o JSON.

| Argumentos | Efeito |
|---|---|
| `--config`, `--run-id`, `--resume` | JSON, identificador exclusivo e retomada da mesma execução |
| `--epochs`, `--seed`, `--batch-size`, `--workers`, `--device` | Orçamento de 1 a 100 épocas, semente, batch, processos do loader e dispositivo `cuda` ou `cpu` |
| `--head-lr`, `--backbone-lr`, `--unfreeze` | Taxas iniciais e calendário. Por exemplo, `--unfreeze '3:8;5:7'` abre o bloco 8 na época 3 e adiciona o 7 na época 5. Uma string vazia treina apenas o classificador. |
| `--optimizer Adam\|AdamW`, `--weight-decay` | Algoritmo e decay aplicado aos parâmetros com gradiente |
| `--dropout`, `--label-smoothing` | Dropout da cabeça e suavização dos rótulos na perda de treino. A perda de validação utiliza os rótulos originais. |
| `--scheduler` / `--no-scheduler`, `--lr-patience`, `--lr-factor`, `--min-lr` | ReduceLROnPlateau em modo máximo, acionado pelo F1 de validação ao fim de cada época |
| `--early-stopping` / `--no-early-stopping`, `--early-patience`, `--early-min-delta` | Para após a quantidade configurada de épocas consecutivas sem melhora acima do delta, a partir do último descongelamento. A seleção do melhor checkpoint continua pelo maior F1 observado, independentemente do delta. |

Os blocos congelados têm gradientes desativados e ficam em modo de avaliação, inclusive BatchNorm. O grupo do backbone contém desde o início os parâmetros que poderão ser abertos. Cada bloco começa a receber atualizações ao ser liberado e usa a taxa vigente do grupo. Isso preserva os momentos do otimizador e mantém o scheduler com grupos estáveis. O CSV guarda as taxas usadas em cada época.

## Integridade, retomada e avaliação

- O SHA-256 do manifesto de 38 classes é conferido com o valor de [proveniência](DATASETS.md) antes de importar a pilha de treino. A divisão e os índices são validados pelo loader histórico. O treinador calcula também uma impressão SHA-256 dos conteúdos de treino e validação na ordem do manifesto e a verifica na retomada. Esse registro detecta alterações entre sessões. A cópia local não traz hashes históricos por imagem para atestar que os pixels coincidem com os usados anteriormente.
- Cada execução cria `results/otimizacao_e4/<run-id>/seed_<semente>/` com exclusão de colisões. `ultimo_checkpoint.pth` é a fonte de retomada e guarda pesos, otimizador, scheduler, Early Stopping, RNGs, época, histórico e melhor modelo. Os RNGs incluem Python, NumPy, PyTorch, CUDA e ambos os loaders. O bloqueio impede dois escritores simultâneos. A escrita atômica preserva a última época confirmada em caso de interrupção. O CSV e o melhor modelo são reconciliados na retomada. Se houver interrupção antes do primeiro checkpoint, inicie uma execução com novo identificador.
- Na retomada, repita os mesmos argumentos e acrescente `--resume`. Mantenha as versões, dispositivo, threads e dados. Retome apenas arquivos próprios e confiáveis. A retomada recomeça na época seguinte à última confirmada. `configuracao.json`, `metricas.csv` e `resumo.json` registram o protocolo e os resultados.
- `melhor_modelo.pth` usa as chaves de pesos, classes, configuração e validação esperadas pelos consumidores históricos. A arquitetura e as dimensões são compatíveis com o carregamento de pesos. O avaliador e a aplicação históricos procuram checkpoints em caminhos fixos de `results/experimentos/`; portanto, eles não descobrem este diretório experimental. Use o avaliador parametrizável abaixo para gravar em uma área experimental separada.

## Avaliação parametrizável

Para reproduzir predições sobre a validação já usada na seleção do checkpoint:

```bash
python -m src.avaliar_e4_otimizado \
  --checkpoint results/otimizacao_e4/e4_controle_r01/seed_42/melhor_modelo.pth \
  --eval-id e4_controle_r01_seed42_val --split val
```

O avaliador carrega pesos com validação estrita da arquitetura e da ordem das classes. Verifica a configuração e o hash histórico do manifesto antes da inferência. Com `--split val` ou `--split test`, usa a partição PlantVillage correspondente. Um recorte identificado por `--manifest` exige `--manifest-sha256` e preserva caminhos e rótulos da partição histórica quando é interno. O teste PlantDoc exige seleção explícita de `--split external_test` e o manifesto versionado com hash conhecido. Reserve ambos os testes para avaliar configurações congeladas. Use checkpoints de origem confiável.

Os CSVs preservam o esquema de predições histórico e são gravados com metadados em `results/avaliacoes_e4_otimizado/<eval-id>/`. Os consolidadores históricos, que procuram diretórios fixos e esperam grupos completos de experimentos, continuam independentes.

## Revisão de compatibilidade

O controle mantém os hiperparâmetros históricos. O teste de configuração verifica valores e calendário explicitamente. O código fixa os pesos iniciais históricos e o dropout de 0,2 do torchvision 0.15.2. A leitura de pesos com `weights_only` existe no PyTorch 2.0.1. A sintaxe é compatível com Python 3.11. O uso de `hashlib.file_digest` requer pelo menos Python 3.11. [Implementação EfficientNet do torchvision 0.15.2](https://github.com/pytorch/vision/blob/v0.15.2/torchvision/models/efficientnet.py) e [serialização do PyTorch 2.0.1](https://github.com/pytorch/pytorch/blob/v2.0.1/torch/serialization.py).

O loader recuperável mantém o sampler original e seu gerador compartilhado com o loader. Ao recriar os workers por época, as sementes dos subprocessos podem ser regeneradas na retomada. O modo de avaliação preserva os buffers BatchNorm dos blocos congelados. Os grupos do otimizador permanecem estáveis. Blocos ainda congelados têm gradiente ausente e só começam a acumular momentos quando liberados.

Na cópia local, nove testes passaram e quatro ficaram pendentes por falta de PyTorch, NumPy e torchvision. Os quatro testam os buffers BatchNorm, a retomada com comparação de pesos e momentos do AdamW, a restauração das transformações aleatórias com dois workers e o carregamento com inferência sintética da EfficientNet. A execução com as bibliotecas históricas e GPU do NPAD ainda precisa ser confirmada. Nenhum teste de modelo usou PlantDoc.

## Reprodução do controle R02

Com o ambiente compatível ativo, a reprodução do controle a partir da raiz do projeto usa a seguinte configuração:

```bash
mkdir -p logs
sbatch jobs/treinar_e4_otimizado.slurm \
  --config configs/e4/controle.json --run-id e4_controle_r02 --seed 42
```

Para retomar uma execução interrompida após a primeira época confirmada, repita os parâmetros e acrescente `--resume`. Os pesos ImageNet devem estar acessíveis ao torchvision. A partição Slurm é escolhida pelo ambiente de execução. A etapa de treino do projeto está encerrada.

Para executar os testes sem os datasets, use `python -m unittest discover -s tests -v` a partir da raiz.
