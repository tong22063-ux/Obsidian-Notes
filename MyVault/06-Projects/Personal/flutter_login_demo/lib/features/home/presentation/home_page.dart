import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../theme/app_theme.dart';
import '../../auth/domain/user.dart';
import '../../auth/presentation/providers/auth_provider.dart';

/// 登录后主页。
///
/// ## 为什么用 [ConsumerWidget] 而不是 [ConsumerStatefulWidget]？
///
/// 主页不需要 [initState] 做初始化——User 数据通过 go_router 的
/// [state.extra] 传入，登出操作通过按钮点击触发。没有需要在生命周期
/// 中启动的异步任务，所以 [ConsumerWidget] 足够。
///
/// ## User 数据从哪来？
///
/// 通过 go_router 的 [GoRouterState.extra] 传递。路由守卫
/// [_authGuard] 验证 session 有效后才放行，确保这里的 User
/// 对应一个真实有效的服务端 session。
class HomePage extends ConsumerWidget {
  final User user;

  const HomePage({super.key, required this.user});

  Future<void> _logout(BuildContext context, WidgetRef ref) async {
    await ref.read(authProvider.notifier).logout();
    if (!context.mounted) return;
    context.go('/login');
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('背单词'),
        actions: [
          IconButton(
            icon: const Icon(Icons.logout, color: Color(0xFFAFAFAF)),
            tooltip: '退出',
            onPressed: () => _logout(context, ref),
          ),
        ],
      ),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(28),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 400),
              child: Column(
                children: [
                  const SizedBox(height: 16),
                  Container(
                    width: 96,
                    height: 96,
                    decoration: BoxDecoration(
                      color: AppTheme.primaryGreen.withAlpha(25),
                      shape: BoxShape.circle,
                    ),
                    alignment: Alignment.center,
                    child: Text(
                      user.username[0].toUpperCase(),
                      style: const TextStyle(
                          fontSize: 36,
                          fontWeight: FontWeight.w800,
                          color: AppTheme.primaryGreen),
                    ),
                  ),
                  const SizedBox(height: 16),
                  Text(
                    '你好，${user.username}！',
                    style: Theme.of(context).textTheme.headlineSmall,
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '准备好学习了吗？',
                    style: Theme.of(context).textTheme.bodyMedium,
                  ),
                  const SizedBox(height: 36),
                  _StreakCard(),
                  const SizedBox(height: 16),
                  _ComingSoonCard(),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _StreakCard extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        color: AppTheme.primaryGreen,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Column(
        children: [
          const Icon(Icons.local_fire_department,
              color: Colors.white, size: 40),
          const SizedBox(height: 8),
          Text(
            '0',
            style: Theme.of(context).textTheme.headlineLarge?.copyWith(
                  color: Colors.white,
                  fontSize: 40,
                ),
          ),
          const SizedBox(height: 4),
          const Text(
            '连续打卡天数',
            style: TextStyle(
                color: Colors.white70,
                fontSize: 14,
                fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 16),
          ElevatedButton(
            onPressed: () {},
            style: ElevatedButton.styleFrom(
              backgroundColor: Colors.white,
              foregroundColor: AppTheme.primaryGreen,
              minimumSize: const Size(double.infinity, 48),
              shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14)),
            ),
            child: const Text('开始学习'),
          ),
        ],
      ),
    );
  }
}

class _ComingSoonCard extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: const Color(0xFFE8E8E8)),
      ),
      child: const Row(
        children: [
          _FeatureIcon(
              color: Color(0xFFFFF3E0),
              icon: Icons.school,
              iconColor: Color(0xFFFF9800)),
          SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('单词学习',
                    style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w700,
                        color: Color(0xFF1A1A1A))),
                SizedBox(height: 2),
                Text('即将上线，敬请期待',
                    style:
                        TextStyle(fontSize: 13, color: Color(0xFF999999))),
              ],
            ),
          ),
          Icon(Icons.chevron_right, color: Color(0xFFCCCCCC)),
        ],
      ),
    );
  }
}

class _FeatureIcon extends StatelessWidget {
  final Color color;
  final IconData icon;
  final Color iconColor;
  const _FeatureIcon(
      {required this.color, required this.icon, required this.iconColor});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 48,
      height: 48,
      decoration: BoxDecoration(
        color: color,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Icon(icon, color: iconColor, size: 24),
    );
  }
}
