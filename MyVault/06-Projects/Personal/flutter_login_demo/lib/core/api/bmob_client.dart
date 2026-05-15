import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../constants.dart';
import 'api_exception.dart';

/// 基于 Dio 的 Bmob REST API 封装。
///
/// ## 为什么用 Dio 而非 http 包？
///
/// Dio 的拦截器链让我们可以分离关注点：
/// 1. 错误码映射 → [_BmobErrorInterceptor]
/// 2. Session Token 注入 → [_BmobSessionInterceptor]
///
/// 如果用 http 包，这两段逻辑会散落在每个 API 调用点，重复且易遗漏。
///
/// ## Bmob API 的一个关键坑
///
/// Bmob 即使业务出错也返回 HTTP 200，真正的错误码藏在 body 的 `code`
/// 字段里。所以必须在 [Interceptor.onResponse] 中检查 body['code']，
/// 而不是在 [Interceptor.onError] 中统一处理。
class BmobClient {
  late final Dio _dio;
  final FlutterSecureStorage _storage;

  BmobClient({FlutterSecureStorage? storage})
      : _storage = storage ?? const FlutterSecureStorage() {
    _dio = Dio(BaseOptions(
      baseUrl: AppConstants.serverUrl,
      connectTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 10),
      headers: {
        'X-Bmob-Application-Id': AppConstants.appId,
        'X-Bmob-REST-API-Key': AppConstants.restApiKey,
        'Content-Type': 'application/json',
      },
    ));

    /// 拦截器执行顺序即 add 顺序：
    /// 1. 先转换 Bmob 错误码 → ApiException
    /// 2. 再自动注入 Session Token
    _dio.interceptors.addAll([
      _BmobErrorInterceptor(),
      _BmobSessionInterceptor(_storage),
    ]);
  }

  Future<Response<Map<String, dynamic>>> post(
    String path,
    Map<String, dynamic> body,
  ) =>
      _dio.post<Map<String, dynamic>>(path, data: body);

  Future<Response<Map<String, dynamic>>> get(String path) =>
      _dio.get<Map<String, dynamic>>(path);

  /// 带 session token 的 GET 请求。
  ///
  /// 虽然 [_BmobSessionInterceptor] 会自动注入 token，但 [getWithSession]
  /// 还是显式读取了一次——这是因为拦截器的覆盖行为可能有延迟。保留此方法
  /// 用于必须在请求级别确保 token 注入的场景（如 checkSession）。
  Future<Response<Map<String, dynamic>>> getWithSession(String path) async {
    final token = await _storage.read(key: 'bmob_session_token');
    return _dio.get<Map<String, dynamic>>(
      path,
      options: Options(headers: {'X-Bmob-Session-Token': token}),
    );
  }

  void dispose() => _dio.close();
}

/// 把 Bmob 错误码映射为类型化 [ApiException]。
///
/// 在 [onResponse] 而非 [onError] 中处理——Bmob 即使业务失败也返回 200。
/// 只有网络层错误（超时、断网）才会进入 [onError]。
class _BmobErrorInterceptor extends Interceptor {
  @override
  void onResponse(Response response, ResponseInterceptorHandler handler) {
    final body = response.data;
    if (body is Map<String, dynamic>) {
      final code = body['code'] as int?;
      if (code != null && code != 200 && code != 201) {
        final error = body['error'] as String? ?? '未知错误';
        switch (code) {
          case 207: // 用户不存在
          case 210: // 密码错误
            return handler.reject(DioException(
              requestOptions: response.requestOptions,
              error: const UnauthorizedException(),
            ));
          case 202: // 用户名已存在
          case 203: // 邮箱已存在
            return handler.reject(DioException(
              requestOptions: response.requestOptions,
              error: const ConflictException(),
            ));
          default:
            return handler.reject(DioException(
              requestOptions: response.requestOptions,
              error: ServerException(error),
            ));
        }
      }
    }
    handler.next(response);
  }

  /// 网络层错误：超时、断网 → [NetworkException]。
  @override
  void onError(DioException err, ErrorInterceptorHandler handler) {
    if (err.type == DioExceptionType.connectionTimeout ||
        err.type == DioExceptionType.receiveTimeout ||
        err.type == DioExceptionType.connectionError) {
      handler.reject(DioException(
        requestOptions: err.requestOptions,
        error: const NetworkException(),
      ));
    } else {
      handler.next(err);
    }
  }
}

/// 从安全存储读取 Session Token 并注入到每个请求的 Header。
///
/// 放在拦截器里做，上层业务代码完全不用关心 token 怎么传——
/// 这也是从 http 包迁移到 Dio 的核心动机之一。
class _BmobSessionInterceptor extends Interceptor {
  final FlutterSecureStorage _storage;
  _BmobSessionInterceptor(this._storage);

  @override
  void onRequest(
      RequestOptions options, RequestInterceptorHandler handler) async {
    final token = await _storage.read(key: 'bmob_session_token');
    if (token != null) {
      options.headers['X-Bmob-Session-Token'] = token;
    }
    handler.next(options);
  }
}
