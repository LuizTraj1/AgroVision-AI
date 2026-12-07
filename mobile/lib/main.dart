import 'dart:io';

import 'screens/diagnostico_page.dart';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

void main() {
  runApp(const AgroVisionApp());
}

// =====================================================
// IDENTIDADE VISUAL
// =====================================================

const fundo = Color(0xFF101B16);
const superficie = Color(0xFF193426);
const verde = Color(0xFF398653);
const verdeClaro = Color(0xFF8ED9A5);
const textoClaro = Color(0xFFF1F8EF);
const textoSecundario = Color(0xFFB4CBB9);

class AgroVisionApp extends StatelessWidget {
  const AgroVisionApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'AgroVision AI',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        brightness: Brightness.dark,
        scaffoldBackgroundColor: fundo,
        colorScheme: ColorScheme.fromSeed(
          seedColor: verde,
          brightness: Brightness.dark,
          surface: superficie,
        ),
      ),
      home: const HomePage(),
    );
  }
}

// =====================================================
// TELA PRINCIPAL
// =====================================================

class HomePage extends StatefulWidget {
  const HomePage({super.key});

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  final ImagePicker _picker = ImagePicker();

  XFile? _imagem;
  bool _carregando = false;

  @override
  void initState() {
    super.initState();

    if (Platform.isAndroid) {
      recuperarImagem();
    }
  }

  // ===================================================
  // RECUPERACAO DE IMAGEM NO ANDROID
  // ===================================================

  Future<void> recuperarImagem() async {
    try {
      final resposta = await _picker.retrieveLostData();

      if (!mounted || resposta.isEmpty) {
        return;
      }

      final arquivos = resposta.files;

      if (arquivos != null && arquivos.isNotEmpty) {
        setState(() {
          _imagem = arquivos.first;
        });
      }
    } catch (erro) {
      debugPrint('Erro ao recuperar imagem: $erro');
    }
  }

  // ===================================================
  // CAMERA E GALERIA
  // ===================================================

  Future<void> selecionarImagem(ImageSource origem) async {
    if (_carregando) return;

    setState(() {
      _carregando = true;
    });

    try {
      final imagem = await _picker.pickImage(
        source: origem,
        maxWidth: 2000,
        maxHeight: 2000,
        imageQuality: 95,
        requestFullMetadata: false,
      );

      if (!mounted) return;

      if (imagem != null) {
        setState(() {
          _imagem = imagem;
        });
      }
    } catch (erro) {
      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Não foi possível selecionar a imagem: $erro')),
      );
    } finally {
      if (mounted) {
        setState(() {
          _carregando = false;
        });
      }
    }
  }

  void removerImagem() {
    setState(() {
      _imagem = null;
    });
  }

  // ===================================================
  // INDICADORES
  // ===================================================

  Widget indicador(String valor, String titulo, IconData icone) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 16, horizontal: 6),
        decoration: BoxDecoration(
          color: superficie,
          borderRadius: BorderRadius.circular(16),
        ),
        child: Column(
          children: [
            Icon(icone, color: verdeClaro, size: 23),
            const SizedBox(height: 8),
            Text(
              valor,
              style: const TextStyle(
                color: textoClaro,
                fontSize: 26,
                fontWeight: FontWeight.bold,
              ),
            ),
            Text(
              titulo,
              style: const TextStyle(color: textoSecundario, fontSize: 12),
            ),
          ],
        ),
      ),
    );
  }

  // ===================================================
  // CABECALHO
  // ===================================================

  Widget cabecalho() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [Color(0xFF193426), Color(0xFF23553A)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(24),
        border: Border.all(color: verde),
      ),
      child: const Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'AGRICULTURA DIGITAL · DEEP LEARNING',
            style: TextStyle(
              color: verdeClaro,
              fontSize: 10,
              letterSpacing: 1.4,
            ),
          ),
          SizedBox(height: 20),
          Icon(Icons.eco_rounded, size: 48, color: verdeClaro),
          SizedBox(height: 12),
          Text(
            'AgroVision AI',
            style: TextStyle(
              fontSize: 32,
              fontWeight: FontWeight.bold,
              color: textoClaro,
            ),
          ),
          SizedBox(height: 8),
          Text(
            'Inteligência artificial aplicada '
            'à agricultura.',
            style: TextStyle(color: textoSecundario, fontSize: 15),
          ),
          SizedBox(height: 16),
          Text(
            'UFRN · Escola de Ciências e Tecnologia',
            style: TextStyle(color: textoSecundario, fontSize: 11),
          ),
        ],
      ),
    );
  }

  // ===================================================
  // PRE-VISUALIZACAO DA FOTOGRAFIA
  // ===================================================

  Widget painelImagem() {
    return Container(
      width: double.infinity,
      height: 240,
      decoration: BoxDecoration(
        color: superficie,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: verde.withValues(alpha: 0.7)),
      ),
      child: _imagem == null
          ? const Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Icon(
                  Icons.document_scanner_outlined,
                  size: 64,
                  color: verdeClaro,
                ),
                SizedBox(height: 16),
                Text(
                  'Nenhuma fotografia selecionada',
                  style: TextStyle(
                    color: textoClaro,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                SizedBox(height: 8),
                Text(
                  'Utilize a câmera ou a galeria',
                  style: TextStyle(color: textoSecundario, fontSize: 12),
                ),
              ],
            )
          : Stack(
              fit: StackFit.expand,
              children: [
                ClipRRect(
                  borderRadius: BorderRadius.circular(20),
                  child: Image.file(
                    File(_imagem!.path),
                    fit: BoxFit.contain,
                    errorBuilder: (context, error, stack) {
                      return const Center(child: Text('Imagem indisponível'));
                    },
                  ),
                ),
                Positioned(
                  right: 8,
                  top: 8,
                  child: IconButton.filled(
                    onPressed: removerImagem,
                    icon: const Icon(Icons.close),
                    tooltip: 'Remover fotografia',
                  ),
                ),
              ],
            ),
    );
  }

  // ===================================================
  // INTERFACE
  // ===================================================

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: fundo,
        title: const Text(
          'AgroVision AI',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        actions: [
          IconButton(
            tooltip: 'Sobre o aplicativo',
            icon: const Icon(Icons.info_outline),
            onPressed: () {
              showAboutDialog(
                context: context,
                applicationName: 'AgroVision AI',
                applicationVersion: '0.1.0',
                applicationIcon: const Icon(
                  Icons.eco,
                  color: verdeClaro,
                  size: 48,
                ),
                children: const [
                  Text(
                    'Projeto acadêmico de Aprendizado '
                    'Profundo desenvolvido na UFRN.',
                  ),
                  SizedBox(height: 12),
                  Text(
                    'Arquitetura EfficientNet-B0. '
                    'Sistema experimental de auxílio '
                    'ao diagnóstico vegetal.',
                  ),
                ],
              );
            },
          ),
        ],
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              cabecalho(),
              const SizedBox(height: 20),

              Row(
                children: [
                  indicador('14', 'Culturas', Icons.eco),
                  const SizedBox(width: 10),
                  indicador('38', 'Classes', Icons.category),
                  const SizedBox(width: 10),
                  indicador('12', 'Modelos', Icons.psychology),
                ],
              ),

              const SizedBox(height: 28),

              const Text(
                'Análise foliar',
                style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
              ),

              const SizedBox(height: 8),

              const Text(
                'Fotografe uma folha ou selecione '
                'uma imagem para iniciar a análise.',
                style: TextStyle(color: textoSecundario),
              ),

              const SizedBox(height: 16),

              painelImagem(),

              const SizedBox(height: 16),

              SizedBox(
                width: double.infinity,
                height: 54,
                child: FilledButton.icon(
                  style: FilledButton.styleFrom(
                    backgroundColor: verde,
                    foregroundColor: Colors.white,
                  ),
                  onPressed: _carregando
                      ? null
                      : () => selecionarImagem(ImageSource.camera),
                  icon: const Icon(Icons.photo_camera),
                  label: const Text('Tirar fotografia'),
                ),
              ),

              const SizedBox(height: 12),

              SizedBox(
                width: double.infinity,
                height: 54,
                child: OutlinedButton.icon(
                  onPressed: _carregando
                      ? null
                      : () => selecionarImagem(ImageSource.gallery),
                  icon: const Icon(Icons.photo_library),
                  label: const Text('Escolher da galeria'),
                ),
              ),

              const SizedBox(height: 20),

              SizedBox(
                width: double.infinity,
                height: 54,
                child: FilledButton.icon(
                  onPressed: _imagem == null || _carregando
                      ? null
                      : () {
                          Navigator.of(context).push(
                            MaterialPageRoute(
                              builder: (context) =>
                                  DiagnosticoPage(caminhoImagem: _imagem!.path),
                            ),
                          );
                        },
                  icon: const Icon(Icons.psychology),
                  label: const Text('Analisar fotografia'),
                ),
              ),

              const SizedBox(height: 8),

              const Center(
                child: Text(
                  'Análise experimental por inteligência artificial',
                  style: TextStyle(color: textoSecundario, fontSize: 11),
                ),
              ),

              const SizedBox(height: 24),

              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: const Color(0xFF302B19),
                  borderRadius: BorderRadius.circular(14),
                ),
                child: const Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(Icons.warning_amber_rounded, color: Colors.amber),
                    SizedBox(width: 12),
                    Expanded(
                      child: Text(
                        'Protótipo acadêmico experimental. '
                        'Não substitui uma avaliação '
                        'fitopatológica especializada.',
                        style: TextStyle(
                          color: Color(0xFFE8D69B),
                          fontSize: 12,
                        ),
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 30),

              const Center(
                child: Text(
                  'AgroVision AI · UFRN · 2026',
                  style: TextStyle(color: textoSecundario, fontSize: 12),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
