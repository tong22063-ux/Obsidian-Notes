/// 类型化 API 异常体系。
///
/// 使用 [sealed] 而非普通 class 的原因是：让 Dart 编译器在 switch
/// 表达式上做穷尽性检查——如果新增子类，所有 switch 都会编译报错，
/// 确保没有遗漏的异常处理分支。
sealed class ApiException implements Exception {
  final String message;
  const ApiException(this.message);

  @override
  String toString() => message;
}

/// 网络连接失败（超时、断网等）。
class NetworkException extends ApiException {
  const NetworkException([super.message = '网络连接失败，请检查网络']);
}

/// 认证失败——用户名或密码错误，对应 Bmob 错误码 207/210。
class UnauthorizedException extends ApiException {
  const UnauthorizedException([super.message = '用户名或密码错误']);
}

/// 冲突——用户名或邮箱已存在，对应 Bmob 错误码 202/203。
class ConflictException extends ApiException {
  const ConflictException([super.message = '该用户名已存在']);
}

/// 其它服务端错误。
class ServerException extends ApiException {
  const ServerException(super.message);
}
