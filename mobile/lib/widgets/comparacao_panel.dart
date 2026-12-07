import 'dart:convert';

import 'package:flutter/material.dart';

import '../services/api_service.dart';

class ComparacaoPanel extends StatefulWidget {
  final AgroVisionApi api;
  final String caminhoImagem;
  final int semente;
  final String? plantaSelecionada;
  final String? modoAnalise;
  final String? grupoEsperado;

  const ComparacaoPanel({
    super.key,
    required this.api,
    required this.caminhoImagem,
    required this.semente,
    this.plantaSelecionada,
    this.modoAnalise,
    this.grupoEsperado,
  });

  @override
  State<ComparacaoPanel> createState() => _ComparacaoPanelState();
}

class _ComparacaoPanelState extends State<ComparacaoPanel> {
  static const verdeClaro = Color(0xFF8ED9A5);
  static const fundo = Color(0xFF101B16);
  static const superficie = Color(0xFF193426);

  bool _carregando = false;
  bool _incluirGradcam = true;
  bool _mostrarMapaCalor = false;

  String? _erro;
  Map<String, dynamic>? _resultado;

  // ===================================================
  // SOLICITAR COMPARACAO
  // ===================================================

  Future<void> comparar() async {
    if (_carregando) return;

    setState(() {
      _carregando = true;
      _erro = null;
      _resultado = null;
    });

    try {
      final modo =
          widget.modoAnalise ??
          (widget.plantaSelecionada == null ? 'direto' : 'manual');

      final resultado = await widget.api.compararModelos(
        caminhoImagem: widget.caminhoImagem,
        semente: widget.semente,
        incluirGradcam: _incluirGradcam,
        plantaSelecionada: widget.plantaSelecionada,
        modoAnalise: modo,
      );

      final modelos = resultado['resultados'] as List;

      if (modelos.length != 4 ||
          resultado['modo_analise'] != modo ||
          modelos.any((item) => item['diagnostico']['modo_analise'] != modo)) {
        throw Exception('Comparação incompatível com o modo solicitado.');
      }

      if (modo == 'hierarquico') {
        final grupo = resultado['grupo_planta_identificada'];

        if (grupo == null ||
            grupo != widget.grupoEsperado ||
            modelos.any((item) {
              final d = item['diagnostico'] as Map;
              return d['grupo_planta_identificada'] != grupo ||
                  !d['classe_original'].toString().startsWith("${grupo}___");
            })) {
          throw Exception(
            'A identificação E5 da comparação '
            'diverge do resultado original.',
          );
        }
      }

      if (widget.plantaSelecionada != null) {
        final itens = resultado['resultados'] as List;

        if (itens.length != 4 ||
            resultado['modo_analise'] != 'manual' ||
            itens.any((item) {
              final d = item['diagnostico'] as Map;
              return d['modo_analise'] != 'manual' ||
                  d['grupo_planta_informada'] != widget.plantaSelecionada;
            })) {
          throw Exception('A comparação não respeitou a planta selecionada.');
        }
      }

      if (!mounted) return;

      setState(() {
        _resultado = resultado;
      });
    } catch (erro) {
      if (!mounted) return;

      setState(() {
        _erro = erro.toString();
      });
    } finally {
      if (mounted) {
        setState(() {
          _carregando = false;
        });
      }
    }
  }

  // ===================================================
  // FORMATACAO
  // ===================================================

  String percentual(dynamic valor) {
    if (valor is! num) return 'Indisponível';

    final p = valor.toDouble() * 100;

    if (p > 99.99 && p < 100) return '>99,99%';
    if (p > 0 && p < 0.01) return '<0,01%';

    return '${p.toStringAsFixed(2).replaceAll('.', ',')}%';
  }

  // ===================================================
  // INDICADORES
  // ===================================================

  Widget indicador(String titulo, String valor) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: fundo,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        children: [
          Text(
            valor,
            textAlign: TextAlign.center,
            style: const TextStyle(
              color: verdeClaro,
              fontWeight: FontWeight.bold,
              fontSize: 24,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            titulo,
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 12),
          ),
        ],
      ),
    );
  }

  // ===================================================
  // RESULTADO INDIVIDUAL
  // ===================================================

  Widget resultadoModelo(Map<String, dynamic> item) {
    final d = item['diagnostico'] as Map<String, dynamic>;

    final confianca = (d['confianca'] as num).toDouble();
    final manual = d['modo_analise'] == 'manual';
    final hierarquico = d['modo_analise'] == 'hierarquico';
    final restrito = manual || hierarquico;
    final classeUnica = restrito && d['quantidade_classes_candidatas'] == 1;
    final direta = d['previsao_direta'] as Map?;

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: fundo,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            '${item['experimento']} — ${item['nome']}',
            style: const TextStyle(
              color: verdeClaro,
              fontSize: 16,
              fontWeight: FontWeight.bold,
            ),
          ),

          const SizedBox(height: 12),

          Text(
            classeUnica
                ? 'Diagnóstico indisponível — classe única'
                : '${d['hipotese_principal']}',
            style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 16),
          ),

          const SizedBox(height: 6),

          Text(
            '${manual
                ? "Planta informada"
                : hierarquico
                ? "Planta identificada pelo E5"
                : "Planta provável"}: '
            "${d['planta_nome'] ?? d['cultura']}",
          ),

          if (d['status_analise'] == 'inconclusivo')
            aviso('RESULTADO INCONCLUSIVO — apenas classe candidata.'),

          if (restrito && direta != null)
            Text(
              "Classificação direta: ${direta['planta_nome']} "
              "(${percentual(direta['confianca'])})",
            ),

          if (restrito)
            Text(
              'Pontuação total do grupo vegetal: '
              "${percentual(hierarquico ? d['pontuacao_grupo_diagnostico'] : d['pontuacao_planta_informada'])}",
            ),

          if (classeUnica)
            aviso(
              'A única classe cadastrada é '
              "${d['hipotese_principal']}. "
              'Isso não confirma a condição foliar.',
            ),

          if ((d['nome_cientifico'] ?? '').toString().isNotEmpty)
            Text(
              'Taxonomia de referência: ${d['nome_cientifico']}',
              style: const TextStyle(fontStyle: FontStyle.italic, fontSize: 12),
            ),

          if (d['nomes_alternativos'] is List &&
              (d['nomes_alternativos'] as List).isNotEmpty)
            Text(
              'Também conhecida como: '
              '${(d['nomes_alternativos'] as List).join(', ')}',
              style: const TextStyle(fontSize: 12),
            ),
          Text('Categoria: ${d['categoria'] ?? d['tipo']}'),

          const SizedBox(height: 12),

          Text(
            percentual(confianca),
            style: const TextStyle(
              color: verdeClaro,
              fontWeight: FontWeight.bold,
              fontSize: 24,
            ),
          ),

          const SizedBox(height: 4),

          Text(
            restrito ? 'Pontuação original do modelo' : 'Confiança do modelo',
            style: const TextStyle(fontSize: 11),
          ),

          const SizedBox(height: 8),

          LinearProgressIndicator(
            value: confianca.clamp(0.0, 1.0).toDouble(),
            color: verdeClaro,
          ),

          if ((d['aviso'] ?? '').toString().isNotEmpty)
            aviso(d['aviso'].toString()),
        ],
      ),
    );
  }

  // ===================================================
  // DECODIFICAR IMAGENS
  // ===================================================

  Widget imagemBase64(dynamic conteudo) {
    if (conteudo is! String || conteudo.isEmpty) {
      return const Center(child: Text('Imagem indisponível'));
    }

    try {
      return ClipRRect(
        borderRadius: BorderRadius.circular(10),
        child: AspectRatio(
          aspectRatio: 1,
          child: Image.memory(
            base64Decode(conteudo),
            fit: BoxFit.contain,
            errorBuilder: (context, error, stack) {
              return const Center(child: Text('Imagem inválida'));
            },
          ),
        ),
      );
    } catch (_) {
      return const Text('Erro ao decodificar imagem.');
    }
  }

  // ===================================================
  // GRAD-CAM INDIVIDUAL
  // ===================================================

  Widget mapaModelo(Map<String, dynamic> item) {
    final d = item['diagnostico'] as Map<String, dynamic>;

    final cam = item['gradcam'] as Map<String, dynamic>?;

    final valido = cam?['mapa_valido'] == true;

    final campo = _mostrarMapaCalor ? 'mapa_calor' : 'sobreposicao';

    return Container(
      padding: const EdgeInsets.all(8),
      decoration: BoxDecoration(
        color: fundo,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        children: [
          Text(
            '${item['experimento']}',
            style: const TextStyle(
              color: verdeClaro,
              fontWeight: FontWeight.bold,
              fontSize: 18,
            ),
          ),

          const SizedBox(height: 8),

          if (valido)
            imagemBase64(cam?[campo])
          else
            const AspectRatio(
              aspectRatio: 1,
              child: Center(
                child: Text(
                  'Mapa sem contraste suficiente',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 12),
                ),
              ),
            ),

          const SizedBox(height: 8),

          if (d['status_analise'] == 'inconclusivo')
            aviso('INCONCLUSIVO — mapa da classe candidata.'),

          Text(
            '${d['hipotese_principal']}',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 12),
          ),

          const SizedBox(height: 6),

          Text(
            '${d['planta_nome'] ?? d['cultura']}',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 11),
          ),

          const SizedBox(height: 6),

          Text(
            percentual(d['confianca']),
            style: const TextStyle(
              color: verdeClaro,
              fontWeight: FontWeight.bold,
            ),
          ),
        ],
      ),
    );
  }

  // ===================================================
  // AVISOS CIENTIFICOS
  // ===================================================

  Widget aviso(String mensagem) {
    return Container(
      margin: const EdgeInsets.only(top: 10),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: const Color(0xFF302B19),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Text(
        mensagem,
        style: const TextStyle(color: Color(0xFFE8D69B), fontSize: 12),
      ),
    );
  }

  // ===================================================
  // RESULTADO COMPLETO
  // ===================================================

  Widget exibirResultados() {
    final dados = _resultado!;

    final resultados = (dados['resultados'] as List)
        .cast<Map<String, dynamic>>();

    final resumo = dados['resumo'] as Map<String, dynamic>;

    final concordancia = resumo['concordancia_total'] == true;

    final gradcamIncluido = dados['gradcam_incluido'] == true;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: 24),

        const Text(
          'Resultados dos experimentos',
          style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
        ),

        const SizedBox(height: 12),

        ...resultados.map(resultadoModelo),

        const SizedBox(height: 20),

        const Text(
          'Concordância entre os modelos',
          style: TextStyle(fontSize: 19, fontWeight: FontWeight.bold),
        ),

        const SizedBox(height: 12),

        Row(
          children: [
            Expanded(
              child: indicador(
                'Maior concordância',
                '${resumo['maior_concordancia']}/${dados['total_modelos']}',
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: indicador(
                'Confiança média',
                percentual(resumo['confianca_media']),
              ),
            ),
          ],
        ),

        const SizedBox(height: 10),

        Row(
          children: [
            Expanded(
              child: indicador(
                'Classes distintas',
                '${resumo['classes_distintas']}',
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: indicador(
                'Plantas distintas',
                '${resumo['culturas_distintas']}',
              ),
            ),
          ],
        ),

        aviso(
          concordancia
              ? 'Os quatro modelos apresentaram '
                    'a mesma classificação.'
              : 'Os modelos apresentaram '
                    'classificações divergentes.',
        ),

        if (dados['modo_analise'] == 'hierarquico')
          aviso(
            'Identificação vegetal compartilhada pelo E5: '
            "${dados['planta_identificada']}. "
            'A concordância vegetal não representa '
            'quatro identificações independentes.',
          ),

        if (dados['modo_analise'] == 'manual' ||
            dados['modo_analise'] == 'hierarquico') ...[
          const SizedBox(height: 12),

          indicador(
            'Resultados inconclusivos',
            "${resumo['resultados_inconclusivos']}/${dados['total_modelos']}",
          ),

          const SizedBox(height: 8),

          indicador(
            'Divergências na identificação vegetal',
            "${resumo['divergencias_planta']}/${dados['total_modelos']}",
          ),

          aviso(
            dados['modo_analise'] == 'hierarquico'
                ? 'Os quatro modelos utilizam o grupo vegetal do E5.'
                : 'A concordância vegetal decorre da seleção '
                      'do usuário, não de identificação independente.',
          ),
        ],

        aviso('${dados['aviso_concordancia']}'),

        aviso('${dados['aviso_confianca']}'),

        // =============================================
        // COMPARACAO VISUAL GRAD-CAM
        // =============================================
        if (gradcamIncluido) ...[
          const SizedBox(height: 24),

          const Text(
            'Comparação visual — Grad-CAM',
            style: TextStyle(fontSize: 19, fontWeight: FontWeight.bold),
          ),

          const SizedBox(height: 12),

          const Text('Entrada da rede neural', textAlign: TextAlign.center),

          const SizedBox(height: 8),

          Center(
            child: SizedBox(width: 224, child: imagemBase64(dados['recorte'])),
          ),

          const SizedBox(height: 16),

          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text('Exibir mapas de calor'),
            subtitle: const Text(
              'Desativado: exibir sobreposições',
              style: TextStyle(fontSize: 11),
            ),
            value: _mostrarMapaCalor,
            onChanged: (valor) {
              setState(() {
                _mostrarMapaCalor = valor;
              });
            },
          ),

          for (int i = 0; i < resultados.length; i += 2) ...[
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(child: mapaModelo(resultados[i])),
                const SizedBox(width: 8),
                Expanded(
                  child: i + 1 < resultados.length
                      ? mapaModelo(resultados[i + 1])
                      : const SizedBox.shrink(),
                ),
              ],
            ),

            const SizedBox(height: 8),
          ],

          aviso('${dados['aviso_gradcam']}'),
        ],

        aviso('${dados['aviso_cientifico']}'),
      ],
    );
  }

  // ===================================================
  // INTERFACE PRINCIPAL
  // ===================================================

  @override
  Widget build(BuildContext context) {
    return Card(
      color: superficie,
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Icon(Icons.bar_chart_rounded, size: 42, color: verdeClaro),

            const SizedBox(height: 12),

            const Text(
              'Comparação de experimentos',
              textAlign: TextAlign.center,
              style: TextStyle(fontWeight: FontWeight.bold, fontSize: 21),
            ),

            const SizedBox(height: 8),

            Text(
              'EfficientNet-B0 · Semente ${widget.semente}',
              textAlign: TextAlign.center,
              style: const TextStyle(color: verdeClaro),
            ),

            const SizedBox(height: 12),

            const Text(
              'Compare a mesma fotografia utilizando '
              'os quatro experimentos treinados.',
              textAlign: TextAlign.center,
            ),

            const SizedBox(height: 12),

            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('Incluir mapas Grad-CAM'),
              value: _incluirGradcam,
              onChanged: _carregando
                  ? null
                  : (valor) {
                      setState(() {
                        _incluirGradcam = valor ?? false;
                        _resultado = null;
                        _erro = null;
                      });
                    },
            ),

            const SizedBox(height: 12),

            SizedBox(
              height: 56,
              child: FilledButton.icon(
                onPressed: _carregando ? null : comparar,
                icon: _carregando
                    ? const SizedBox(
                        width: 20,
                        height: 20,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.compare_arrows),
                label: Text(
                  _carregando
                      ? 'Comparando modelos...'
                      : 'Comparar os quatro modelos',
                ),
              ),
            ),

            if (_carregando)
              const Padding(
                padding: EdgeInsets.all(16),
                child: Text(
                  'Processamento sequencial '
                  'dos quatro experimentos no servidor.',
                  textAlign: TextAlign.center,
                ),
              ),

            if (_erro != null)
              Padding(
                padding: const EdgeInsets.all(12),
                child: Text(
                  _erro!,
                  style: const TextStyle(color: Colors.redAccent),
                ),
              ),

            if (_resultado != null) exibirResultados(),
          ],
        ),
      ),
    );
  }
}
