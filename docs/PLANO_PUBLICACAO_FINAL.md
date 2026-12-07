# Publicação final do AgroVision AI

A etapa final inclui os módulos R02 e R03, perfis experimentais, jobs Slurm portáveis, testes, avaliadores, consolidador, exportador, documentação e resultados agregados. Os perfis preparados para pesquisa estão documentados separadamente dos experimentos executados. O treinamento e a avaliação científica estão encerrados.

A lista exata para o próximo commit está em [ARQUIVOS_PUBLICACAO.txt](ARQUIVOS_PUBLICACAO.txt). Ela inclui os agregados e figuras em `scientific_results/e4_encerramento_seed42/`. Os checkpoints, datasets, predições individuais, logs brutos, artefatos de transporte e a cópia intermediária da análise R02 ficam fora da publicação. Os resultados históricos e os aplicativos foram preservados.

Na raiz do projeto, confira a importação, os testes e a seleção de arquivos:

```bash
(cd scientific_results/e4_encerramento_seed42 && sha256sum -c SHA256SUMS)
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m unittest discover -s tests -v
git add --dry-run --pathspec-from-file=docs/ARQUIVOS_PUBLICACAO.txt
```

O [guia de reprodução](REPRODUCAO.md) informa as dependências. O [guia de avaliação](AVALIACAO_FINAL_E4.md) registra os controles do protocolo, o caráter exploratório do teste externo e os limites de interpretação da semente única.
