import 'dart:convert';

import 'package:http/http.dart' as http;

import '../constants.dart';
import 'api_exception.dart';

/// Bmob REST API HTTP 封装。
///
/// 使用旧式简单 Header 鉴权（无需 MD5 签名）：
///   X-Bmob-Application-Id  → App ID
///   X-Bmob-REST-API-Key    → REST API Key
class BmobClient {
  final http.Client _http;

  BmobClient({http.Client? httpClient})
      : _http = httpClient ?? http.Client();

  Map<String, String> get _headers => {
        'X-Bmob-Application-Id': AppConstants.appId,
        'X-Bmob-REST-API-Key': AppConstants.restApiKey,
        'Content-Type': 'application/json',
      };

  Map<String, String> _headersWithSession(String sessionToken) => {
        ..._headers,
        'X-Bmob-Session-Token': sessionToken,
      };

  Uri _uri(String path) => Uri.parse('${AppConstants.serverUrl}$path');

  Future<Map<String, dynamic>> post(
    String path,
    Map<String, dynamic> body,
  ) async {
    final uri = _uri(path);
    try {
      final response = await _http
          .post(uri, headers: _headers, body: jsonEncode(body))
          .timeout(const Duration(seconds: 10));
      return _handleResponse(response);
    } on http.ClientException {
      throw const NetworkException();
    }
  }

  Future<Map<String, dynamic>> get(
    String path, {
    String? sessionToken,
  }) async {
    final h = sessionToken != null ? _headersWithSession(sessionToken) : _headers;
    final uri = _uri(path);
    try {
      final response = await _http
          .get(uri, headers: h)
          .timeout(const Duration(seconds: 10));
      return _handleResponse(response);
    } on http.ClientException {
      throw const NetworkException();
    }
  }

  Map<String, dynamic> _handleResponse(http.Response response) {
    final body = jsonDecode(response.body) as Map<String, dynamic>;

    if (response.statusCode == 200 || response.statusCode == 201) {
      return body;
    }

    final error = body['error'] as String? ?? '未知错误';
    final code = body['code'] as int? ?? response.statusCode;

    switch (code) {
      case 207:
      case 210:
        throw const UnauthorizedException();
      case 202:
      case 203:
        throw const ConflictException();
      default:
        throw ServerException(error);
    }
  }

  void dispose() => _http.close();
}
