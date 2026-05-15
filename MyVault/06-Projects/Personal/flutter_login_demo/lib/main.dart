import 'package:flutter/material.dart';

import 'app.dart';

/// 应用入口。
///
/// [WidgetsFlutterBinding.ensureInitialized] 必须在 [runApp] 之前调用，
/// 因为后续代码会在初始化阶段读取 flutter_secure_storage（通过
/// go_router 的 redirect 守卫）——那些插件需要 Flutter Engine 已就绪。
void main() {
  WidgetsFlutterBinding.ensureInitialized();//
  runApp(const LoginApp());
}
