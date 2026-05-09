/// Bmob 应用凭证 + API 端点常量。
///
/// 鉴权使用旧式简单 Header（X-Bmob-Application-Id + X-Bmob-REST-API-Key），
/// 无需 MD5 签名。
class AppConstants {
  AppConstants._();

  // 域名——Bmob SDK 默认值
  static const serverUrl = 'https://api.codenow.cn';

  // 凭据
  static const appId = '68eef5564b3d468dd9df766b329dc82e';
  static const restApiKey = '6798b509711fbfccee141f546cee3567';
}
