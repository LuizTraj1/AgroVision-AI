# Contraste final do E4 até 50 épocas

O contraste integra a investigação exploratória complementar R02/R03 do E4, com uma única semente (42). Os resultados do protocolo principal E1–E5 de 10 épocas reúnem as sementes 42, 123 e 2026.

Os dois braços partiram do último checkpoint da época 20. Nos resultados consolidados, o melhor checkpoint desse prefixo foi o da época 18, com F1 macro de validação 0,9858364462852478 e acurácia 0,9899460673332214. A extensão importa os pesos da época 20 para continuar o treino e guarda separadamente o melhor modelo anterior.

O controle mantém a política de taxa fixa. A intervenção é `--activate-plateau-on-extension`, aceito exclusivamente para um checkpoint R03 concluído na época 20, com taxa fixa e sem estado de scheduler, estendido a 50 épocas. Continuam valendo as verificações de dados, ambiente, configuração e encerramento. O limite de 50 se aplica a este protocolo final. A interface genérica anterior da R03 permanece disponível para reprodução.

O scheduler é criado após restaurar o estado do Adam. A época 21 usa as taxas herdadas. Sua validação é a primeira observação do scheduler, que monitora F1 macro em modo máximo, com limiar zero, fator 0,5, paciência 2 e piso zero, conforme os parâmetros já registrados. A paciência começa nesse segmento e a melhor época de exportação continua sendo selecionada sobre o histórico completo, incluindo o prefixo. O checkpoint inicial do novo diretório contém o estado do scheduler e permite retomada mesmo antes de concluir a época 21. A linhagem em `configuracao.json` e nos checkpoints registra a mudança na época 21.

## Validação da infraestrutura

Com o ambiente compatível ativo, os testes sintéticos são executados com `python -m unittest discover -s tests -v` a partir da raiz do projeto.

## Comandos de reprodução

```bash
mkdir -p logs
ORIGEM=results/otimizacao_e4_r03/e4_controle_ext20_r03/seed_42/ultimo_checkpoint.pth

sbatch jobs/treinar_e4_r03.slurm --base configs/e4/controle.json --epochs 50 --seed 42 \\
  --run-id e4_final_controle50 --extend-from "$ORIGEM"

sbatch jobs/treinar_e4_r03.slurm --base configs/e4/controle.json --epochs 50 --seed 42 \\
  --run-id e4_final_plateau50 --extend-from "$ORIGEM" --activate-plateau-on-extension
```

Se um job atingir o limite Slurm, repita seu comando com `--resume` em lugar de `--extend-from "$ORIGEM"`. Para o braço plateau, troque também `--activate-plateau-on-extension` por `--variant configs/e4_r03/plateau.json`, para reproduzir as opções já registradas sem recriar o scheduler.

## Consolidação

```bash
python -m src.consolidar_e4_r03 --report-id e4_final_50_seed42 \\
  results/otimizacao_e4_r03/e4_final_controle50/seed_42 \\
  results/otimizacao_e4_r03/e4_final_plateau50/seed_42
```

Os segmentos até a época 20 são compartilhados. As diferenças de trajetória atribuíveis à intervenção começam na época 21. A comparação é descritiva para a semente 42 e usa apenas métricas de treino e validação.

| Braço | Melhor época | F1 macro de validação | Acurácia de validação | Gap de F1 treino–validação |
|---|---:|---:|---:|---:|
| Controle 50 | 50 | 98,8540% | 99,0314% | 1,0098 p.p. |
| Plateau 50 | 45 | 98,7550% | 99,0927% | 1,2412 p.p. |

O critério de seleção foi F1 macro de validação. Veja as [curvas publicadas](../scientific_results/e4_encerramento_seed42/curvas_validacao.png) e o [resumo de treinamento](../scientific_results/e4_encerramento_seed42/resumo_treino.csv).
