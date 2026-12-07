import 'package:flutter/material.dart';

import '../widgets/comparacao_panel.dart';
import '../widgets/gradcam_panel.dart';
import '../services/api_service.dart';

class DiagnosticoPage extends StatefulWidget {
  final String caminhoImagem;

  const DiagnosticoPage({super.key, required this.caminhoImagem});

  @override
  State<DiagnosticoPage> createState() => _DiagnosticoPageState();
}

class _DiagnosticoPageState extends State<DiagnosticoPage> {
  final _chaveController = TextEditingController();

  String _experimento = 'E1';
  int _semente = 42;

  String? _plantaSelecionada;

  bool _consultandoPlantas = false;

  List<Map<String, dynamic>> _plantas = [];

  bool _carregando = false;

  String? _erro;
  Map<String, dynamic>? _resultado;

  static const _baseUrl = 'http://127.0.0.1:8893';

  static const _experimentos = {
    'E1': 'Baseline',
    'E2': 'Data Augmentation',
    'E3': 'Fine-tuning',
    'E4': 'Augmentation + Fine-tuning',
  };

  @override
  void dispose() {
    _chaveController.dispose();
    super.dispose();
  }

  // ===================================================
  // COMUNICACAO COM A INTELIGENCIA ARTIFICIAL
  // ===================================================

  Future<void> carregarPlantas() async {
    if (_carregando || _consultandoPlantas) return;

    final chave = _chaveController.text.trim();

    if (chave.isEmpty) {
      setState(() {
        _erro = 'Informe a chave de acesso à API.';
      });
      return;
    }

    setState(() {
      _consultandoPlantas = true;
      _erro = null;
      _resultado = null;
      _plantas = [];
      _plantaSelecionada = null;
    });

    try {
      final api = AgroVisionApi(baseUrl: _baseUrl, apiKey: chave);

      final resposta = await api.listarPlantas();

      final plantas = (resposta['plantas'] as List)
          .cast<Map<String, dynamic>>();

      final grupos = plantas.map((p) => p['grupo']).toSet();

      if (plantas.length != 14 || grupos.length != 14) {
        throw Exception('Lista de plantas incompatível.');
      }

      if (!mounted) return;

      setState(() {
        _plantas = plantas;
      });
    } catch (erro) {
      if (!mounted) return;

      setState(() {
        _erro = erro.toString();
      });
    } finally {
      if (mounted) {
        setState(() {
          _consultandoPlantas = false;
        });
      }
    }
  }

  Future<void> analisar() async {
    if (_carregando ||
        _consultandoPlantas ||
        _plantaSelecionada == '__outra__') {
      return;
    }

    final chave = _chaveController.text.trim();

    if (chave.isEmpty) {
      setState(() {
        _erro = 'Informe a chave de acesso à API.';
      });
      return;
    }

    setState(() {
      _carregando = true;
      _erro = null;
      _resultado = null;
    });

    try {
      final api = AgroVisionApi(baseUrl: _baseUrl, apiKey: chave);

      final modo = _plantaSelecionada == '__e5__'
          ? 'hierarquico'
          : _plantaSelecionada == null
          ? 'direto'
          : 'manual';

      final resultado = await api.analisarImagem(
        caminhoImagem: widget.caminhoImagem,
        experimento: _experimento,
        semente: _semente,
        modoAnalise: modo,
        plantaSelecionada: modo == 'manual' ? _plantaSelecionada : null,
      );

      final d = resultado['diagnostico'] as Map;

      if (d['modo_analise'] != modo || resultado['modo_analise'] != modo) {
        throw Exception(
          'Modo de análise incompatível. '
          'Verifique se a API está na versão 0.3.0.',
        );
      }

      if (modo == 'manual' &&
          d['grupo_planta_informada'] != _plantaSelecionada) {
        throw Exception('O servidor não respeitou a seleção vegetal.');
      }

      if (modo == 'hierarquico') {
        final identificacao = d['identificacao_vegetal'];

        if (identificacao is! Map ||
            identificacao['experimento'] != 'E5' ||
            identificacao['grupo_planta'] is! String ||
            identificacao['grupo_planta'] != d['grupo_planta_identificada'] ||
            identificacao['alternativas'] is! List ||
            (identificacao['alternativas'] as List).length != 3 ||
            !d['classe_original'].toString().startsWith(
              "${identificacao['grupo_planta']}___",
            )) {
          throw Exception('Identificação E5 incompatível.');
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

  Widget secao(String titulo, dynamic conteudo) {
    if (conteudo == null) return const SizedBox.shrink();

    final itens = conteudo is List
        ? conteudo.map((item) => item.toString()).toList()
        : [conteudo.toString()];

    if (itens.isEmpty) return const SizedBox.shrink();

    return Card(
      color: const Color(0xFF193426),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              titulo,
              style: const TextStyle(
                color: Color(0xFF8ED9A5),
                fontSize: 17,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 12),
            ...itens.map(
              (item) => Padding(
                padding: const EdgeInsets.only(bottom: 6),
                child: SelectableText(itens.length > 1 ? '• $item' : item),
              ),
            ),
          ],
        ),
      ),
    );
  }

  // ===================================================
  // RESULTADOS DO MODELO
  // ===================================================

  Widget seletorPlantas() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        OutlinedButton.icon(
          onPressed: _carregando || _consultandoPlantas
              ? null
              : carregarPlantas,
          icon: const Icon(Icons.eco_outlined),
          label: Text(
            _consultandoPlantas
                ? 'Consultando servidor...'
                : _plantas.isEmpty
                ? 'Carregar plantas disponíveis'
                : 'Atualizar lista de plantas',
          ),
        ),

        const SizedBox(height: 12),

        DropdownButtonFormField<String>(
          key: ValueKey(_plantaSelecionada),
          initialValue: _plantaSelecionada ?? '__direto__',
          isExpanded: true,

          decoration: const InputDecoration(
            labelText: 'Identificação da planta',
            border: OutlineInputBorder(),
          ),

          items: [
            const DropdownMenuItem<String>(
              value: '__direto__',
              child: Text(
                'Classificação direta — 38 classes',
                overflow: TextOverflow.ellipsis,
              ),
            ),

            const DropdownMenuItem<String>(
              value: '__e5__',
              child: Text(
                'Identificação automática — E5',
                overflow: TextOverflow.ellipsis,
              ),
            ),

            ..._plantas.map(
              (planta) => DropdownMenuItem<String>(
                value: planta['grupo'].toString(),
                child: Text(
                  planta['nome'].toString(),
                  overflow: TextOverflow.ellipsis,
                ),
              ),
            ),

            const DropdownMenuItem<String>(
              value: '__outra__',
              child: Text('Outra planta (não cadastrada)'),
            ),
          ],

          onChanged: _carregando || _consultandoPlantas
              ? null
              : (valor) {
                  setState(() {
                    _plantaSelecionada = valor == '__direto__' ? null : valor;

                    _resultado = null;
                    _erro = null;
                  });
                },
        ),

        const SizedBox(height: 8),

        if (_plantaSelecionada == null)
          Text(
            _plantas.isEmpty
                ? 'Modo direto. Carregue a lista para selecionar uma planta.'
                : 'Modo direto: todas as 38 classes serão avaliadas.',
          )
        else if (_plantaSelecionada == '__e5__')
          const Text(
            'Modo hierárquico experimental. '
            'O E5 identifica a planta entre 14 grupos. '
            'A identificação pode estar incorreta, '
            'mesmo com pontuação elevada.',
            style: TextStyle(color: Colors.amber),
          )
        else if (_plantaSelecionada == '__outra__')
          const Text(
            'Esta planta não está contemplada no treinamento.',
            style: TextStyle(color: Colors.amber),
          )
        else
          ..._plantas
              .where((p) => p['grupo'] == _plantaSelecionada)
              .map(
                (p) => Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      "Modo manual: ${p['nome']}",
                      style: const TextStyle(
                        color: Color(0xFF8ED9A5),
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    Text("${p['quantidade_classes']} classes cadastradas"),
                    if (p['quantidade_classes'] == 1)
                      const Text(
                        'Não é possível diferenciar condições '
                        'com apenas uma classe disponível.',
                        style: TextStyle(color: Colors.amber),
                      ),
                  ],
                ),
              ),
      ],
    );
  }

  Widget exibirResultado() {
    final dados = _resultado!;
    final d = dados['diagnostico'] as Map<String, dynamic>;

    final alternativas = d['alternativas'] as List? ?? [];

    final manual = d['modo_analise'] == 'manual';
    final hierarquico = d['modo_analise'] == 'hierarquico';
    final restrito = manual || hierarquico;

    final classeUnica = restrito && d['quantidade_classes_candidatas'] == 1;

    final identificacao = hierarquico
        ? d['identificacao_vegetal'] as Map
        : null;

    final inconclusivo = d['status_analise'] == 'inconclusivo';

    final direta = d['previsao_direta'] as Map?;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: 24),

        const Text(
          'Resultado da análise',
          style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
        ),

        const SizedBox(height: 12),

        Card(
          color: const Color(0xFF193426),
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (hierarquico && identificacao != null) ...[
                  const Text(
                    'MODO HIERÁRQUICO EXPERIMENTAL',
                    style: TextStyle(
                      color: Color(0xFF8ED9A5),
                      fontWeight: FontWeight.bold,
                    ),
                  ),

                  const SizedBox(height: 12),

                  Text(
                    'Planta identificada pelo E5: '
                    "${identificacao['planta_nome']}",
                    style: const TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.bold,
                    ),
                  ),

                  Text(
                    'Pontuação E5: '
                    "${percentual(identificacao['confianca'])}",
                  ),

                  Text(
                    'Pontuação do grupo no diagnóstico: '
                    "${percentual(d['pontuacao_grupo_diagnostico'])}",
                  ),

                  const SizedBox(height: 8),

                  if (direta != null)
                    Text(
                      'Classificação direta: '
                      "${direta['planta_nome']} — "
                      "${direta['hipotese']} "
                      "(${percentual(direta['confianca'])})",
                    ),

                  const SizedBox(height: 12),

                  const Text(
                    'Três principais identificações vegetais',
                    style: TextStyle(fontWeight: FontWeight.bold),
                  ),

                  ...(identificacao['alternativas'] as List).map(
                    (item) => Padding(
                      padding: const EdgeInsets.only(top: 10),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            "${item['nome']}: "
                            "${percentual(item['probabilidade'])}",
                          ),
                          const SizedBox(height: 5),
                          LinearProgressIndicator(
                            value: (item['probabilidade'] as num)
                                .toDouble()
                                .clamp(0.0, 1.0)
                                .toDouble(),
                          ),
                        ],
                      ),
                    ),
                  ),

                  const SizedBox(height: 12),

                  const Text(
                    'As pontuações das duas redes são distintas. '
                    'A concordância não garante a identificação correta.',
                    style: TextStyle(color: Colors.amber),
                  ),

                  const SizedBox(height: 16),
                ],

                if (manual) ...[
                  const Text(
                    'MODO MANUAL',
                    style: TextStyle(
                      color: Color(0xFF8ED9A5),
                      fontWeight: FontWeight.bold,
                    ),
                  ),

                  const SizedBox(height: 8),

                  if (direta != null)
                    Text(
                      'Classificação direta: '
                      "${direta['planta_nome']} — "
                      "${direta['hipotese']} "
                      "(${percentual(direta['confianca'])})",
                    ),

                  Text(
                    'Pontuação total da planta informada: '
                    "${percentual(d['pontuacao_planta_informada'])}",
                  ),

                  const SizedBox(height: 12),
                ],

                if (inconclusivo) ...[
                  const Text(
                    'RESULTADO INCONCLUSIVO',
                    style: TextStyle(
                      color: Colors.amber,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const Text(
                    'A condição abaixo é somente uma classe '
                    'candidata, não um diagnóstico confirmado.',
                  ),
                  const SizedBox(height: 12),
                ],

                Text(
                  classeUnica
                      ? 'DIAGNÓSTICO INDISPONÍVEL'
                      : restrito
                      ? 'HIPÓTESE CANDIDATA'
                      : 'POSSÍVEL DIAGNÓSTICO',
                  style: const TextStyle(
                    color: Color(0xFF8ED9A5),
                    letterSpacing: 1.2,
                    fontSize: 11,
                  ),
                ),

                const SizedBox(height: 12),

                Text(
                  classeUnica
                      ? 'Condições foliares insuficientes'
                      : '${d['hipotese_principal']}',
                  style: const TextStyle(
                    fontSize: 26,
                    fontWeight: FontWeight.bold,
                  ),
                ),

                const SizedBox(height: 10),

                if (classeUnica) ...[
                  const Text(
                    'Existe somente uma condição cadastrada para '
                    'esta planta. Não é possível determinar '
                    'se a folha está saudável ou doente.',
                    style: TextStyle(color: Colors.amber),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Única classe cadastrada: '
                    "${d['hipotese_principal']}",
                  ),
                  const SizedBox(height: 12),
                ],

                if (!classeUnica &&
                    d['nomes_alternativos'] is List &&
                    (d['nomes_alternativos'] as List).isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 12),
                    child: Text(
                      'Também conhecida como: '
                      '${(d['nomes_alternativos'] as List).join(', ')}',
                      style: const TextStyle(
                        color: Color(0xFFB4CBB9),
                        fontSize: 13,
                      ),
                    ),
                  ),

                Text(
                  manual
                      ? 'Planta informada'
                      : hierarquico
                      ? 'Planta identificada pelo E5'
                      : 'Planta provável',
                  style: const TextStyle(
                    color: Color(0xFFB4CBB9),
                    fontSize: 12,
                  ),
                ),

                const SizedBox(height: 4),

                Text(
                  '${d['planta_nome'] ?? d['cultura']}',
                  style: const TextStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.bold,
                  ),
                ),

                if ((d['nome_cientifico'] ?? '').toString().isNotEmpty) ...[
                  const SizedBox(height: 5),

                  const Text(
                    'Taxonomia de referência',
                    style: TextStyle(fontSize: 11),
                  ),

                  Text(
                    '${d['nome_cientifico']}',
                    style: const TextStyle(
                      fontStyle: FontStyle.italic,
                      color: Color(0xFFB4CBB9),
                    ),
                  ),
                ],

                const SizedBox(height: 14),

                const Text(
                  'Categoria',
                  style: TextStyle(color: Color(0xFFB4CBB9), fontSize: 12),
                ),

                Text(
                  '${d['categoria'] ?? d['tipo']}',
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w600,
                  ),
                ),

                const SizedBox(height: 20),

                Text(
                  percentual(d['confianca']),
                  style: const TextStyle(
                    color: Color(0xFF8ED9A5),
                    fontSize: 38,
                    fontWeight: FontWeight.bold,
                  ),
                ),

                Text(
                  restrito
                      ? 'Pontuação original do modelo'
                      : 'Confiança do modelo',
                ),

                const SizedBox(height: 16),

                Text(
                  '${dados['arquitetura']} · '
                  '${dados['experimento']} · '
                  'Semente ${dados['semente']}',
                ),

                Text(
                  dados['dispositivo'].toString().startsWith('cuda')
                      ? 'Processamento em GPU'
                      : dados['dispositivo'].toString() == 'cpu'
                      ? 'Processamento em CPU'
                      : 'Processamento: ${dados['dispositivo']}',
                ),

                const SizedBox(height: 14),

                const Divider(),

                const Text(
                  'A confiança do modelo não confirma a condição.',
                  style: TextStyle(color: Colors.amber, fontSize: 12),
                ),

                const SizedBox(height: 8),

                Text(
                  '${d['aviso']}',
                  style: const TextStyle(color: Colors.amber, fontSize: 12),
                ),
              ],
            ),
          ),
        ),

        if (inconclusivo)
          secao(
            'Informações de referência',
            'As informações abaixo pertencem à ficha da classe '
                'candidata. Não devem fundamentar decisões de tratamento.',
          ),

        if (!classeUnica) ...[
          secao('Sobre a condição', d['descricao']),
          secao('Possíveis agentes causadores', d['agentes_associados']),
          secao('Sintomas típicos da condição', d['sintomas_caracteristicos']),
          secao('Condições favoráveis', d['condicoes_favoraveis']),
          secao('Disseminação', d['disseminacao']),
          secao('Orientações preventivas', d['prevencao']),
        ],

        const SizedBox(height: 20),

        Text(
          '${alternativas.length} classes com maior pontuação',
          style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
        ),

        const SizedBox(height: 12),

        ...alternativas.map((item) {
          final valor = (item['probabilidade'] as num).toDouble();

          return Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '${item['nome']}',
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),

                  const SizedBox(height: 4),

                  Text(
                    'Planta: ${item['planta_nome'] ?? item['cultura']}',
                    style: const TextStyle(
                      color: Color(0xFFB4CBB9),
                      fontSize: 13,
                    ),
                  ),

                  Text(
                    '${item['categoria'] ?? item['tipo']}',
                    style: const TextStyle(fontSize: 12),
                  ),

                  const SizedBox(height: 6),

                  Text(
                    percentual(valor),
                    style: const TextStyle(
                      color: Color(0xFF8ED9A5),
                      fontWeight: FontWeight.bold,
                    ),
                  ),

                  const SizedBox(height: 8),

                  LinearProgressIndicator(
                    value: valor.clamp(0.0, 1.0).toDouble(),
                    color: const Color(0xFF8ED9A5),
                  ),
                ],
              ),
            ),
          );
        }),

        const SizedBox(height: 24),

        if (hierarquico)
          secao(
            'Interpretação do Grad-CAM',
            'O mapa explica a classe foliar candidata, '
                'não a identificação vegetal do E5.',
          ),

        GradcamPanel(
          key: ValueKey(('gradcam', dados)),
          api: AgroVisionApi(
            baseUrl: _baseUrl,
            apiKey: _chaveController.text.trim(),
          ),
          caminhoImagem: widget.caminhoImagem,
          experimento: dados['experimento'].toString(),
          semente: dados['semente'] as int,
          classeOriginal: d['classe_original'].toString(),
        ),

        const SizedBox(height: 24),

        ComparacaoPanel(
          key: ValueKey(('comparacao', dados)),
          api: AgroVisionApi(
            baseUrl: _baseUrl,
            apiKey: _chaveController.text.trim(),
          ),
          caminhoImagem: widget.caminhoImagem,
          semente: dados['semente'] as int,
          plantaSelecionada: d['grupo_planta_informada'] as String?,
          modoAnalise: d['modo_analise'] as String?,
          grupoEsperado: d['grupo_planta_identificada'] as String?,
        ),

        const SizedBox(height: 24),

        if ((d['nome_original_dataset'] ?? '').toString().isNotEmpty)
          secao('Nomenclatura original do dataset', d['nome_original_dataset']),

        secao('Referências técnicas', d['referencias']),

        const SizedBox(height: 16),

        Card(
          color: const Color(0xFF302B19),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Icon(Icons.warning_amber_rounded, color: Colors.amber),

                const SizedBox(height: 10),

                const Text(
                  'Limitações científicas',
                  style: TextStyle(
                    color: Colors.amber,
                    fontWeight: FontWeight.bold,
                    fontSize: 18,
                  ),
                ),

                const SizedBox(height: 12),

                const Text(
                  'Os sintomas apresentados são informações '
                  'sobre a condição prevista. Eles não foram '
                  'detectados individualmente na fotografia.',
                ),

                const SizedBox(height: 12),

                Text('${d['aviso_confianca']}'),
              ],
            ),
          ),
        ),
      ],
    );
  }

  // ===================================================
  // INTERFACE
  // ===================================================

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Análise inteligente')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            const Text(
              'Configuração da análise',
              style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
            ),

            const SizedBox(height: 8),

            const Text('EfficientNet-B0 · AgroVision AI'),

            const SizedBox(height: 24),

            TextField(
              controller: _chaveController,
              obscureText: true,
              autocorrect: false,
              enableSuggestions: false,
              enabled: !_carregando && !_consultandoPlantas,
              onChanged: (_) {
                setState(() {
                  _plantas = [];
                  _plantaSelecionada = null;
                  _resultado = null;
                  _erro = null;
                });
              },
              decoration: const InputDecoration(
                labelText: 'Chave de acesso',
                prefixIcon: Icon(Icons.lock_outline),
                border: OutlineInputBorder(),
              ),
            ),

            const SizedBox(height: 20),

            seletorPlantas(),

            const SizedBox(height: 20),

            DropdownButtonFormField<String>(
              initialValue: _experimento,
              isExpanded: true,
              decoration: const InputDecoration(
                labelText: 'Experimento',
                border: OutlineInputBorder(),
              ),
              items: _experimentos.entries.map((item) {
                return DropdownMenuItem(
                  value: item.key,
                  child: Text(
                    '${item.key} — ${item.value}',
                    overflow: TextOverflow.ellipsis,
                  ),
                );
              }).toList(),
              onChanged: _carregando
                  ? null
                  : (valor) {
                      if (valor != null) {
                        setState(() {
                          _experimento = valor;
                          _resultado = null;
                          _erro = null;
                        });
                      }
                    },
            ),

            const SizedBox(height: 20),

            DropdownButtonFormField<int>(
              initialValue: _semente,
              decoration: const InputDecoration(
                labelText: 'Semente',
                border: OutlineInputBorder(),
              ),
              items: [42, 123, 2026].map((valor) {
                return DropdownMenuItem(value: valor, child: Text('$valor'));
              }).toList(),
              onChanged: _carregando
                  ? null
                  : (valor) {
                      if (valor != null) {
                        setState(() {
                          _semente = valor;
                          _resultado = null;
                          _erro = null;
                        });
                      }
                    },
            ),

            const SizedBox(height: 24),

            SizedBox(
              height: 54,
              child: FilledButton.icon(
                onPressed:
                    _carregando ||
                        _consultandoPlantas ||
                        _plantaSelecionada == '__outra__'
                    ? null
                    : analisar,
                icon: _carregando
                    ? const SizedBox(
                        width: 20,
                        height: 20,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.psychology),
                label: Text(
                  _carregando
                      ? 'Processando fotografia...'
                      : 'Executar análise',
                ),
              ),
            ),

            if (_carregando)
              const Padding(
                padding: EdgeInsets.all(16),
                child: Text(
                  'Processamento pelo servidor de IA.',
                  textAlign: TextAlign.center,
                ),
              ),

            if (_erro != null)
              Padding(
                padding: const EdgeInsets.all(16),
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
