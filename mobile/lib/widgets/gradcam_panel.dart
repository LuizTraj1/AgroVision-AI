import 'dart:convert';

import 'package:flutter/material.dart';

import '../services/api_service.dart';

class GradcamPanel extends StatefulWidget {
  final AgroVisionApi api;
  final String caminhoImagem;
  final String experimento;
  final int semente;
  final String classeOriginal;

  const GradcamPanel({
    super.key,
    required this.api,
    required this.caminhoImagem,
    required this.experimento,
    required this.semente,
    required this.classeOriginal,
  });

  @override
  State<GradcamPanel> createState() => _GradcamPanelState();
}

class _GradcamPanelState extends State<GradcamPanel> {
  bool _carregando = false;
  bool _comparar = false;

  String? _erro;
  Map<String, dynamic>? _resultado;

  // ===================================================
  // SOLICITAR GRAD-CAM
  // ===================================================

  Future<void> gerar() async {
    if (_carregando) return;

    setState(() {
      _carregando = true;
      _erro = null;
      _resultado = null;
    });

    try {
      final resultado = await widget.api.gerarGradcam(
        caminhoImagem: widget.caminhoImagem,
        experimento: widget.experimento,
        semente: widget.semente,
        classeOriginal: widget.classeOriginal,
      );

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
  // EXIBIR IMAGEM BASE64
  // ===================================================

  Widget painelImagem(String titulo, dynamic conteudo) {
    if (conteudo is! String || conteudo.isEmpty) {
      return const SizedBox.shrink();
    }

    try {
      final bytes = base64Decode(conteudo);

      return Column(
        children: [
          const SizedBox(height: 12),

          Text(
            titulo,
            textAlign: TextAlign.center,
            style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13),
          ),

          const SizedBox(height: 8),

          ClipRRect(
            borderRadius: BorderRadius.circular(12),
            child: AspectRatio(
              aspectRatio: 1,
              child: Image.memory(
                bytes,
                fit: BoxFit.contain,
                errorBuilder: (context, error, stack) {
                  return const Center(child: Text('Imagem inválida'));
                },
              ),
            ),
          ),
        ],
      );
    } catch (_) {
      return const Text('Não foi possível decodificar a imagem.');
    }
  }

  // ===================================================
  // LEGENDA DAS CORES
  // ===================================================

  Widget legenda() {
    return Column(
      children: [
        Container(
          height: 14,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(6),
            gradient: const LinearGradient(
              colors: [
                Color(0xFF000080),
                Colors.blue,
                Colors.cyan,
                Colors.green,
                Colors.yellow,
                Colors.orange,
                Colors.red,
                Color(0xFF800000),
              ],
            ),
          ),
        ),

        const SizedBox(height: 6),

        const Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text('Menor ativação', style: TextStyle(fontSize: 11)),
            Text('Maior ativação', style: TextStyle(fontSize: 11)),
          ],
        ),
      ],
    );
  }

  // ===================================================
  // RESULTADO GRAD-CAM
  // ===================================================

  Widget exibirResultado() {
    final dados = _resultado!;

    final imagens = dados['imagens'] as Map<String, dynamic>? ?? {};

    final mapaValido = dados['mapa_valido'] == true;

    final paineis = [
      painelImagem('Entrada da rede', imagens['recorte']),
      painelImagem('Mapa de calor', imagens['mapa_calor']),
      painelImagem('Sobreposição', imagens['sobreposicao']),
    ];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: 20),

        Text(
          '${dados['arquitetura']} · '
          '${dados['experimento']} · '
          'Seed ${dados['semente']}',
        ),

        const SizedBox(height: 6),

        Text(
          'Resolução das ativações: '
          '${(dados['formato_ativacoes'] as List? ?? []).join(' × ')}',
        ),

        const SizedBox(height: 6),

        const Text('Visualização: 224 × 224 pixels'),

        if (!mapaValido) ...[
          const SizedBox(height: 16),

          Text(
            '${dados['aviso_mapa'] ?? 'Mapa sem contraste espacial.'}',
            style: const TextStyle(color: Colors.amber),
          ),

          paineis.first,
        ] else ...[
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text('Comparação lado a lado'),
            value: _comparar,
            onChanged: (valor) {
              setState(() {
                _comparar = valor;
              });
            },
          ),

          if (_comparar)
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                for (final painel in paineis)
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.all(3),
                      child: painel,
                    ),
                  ),
              ],
            )
          else
            ...paineis,

          const SizedBox(height: 20),

          legenda(),
        ],

        const SizedBox(height: 20),

        const Text(
          'Interpretação',
          style: TextStyle(
            fontWeight: FontWeight.bold,
            fontSize: 17,
            color: Color(0xFF8ED9A5),
          ),
        ),

        const SizedBox(height: 8),

        Text('${dados['interpretacao']}'),

        const SizedBox(height: 16),

        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: const Color(0xFF302B19),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Text(
            '${dados['aviso_cientifico']}',
            style: const TextStyle(color: Color(0xFFE8D69B), fontSize: 12),
          ),
        ),
      ],
    );
  }

  // ===================================================
  // INTERFACE PRINCIPAL
  // ===================================================

  @override
  Widget build(BuildContext context) {
    return Card(
      color: const Color(0xFF193426),
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Icon(
              Icons.visibility_outlined,
              color: Color(0xFF8ED9A5),
              size: 40,
            ),

            const SizedBox(height: 12),

            const Text(
              'Explicabilidade da IA',
              style: TextStyle(fontSize: 21, fontWeight: FontWeight.bold),
              textAlign: TextAlign.center,
            ),

            const SizedBox(height: 8),

            const Text(
              'Grad-CAM',
              textAlign: TextAlign.center,
              style: TextStyle(color: Color(0xFF8ED9A5)),
            ),

            const SizedBox(height: 12),

            const Text(
              'Visualize as regiões da imagem que '
              'mais contribuíram para a classificação.',
              textAlign: TextAlign.center,
            ),

            const SizedBox(height: 18),

            SizedBox(
              height: 52,
              child: FilledButton.icon(
                onPressed: _carregando ? null : gerar,

                icon: _carregando
                    ? const SizedBox(
                        width: 20,
                        height: 20,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.layers),

                label: Text(_carregando ? 'Gerando mapa...' : 'Gerar Grad-CAM'),
              ),
            ),

            if (_erro != null)
              Padding(
                padding: const EdgeInsets.only(top: 16),
                child: Text(
                  _erro!,
                  style: const TextStyle(color: Colors.redAccent),
                ),
              ),

            if (_resultado != null) exibirResultado(),
          ],
        ),
      ),
    );
  }
}
