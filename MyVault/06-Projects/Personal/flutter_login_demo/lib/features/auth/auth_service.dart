import '../../core/api/bmob_client.dart';
import '../../models/user.dart';

/// Bmob 认证服务——REST API 调用。
class AuthService {
  final BmobClient _client;

  AuthService({BmobClient? client}) : _client = client ?? BmobClient();

  /// 登录：POST /1/login  body: {"username":"...","password":"..."}
  Future<User> login(String username, String password) async {
    final json = await _client.post('/1/login', {
      'username': username,
      'password': password,
    });
    return User.fromBmob(json);
  }

  /// 注册：POST /1/users
  Future<User> register({
    required String username,
    required String password,
  }) async {
    final json = await _client.post('/1/users', {
      'username': username,
      'password': password,
    });
    return User.fromBmob(json);
  }

  // GET /1/checkSession/:objectId — 返回 {"msg":"ok"} 表示有效
  Future<bool> checkSession(String objectId, String sessionToken) async {
    try {
      final json = await _client.get(
        '/1/checkSession/$objectId',
        sessionToken: sessionToken,
      );
      return json['msg'] == 'ok';
    } on Exception {
      return false;
    }
  }

  void dispose() => _client.dispose();
}
