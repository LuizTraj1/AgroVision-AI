import 'dart:convert';

import 'package:http/http.dart' as http;

class AgroVisionApi {
  final String baseUrl;
  final String apiKey;

  AgroVisionApi({required this.baseUrl, required this.apiKey});

  // ===================================================
  // VERIFICAR CONEXAO
  // ===================================================

  Future<Map<String, dynamic>> verificarConexao() async {
    final resposta = await http
        .get(Uri.parse('$baseUrl/health'), headers: {'X-API-Key': apiKey})
        .timeout(const Duration(seconds: 15));

    return interpretarResposta(resposta);
  }

  // ===================================================
  // LISTAR MODELOS
  // ===================================================

  Future<Map<String, dynamic>> listarModelos() async {
    final resposta = await http
        .get(Uri.parse('$baseUrl/modelos'), headers: {'X-API-Key': apiKey})
        .timeout(const Duration(seconds: 15));

    return interpretarResposta(resposta);
  }

  // ===================================================
  // ANALISAR FOTOGRAFIA
  // ===================================================

  Future<Map<String, dynamic>> listarPlantas() async {
    final resposta = await http
        .get(Uri.parse('$baseUrl/plantas'), headers: {'X-API-Key': apiKey})
        .timeout(const Duration(seconds: 15));

    return interpretarResposta(resposta);
  }

  // ===================================================
  // ANALISAR FOTOGRAFIA
  // ===================================================

  Future<Map<String, dynamic>> analisarImagem({
    required String caminhoImagem,
    String experimento = 'E1',
    int semente = 42,
    String? plantaSelecionada,
    String? modoAnalise,
  }) async {
    final cliente = http.Client();

    try {
      final requisicao = http.MultipartRequest(
        'POST',
        Uri.parse('$baseUrl/diagnostico'),
      );

      requisicao.headers['X-API-Key'] = apiKey;

      requisicao.fields['experimento'] = experimento;

      requisicao.fields['semente'] = semente.toString();

      if (modoAnalise != null) {
        requisicao.fields['modo_analise'] = modoAnalise;
      }

      if (plantaSelecionada != null && plantaSelecionada.trim().isNotEmpty) {
        requisicao.fields['planta_selecionada'] = plantaSelecionada.trim();
      }

      requisicao.files.add(
        await http.MultipartFile.fromPath('imagem', caminhoImagem),
      );

      final respostaStream = await cliente
          .send(requisicao)
          .timeout(const Duration(seconds: 120));

      final resposta = await http.Response.fromStream(respostaStream)
          .timeout(const Duration(seconds: 120));

      return interpretarResposta(resposta);
    } finally {
      cliente.close();
    }
  }

  // ===================================================
  // GERAR GRAD-CAM
  // ===================================================

  Future<Map<String, dynamic>> gerarGradcam({
    required String caminhoImagem,
    required String experimento,
    required int semente,
    required String classeOriginal,
  }) async {
    final cliente = http.Client();

    try {
      final requisicao = http.MultipartRequest(
        'POST',
        Uri.parse('$baseUrl/gradcam'),
      );

      requisicao.headers['X-API-Key'] = apiKey;

      requisicao.fields['experimento'] = experimento;
      requisicao.fields['semente'] = semente.toString();
      requisicao.fields['classe_original'] = classeOriginal;

      requisicao.files.add(
        await http.MultipartFile.fromPath('imagem', caminhoImagem),
      );

      final respostaStream = await cliente
          .send(requisicao)
          .timeout(const Duration(seconds: 120));

      final resposta = await http.Response.fromStream(respostaStream)
          .timeout(const Duration(seconds: 120));

      return interpretarResposta(resposta);
    } finally {
      cliente.close();
    }
  }

  // ===================================================
  // COMPARAR OS QUATRO EXPERIMENTOS
  // ===================================================

  Future<Map<String, dynamic>> compararModelos({
    required String caminhoImagem,
    required int semente,
    bool incluirGradcam = true,
    String? plantaSelecionada,
    String? modoAnalise,
  }) async {
    final cliente = http.Client();

    try {
      final requisicao = http.MultipartRequest(
        'POST',
        Uri.parse('$baseUrl/comparacao'),
      );

      requisicao.headers['X-API-Key'] = apiKey;

      requisicao.fields['semente'] = semente.toString();

      if (modoAnalise != null) {
        requisicao.fields['modo_analise'] = modoAnalise;
      }

      if (plantaSelecionada != null && plantaSelecionada.trim().isNotEmpty) {
        requisicao.fields['planta_selecionada'] = plantaSelecionada.trim();
      }

      requisicao.fields['incluir_gradcam'] = incluirGradcam.toString();

      requisicao.files.add(
        await http.MultipartFile.fromPath('imagem', caminhoImagem),
      );

      final resposta = await cliente
          .send(requisicao)
          .then(http.Response.fromStream)
          .timeout(const Duration(seconds: 180));

      return interpretarResposta(resposta);
    } finally {
      cliente.close();
    }
  }

  // ===================================================
  // TRATAMENTO DAS RESPOSTAS
  // ===================================================

  Map<String, dynamic> interpretarResposta(http.Response resposta) {
    switch (resposta.statusCode) {
      case 200:
        final dados = jsonDecode(utf8.decode(resposta.bodyBytes));

        if (dados is Map<String, dynamic>) {
          return dados;
        }

        throw Exception('Resposta inválida do servidor.');

      case 401:
        throw Exception('Chave de acesso inválida.');

      case 400:
        throw Exception('Imagem ou solicitação inválida.');

      case 413:
        throw Exception('Imagem muito grande.');

      case 415:
        throw Exception('Formato de imagem não suportado.');

      case 422:
        throw Exception('Parâmetros de análise inválidos.');

      case 500:
        throw Exception('Falha no processamento da IA.');

      case 503:
        throw Exception(
          'Servidor ou identificador E5 indisponível para esta análise.',
        );

      default:
        throw Exception('Erro HTTP ${resposta.statusCode}.');
    }
  }
}
