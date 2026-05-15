import 'package:dio/dio.dart';

import '../../../core/api/api_exception.dart';
import '../../../core/api/bmob_client.dart';
import '../domain/user.dart';

/// 认证数据层——封装所有 Bmob 认证 API 调用。
///
/// 为什么需要这一层，而不是在 Provider 里直接调 BmobClient？
/// ——分离关注点。AuthRepository 负责 "怎么和 Bmob 通信"（数据层），
/// AuthNotifier 负责 "什么时候通信、通信结果怎么影响 UI 状态"（业务层）。
/// 如果将来换后端，只需替换 Repository，UI 和 Provider 零改动。
///
/// ## Bmob 认证 API
///
/// | 操作     | 方法 | 端点                     | 说明              |
/// |---------|------|--------------------------|------------------|
/// | 登录     | POST | /1/login                 | 成功后返回 sessionToken |
/// | 注册     | POST | /1/users                 | 成功后需登录才能拿 token |
/// | 校验会话 | GET  | /1/checkSession/:objectId | 验证 token 是否仍有效 |
class AuthRepository {
  final BmobClient _client;

  AuthRepository({BmobClient? client}) : _client = client ?? BmobClient();

  /// POST /1/login
  ///
  /// Bmob 返回的 JSON 包含 sessionToken + objectId + username，
  /// [User.fromBmob] 负责解析。
  Future<User> login(String username, String password) async {
    try {
      final res = await _client.post('/1/login', {
        'username': username,
        'password': password,
      });
      return User.fromBmob(res.data!);
    } on DioException catch (e) {
      throw _toApiException(e);
    }
  }

  /// POST /1/users
  ///
  /// 注意：Bmob 注册接口返回的用户对象不包含 sessionToken——需要
  /// 注册后再调 login 获取。这里只做注册，token 由调用方处理。
  Future<User> register({
    required String username,
    required String password,
  }) async {
    try {
      final res = await _client.post('/1/users', {
        'username': username,
        'password': password,
      });
      return User.fromBmob(res.data!);
    } on DioException catch (e) {
      throw _toApiException(e);
    }
  }

  /// GET /1/checkSession/:objectId
  ///
  /// 不仅检查本地有 token，还要向 Bmob 确认 session 未被服务端失效。
  /// 返回 false 时调用方应清除本地 session 并跳转登录页。
  Future<bool> checkSession(String objectId) async {
    try {
      final res = await _client.getWithSession('/1/checkSession/$objectId');
      return res.data?['msg'] == 'ok';
    } on DioException {
      return false;
    }
  }

  void dispose() => _client.dispose();

  /// DioException 可能有两类：
  /// 1. 业务错误——[_BmobErrorInterceptor] 已经把 [ApiException] 塞进
  ///    [DioException.error] 里了，直接取出
  /// 2. 网络错误——兜底为 [NetworkException]
  ApiException _toApiException(DioException e) {
    if (e.error is ApiException) return e.error as ApiException;
    return const NetworkException();
  }
}
