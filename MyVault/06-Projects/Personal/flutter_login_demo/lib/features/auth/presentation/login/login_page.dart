import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../theme/app_theme.dart';
import '../providers/auth_provider.dart';
import 'login_form.dart';

/// 登录页面。
///
/// ## 为什么用 [ConsumerStatefulWidget] 而不是普通 StatefulWidget？
///
/// 需要在 [initState] 中调 [ref.read] 来触发 session 检查，
/// 也需要在 [build] 中用 [ref.watch] 响应认证状态变化。
/// [ConsumerStatefulWidget] 同时支持这两点。
///
/// ## [initState] 中的 [Future.microtask]
///
/// [checkSession] 是异步的（读本地存储 + 调 Bmob API），
/// 不能在 [initState] 中直接 await——[initState] 是同步方法。
/// [Future.microtask] 将异步任务推迟到当前帧构建完成后执行，
/// 这是 Flutter 中在 [initState] 启动异步操作的惯用写法。
class LoginPage extends ConsumerStatefulWidget {
  const LoginPage({super.key});

  @override
  ConsumerState<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends ConsumerState<LoginPage> {
  @override
  void initState() {
    super.initState();
    Future.microtask(() => ref.read(authProvider.notifier).checkSession());
  }

  Future<void> _handleLogin(String username, String password) async {
    await ref.read(authProvider.notifier).login(username, password);
    if (!mounted) return;
    final authState = ref.read(authProvider);
    if (authState.status == AuthStatus.authenticated && authState.user != null) {
      context.go('/home', extra: authState.user);
    }
  }

  void _navigateToRegister() => context.push('/register');

  @override
  Widget build(BuildContext context) {
    final authState = ref.watch(authProvider);

    if (authState.status == AuthStatus.initial) {
      return const _SplashWidget();
    }

    // 已认证时通过 addPostFrameCallback 跳转——不能在 build 中
    // 直接调 context.go()，否则会触发 "setState during build" 错误。
    if (authState.status == AuthStatus.authenticated &&
        authState.user != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) context.go('/home', extra: authState.user);
      });
      return const _SplashWidget();
    }

    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: 28, vertical: 24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 400),
              child: Column(
                children: [
                  const SizedBox(height: 32),
                  Container(
                    width: 120,
                    height: 120,
                    decoration: BoxDecoration(
                      color: AppTheme.primaryGreen.withAlpha(25),
                      shape: BoxShape.circle,
                    ),
                    child: const Icon(
                      Icons.menu_book_rounded,
                      size: 56,
                      color: AppTheme.primaryGreen,
                    ),
                  ),
                  const SizedBox(height: 24),
                  Text(
                    '背单词',
                    style: Theme.of(context).textTheme.headlineLarge,
                  ),
                  const SizedBox(height: 8),
                  Text(
                    '每天进步一点点',
                    style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                          fontSize: 16,
                        ),
                  ),
                  const SizedBox(height: 40),
                  LoginForm(
                    onSubmit: _handleLogin,
                    isLoading: authState.status == AuthStatus.loading,
                  ),
                  if (authState.error != null) ...[
                    const SizedBox(height: 16),
                    _ErrorBanner(message: authState.error!),
                  ],
                  const SizedBox(height: 20),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Text(
                        '还没有账号？',
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                      TextButton(
                        onPressed:
                            authState.status == AuthStatus.loading
                                ? null
                                : _navigateToRegister,
                        child: const Text(
                          '注册',
                          style: TextStyle(
                            color: AppTheme.primaryGreen,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// 启动闪屏。
class _SplashWidget extends StatelessWidget {
  const _SplashWidget();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.menu_book,
              size: 64,
              color: Theme.of(context).colorScheme.primary,
            ),
            const SizedBox(height: 16),
            const CircularProgressIndicator(),
          ],
        ),
      ),
    );
  }
}

/// 错误提示横幅。
class _ErrorBanner extends StatelessWidget {
  final String message;
  const _ErrorBanner({required this.message});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: const Color(0xFFFFF3F3),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        children: [
          const Icon(Icons.error_outline, color: Color(0xFFE53935), size: 20),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              message,
              style: const TextStyle(color: Color(0xFFC62828), fontSize: 14),
            ),
          ),
        ],
      ),
    );
  }
}
