import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Session 持久化管理。
///
/// 使用 [FlutterSecureStorage] 而非 [SharedPreferences] 的原因：
/// Session Token 等同于密码——持有它就能以用户身份调用 Bmob API。
/// FlutterSecureStorage 在 iOS 上使用 Keychain、Android 上使用
/// EncryptedSharedPreferences，数据在系统级加密存储中，即使设备被
/// root/越狱也难以读取。
class SessionManager {
  final FlutterSecureStorage _storage;

  SessionManager({FlutterSecureStorage? storage})
      : _storage = storage ?? const FlutterSecureStorage();

  static const _tokenKey = 'bmob_session_token';
  static const _userIdKey = 'bmob_user_id';
  static const _usernameKey = 'bmob_username';

  /// 登录/注册成功后同时写入三项。
  /// [Future.wait] 并发执行，比串行写入更快。
  Future<void> saveSession({
    required String sessionToken,
    required String objectId,
    required String username,
  }) async =>
      Future.wait([
        _storage.write(key: _tokenKey, value: sessionToken),
        _storage.write(key: _userIdKey, value: objectId),
        _storage.write(key: _usernameKey, value: username),
      ]);

  Future<String?> getSessionToken() => _storage.read(key: _tokenKey);
  Future<String?> getObjectId() => _storage.read(key: _userIdKey);
  Future<String?> getUsername() => _storage.read(key: _usernameKey);

  /// 登出时清除所有 session 数据。
  Future<void> clear() async => Future.wait([
        _storage.delete(key: _tokenKey),
        _storage.delete(key: _userIdKey),
        _storage.delete(key: _usernameKey),
      ]);
}
