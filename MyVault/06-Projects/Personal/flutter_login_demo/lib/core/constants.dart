/// Bmob 后端云的应用凭证。
///
/// 这些值在 [bmobapp.com](https://www.bmobapp.com) 控制台的
/// "应用密钥" 页面获取。开发版 500 DAU 以内免费，无需信用卡。
///
/// [serverUrl] 是 Bmob SDK 默认的 REST API 域名（通过逆向
/// pub.dev 上的 bmob_plugin 源码确认），不是用户自定义域名。
class AppConstants {
  AppConstants._();

  static const serverUrl = 'https://api.codenow.cn';

  static const appId = '68eef5564b3d468dd9df766b329dc82e';
  static const restApiKey = '6798b509711fbfccee141f546cee3567';
}
