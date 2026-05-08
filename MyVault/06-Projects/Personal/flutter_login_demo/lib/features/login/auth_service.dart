import '../../models/user.dart';

/// Mock 认证服务——模拟网络请求延迟和登录逻辑。
class AuthService {
  /// 模拟凭据
  static const _validUsername = 'admin';
  static const _validPassword = 'admin123';

  /// 尝试登录，返回 [User] 表示成功，抛异常表示失败。
  ///
  /// 模拟 1.5 秒网络延迟。
  Future<User> login(String username, String password) async {
    await Future.delayed(const Duration(milliseconds: 1500));

    if (username == _validUsername && password == _validPassword) {
      return User(username: username);
    }

    if (username.isEmpty || password.isEmpty) {
      throw AuthException('用户名和密码不能为空');
    }

    throw AuthException('用户名或密码错误');
  }
}

class AuthException implements Exception {
  final String message;
  const AuthException(this.message);

  @override
  String toString() => message;
}
