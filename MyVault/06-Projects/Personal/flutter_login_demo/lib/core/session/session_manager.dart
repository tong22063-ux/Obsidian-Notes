import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// 管理用户 session 的持久化存储。
class SessionManager {
  final FlutterSecureStorage _storage;

  SessionManager({FlutterSecureStorage? storage})
      : _storage = storage ?? const FlutterSecureStorage();

  static const _tokenKey = 'bmob_session_token';
  static const _userIdKey = 'bmob_user_id';
  static const _usernameKey = 'bmob_username';

  Future<void> saveSession({
    required String sessionToken,
    required String objectId,
    required String username,
  }) async {
    await Future.wait([
      _storage.write(key: _tokenKey, value: sessionToken),
      _storage.write(key: _userIdKey, value: objectId),
      _storage.write(key: _usernameKey, value: username),
    ]);
  }

  Future<String?> getSessionToken() => _storage.read(key: _tokenKey);
  Future<String?> getObjectId() => _storage.read(key: _userIdKey);
  Future<String?> getUsername() => _storage.read(key: _usernameKey);

  Future<void> clear() async {
    await Future.wait([
      _storage.delete(key: _tokenKey),
      _storage.delete(key: _userIdKey),
      _storage.delete(key: _usernameKey),
    ]);
  }
}
