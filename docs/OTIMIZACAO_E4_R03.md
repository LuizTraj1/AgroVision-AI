# Segunda fase experimental do E4

A R03 integra a investigação exploratória complementar do E4 na semente 42. A continuação do controle R02 até a época 20 pertence a uma trajetória distinta do complemento histórico E4 de 20 épocas iniciado desde ImageNet.

O controle R02 concluiu 10 épocas com F1 macro de validação de 98,3514% e acurácia de 98,7003%. Aquecimento e progressivo também foram executados com a semente 42. A segunda fase preservou o controle como referência operacional e o estendeu continuamente até 20 épocas. Os dois braços finais partiram desse checkpoint e chegaram a 50 épocas. Entre os perfis abaixo, apenas ReduceLROnPlateau foi aplicado ao contraste final, a partir da época 21. Consulte o [protocolo executado](E4_FINAL_50_EPOCAS.md).

## Hipóteses

| Perfil | Comparador | Hipótese e leitura |
|---|---|---|
| `plateau.json` | Taxa fixa | Reduzir a taxa por fator 0,5 após duas épocas toleradas sem melhora de F1 macro de validação pode refinar a solução após um platô. Verificar se houve redução durante o orçamento e acompanhar F1, loss e taxas por grupo. |
| `cosine.json` | Taxa fixa | Reduzir suavemente a taxa a cada época pode favorecer passos maiores no início e refinamento no fim. O perfil fixa horizonte de 10 épocas e piso zero. Para outro orçamento, pré-definir `--cosine-t-max` e usar o mesmo orçamento total no comparador. |
| `adamw_sem_decay.json` | Adam com decay zero | Controlar o efeito de trocar a implementação do otimizador mantendo decay zero. Diferenças nessa comparação devem ser registradas antes de atribuir qualquer efeito ao decay. |
| `weight_decay.json` | AdamW com decay zero | Adicionar apenas decay desacoplado de 0,01 pode reduzir sobreajuste. Aplicar ambos os perfis AdamW no braço com decay. O decay incide sobre parâmetros com gradiente, incluindo vieses e parâmetros de normalização. |
| `label_smoothing.json` | Entropia cruzada padrão | Suavização de 0,05 pode reduzir excesso de confiança. Acompanhar F1 e loss de validação com rótulos originais. A loss do treino é calculada com a própria função objetivo de cada braço e requer cautela na comparação. |
| `early_stopping.json` | Treino até o mesmo teto | Parar com paciência 4 e delta zero, monitorando desde o último descongelamento, pode economizar computação dentro de uma margem de desempenho pré-fixada. A seleção continua pelo maior F1, preservando a primeira época em caso de empate. |

Os perfis assumem o ponto de partida R02 com Adam, taxas fixas, decay zero e parada desativada. A única combinação prevista nesta rodada é o perfil AdamW junto com decay, comparado com AdamW sem decay. Os parâmetros efetivamente aplicados ficam em `configuracao.json`.

## Retomada e extensão

- `--resume` continua uma execução R03 interrompida no próprio diretório, com os mesmos parâmetros. `--extend-from` cria um novo diretório e importa o último checkpoint de uma execução R02 ou R03 que atingiu seu teto. Forneça apenas checkpoints confiáveis.
- A extensão aumenta somente o limite de épocas, até 100. Ela preserva pesos, momentos do otimizador, taxas correntes, geradores aleatórios, histórico, melhor época e estado do Early Stopping. Preserva também os estados do scheduler, quando presente. A configuração verifica ambiente e hashes dos dados. O novo diretório registra o SHA-256 e a época do checkpoint de origem.
- Uma execução R02 com taxa fixa pode ser estendida com taxa fixa. Uma execução com ReduceLROnPlateau pode continuar com o mesmo mecanismo, preservando melhor métrica, contadores e taxas. A troca de scheduler, otimizador ou outras opções na extensão é rejeitada.
- Em Cosine Annealing, `T_max` é independente do limite da execução e fica fixo desde o início. Uma execução de 10 épocas planejada com horizonte 100 pode ser estendida para 20, 50 ou 100. Uma execução com horizonte 10 precisa de um novo treinamento para estudar outro horizonte. A R03 rejeita mudanças em `T_max` e orçamentos acima dele, evitando o aumento de taxa depois do mínimo.
- Uma execução encerrada pela política de Early Stopping mantém essa decisão. Para estudar outro critério de parada, iniciar outro braço. Os checkpoints de inferência preservam o contrato do avaliador R02 parametrizável. A trajetória contínua e a retomada são comparáveis sob a mesma configuração e ambiente. Equivalência numérica na GPU do NPAD requer verificação nesse ambiente.

## Reprodução

O [protocolo final](E4_FINAL_50_EPOCAS.md) registra os comandos efetivamente usados para continuar o treino. Para retomar uma extensão interrompida, preserve as opções efetivas e use `--resume` na raiz do projeto com o ambiente compatível ativo. O teto do protocolo científico final foi de 50 épocas.

## Consolidação

```bash
python -m src.consolidar_e4_r03 --report-id r03_final_seed42 \\
  results/otimizacao_e4_r03/e4_final_controle50/seed_42 \\
  results/otimizacao_e4_r03/e4_final_plateau50/seed_42
```

O consolidado aceita diretórios completos R02 e R03 informados explicitamente, sem consultar testes. Gera `resumo.csv` com métricas do par treino e validação na melhor época, gap de F1 e acurácia em pontos percentuais e tempo total e do segmento novo, além de `curvas.csv` com métricas por época. O tempo soma duração registrada das épocas, incluindo as herdadas no total. Preparação do ambiente, fila Slurm, hashing e gravação de checkpoints não entram nessa soma. O gap usa métricas do treino calculadas com aumento de dados e modo de treino. Interprete-o como diagnóstico de treino e validação, sem equipará-lo a desempenho em campo. O PNG compara F1, loss de validação, gap e tempo. Use `--sem-graficos` quando matplotlib estiver ausente.

A sintaxe Python 3.11 é verificada separadamente dos testes de execução. A R03 reutiliza os loaders e o formato de exportação R02, e os schedulers usados existem no PyTorch 2.0.1. A retomada sintética exige PyTorch e NumPy. A integração R02 com torchvision e o teste de gráfico exigem também as dependências correspondentes. Nenhuma execução completa foi iniciada nesta fase local.
