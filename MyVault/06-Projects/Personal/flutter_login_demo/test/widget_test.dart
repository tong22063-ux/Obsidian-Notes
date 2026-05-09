import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:flutter_login_demo/features/auth/login/login_page.dart';

MaterialApp _app(Widget page) => MaterialApp(home: page);

void main() {
  group('LoginPage', () {
    testWidgets('显示登录表单', (WidgetTester tester) async {
      await tester.pumpWidget(_app(const LoginPage()));
      await tester.pumpAndSettle();

      expect(find.text('用户登录'), findsOneWidget);
      expect(find.text('登录以继续学习'), findsOneWidget);
      expect(find.text('登录'), findsOneWidget);
      expect(find.text('没有账号？立即注册'), findsOneWidget);
    });

    testWidgets('空表单提交显示验证错误', (WidgetTester tester) async {
      await tester.pumpWidget(_app(const LoginPage()));
      await tester.pumpAndSettle();

      await tester.tap(find.text('登录'));
      await tester.pumpAndSettle();

      expect(find.text('请输入用户名'), findsOneWidget);
      expect(find.text('请输入密码'), findsOneWidget);
    });

    testWidgets('用户名少于3个字符显示验证错误',
        (WidgetTester tester) async {
      await tester.pumpWidget(_app(const LoginPage()));
      await tester.pumpAndSettle();

      await tester.enterText(find.byType(TextFormField).first, 'ab');
      await tester.tap(find.text('登录'));
      await tester.pumpAndSettle();

      expect(find.text('用户名至少 3 个字符'), findsOneWidget);
    });

    testWidgets('密码少于6个字符显示验证错误',
        (WidgetTester tester) async {
      await tester.pumpWidget(_app(const LoginPage()));
      await tester.pumpAndSettle();

      await tester.enterText(find.byType(TextFormField).last, '12345');
      await tester.tap(find.text('登录'));
      await tester.pumpAndSettle();

      expect(find.text('密码至少 6 个字符'), findsOneWidget);
    });
  });
}
