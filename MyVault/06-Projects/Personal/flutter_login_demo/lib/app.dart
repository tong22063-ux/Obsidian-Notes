import 'package:flutter/material.dart';

import 'core/api/api_exception.dart';
import 'core/session/session_manager.dart';
import 'features/auth/auth_service.dart';
import 'features/auth/login/login_page.dart';
import 'features/home/home_page.dart';
import 'models/user.dart';
import 'theme/app_theme.dart';

class LoginApp extends StatelessWidget {
  const LoginApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: '背单词',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      home: const _SplashGate(),
    );
  }
}

class _SplashGate extends StatefulWidget {
  const _SplashGate();

  @override
  State<_SplashGate> createState() => _SplashGateState();
}

class _SplashGateState extends State<_SplashGate> {
  Widget? _initialRoute;

  @override
  void initState() {
    super.initState();
    _checkSession();
  }

  Future<void> _checkSession() async {
    final session = SessionManager();
    final token = await session.getSessionToken();
    final objectId = await session.getObjectId();

    if (token == null || objectId == null) {
      if (!mounted) return;
      setState(() => _initialRoute = const LoginPage());
      return;
    }

    try {
      final valid = await AuthService().checkSession(objectId, token);
      if (!mounted) return;
      if (valid) {
        final username = await session.getUsername();
        setState(() => _initialRoute = HomePage(
              user: User(
                username: username ?? '',
                objectId: objectId,
                sessionToken: token,
              ),
            ));
      } else {
        await session.clear();
        setState(() => _initialRoute = const LoginPage());
      }
    } on ApiException {
      await session.clear();
      if (!mounted) return;
      setState(() => _initialRoute = const LoginPage());
    }
  }

  @override
  Widget build(BuildContext context) {
    return _initialRoute ??
        Scaffold(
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
