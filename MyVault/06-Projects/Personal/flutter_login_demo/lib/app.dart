import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'core/router/app_router.dart';
import 'theme/app_theme.dart';

/// 应用的根 Widget。
///
/// [ProviderScope] 是 Riverpod 状态管理的根节点——所有 [ref.watch]/[ref.read]
/// 调用都依赖它存在。它必须在 MaterialApp 的外层，否则 Provider 无法被
/// Widget 树中的子孙访问。
///
/// [MaterialApp.router] 而非 [MaterialApp]：因为路由使用 go_router，
/// 它通过 [routerConfig] 参数注入，接管整个导航逻辑（包括认证守卫）。
class LoginApp extends StatelessWidget {
  const LoginApp({super.key});

  @override
  Widget build(BuildContext context) {
    final router = createAppRouter();

    return ProviderScope(
      child: MaterialApp.router(
        title: '背单词',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.light,
        routerConfig: router,
      ),
    );
  }
}
