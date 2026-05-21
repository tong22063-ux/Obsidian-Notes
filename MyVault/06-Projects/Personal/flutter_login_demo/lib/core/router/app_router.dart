import 'package:go_router/go_router.dart';
import 'package:flutter/material.dart';

import '../../core/session/session_manager.dart';
import '../../features/auth/data/auth_repository.dart';
import '../../features/auth/domain/user.dart';
import '../../features/auth/presentation/login/login_page.dart';
import '../../features/auth/presentation/register/register_page.dart';
import '../../features/home/presentation/home_page.dart';

final _rootNavigatorKey = GlobalKey<NavigatorState>();

/// 创建应用路由。
///
/// ## 为什么用 go_router 而非 Navigator.push？
///
/// go_router 支持声明式 redirect 守卫——当用户直接访问 `/home` 但没有有效
/// session 时，自动跳转到 `/login`。如果用 Navigator.push，这个检查需要
/// 在每个页面手动调用，容易遗漏。
///
/// ## 认证守卫 [_authGuard] 的执行时机
///
/// 每次路由变更都会触发 redirect，包括：
/// - App 启动时（检查是否有有效 session → 决定首页还是登录页）
/// - 手动导航时（如退出登录后立即跳转）
/// - 用户在地址栏直接输入 `/home` 时
///
/// ## User 对象如何传递到 HomePage？
///
/// 通过 [GoRouterState.extra]——这是一个 deliberately 不序列化的通道，
/// 适合传递不可变数据对象。[extra] 不会被 URL 编码，所以不会泄露敏感
/// 信息到浏览器地址栏。
/// //解释一下
GoRouter createAppRouter() {
  return GoRouter(
    navigatorKey: _rootNavigatorKey,// 注
    initialLocation: '/login',
    redirect: _authGuard,//
    routes: [
      GoRoute(
        path: '/login',
        builder: (context, state) => const LoginPage()
      ),
      GoRoute(
        path: '/register',
        builder: (context, state) => const RegisterPage(),
      ),
      GoRoute(
        path: '/home',
        builder: (context, state) {
          final user = state.extra as User;
          return HomePage(user: user);
        },
      ),
    ],
  );
}

/// 认证守卫——每次路由变更时检查 session 是否有效。
///
/// 返回 `null` = 放行当前路由。
/// 返回 `'/login'` = 重定向到登录页。
///
/// 不只是检查本地是否有 token，还会调 Bmob API 验证 session 是否过期——
/// 因为本地 token 可能被服务端失效（密码被改、账号被删等）。
Future<String?> _authGuard(BuildContext context, GoRouterState state) async {
  final isLoggingIn = state.matchedLocation == '/login' ||
      state.matchedLocation == '/register';
  if (isLoggingIn) return null;

  final session = SessionManager();
  final token = await session.getSessionToken();
  final objectId = await session.getObjectId();

  if (token == null || objectId == null) return '/login';

  final valid = await AuthRepository().checkSession(objectId);
  if (!valid) {
    await session.clear();
    return '/login';
  }

  return null;
}
