import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:flutter_login_demo/app.dart';

void main() {
  group('LoginPage', () {
    testWidgets('显示登录表单', (WidgetTester tester) async {
      await tester.pumpWidget(const LoginApp());
      await tester.pumpAndSettle();

      // 验证标题存在
      expect(find.text('用户登录'), findsOneWidget);
      // 验证表单字段存在
      expect(find.text('用户名'), findsOneWidget);
      expect(find.text('密码'), findsOneWidget);
      // 验证登录按钮存在
      expect(find.text('登录'), findsOneWidget);
      // 验证提示文字
      expect(find.text('欢迎回来'), findsOneWidget);
    });

    testWidgets('空表单提交显示验证错误', (WidgetTester tester) async {
      await tester.pumpWidget(const LoginApp());
      await tester.pumpAndSettle();

      // 直接点登录按钮
      await tester.tap(find.text('登录'));
      await tester.pumpAndSettle();

      // 验证错误提示
      expect(find.text('请输入用户名'), findsOneWidget);
      expect(find.text('请输入密码'), findsOneWidget);
    });

    testWidgets('用户名少于3个字符显示验证错误', (WidgetTester tester) async {
      await tester.pumpWidget(const LoginApp());
      await tester.pumpAndSettle();

      // 输入短用户名
      await tester.enterText(find.byType(TextFormField).first, 'ab');
      await tester.tap(find.text('登录'));
      await tester.pumpAndSettle();

      expect(find.text('用户名至少 3 个字符'), findsOneWidget);
    });

    testWidgets('密码少于6个字符显示验证错误', (WidgetTester tester) async {
      await tester.pumpWidget(const LoginApp());
      await tester.pumpAndSettle();

      // 输入短密码
      await tester.enterText(find.byType(TextFormField).last, '12345');
      await tester.tap(find.text('登录'));
      await tester.pumpAndSettle();

      expect(find.text('密码至少 6 个字符'), findsOneWidget);
    });
  });
}
