sealed class ApiException implements Exception {
  final String message;
  const ApiException(this.message);

  @override
  String toString() => message;
}

class NetworkException extends ApiException {
  const NetworkException([super.message = '网络连接失败，请检查网络']);
}

class UnauthorizedException extends ApiException {
  const UnauthorizedException([super.message = '用户名或密码错误']);
}

class ConflictException extends ApiException {
  const ConflictException([super.message = '该用户名已存在']);
}

class ServerException extends ApiException {
  const ServerException(super.message);
}
