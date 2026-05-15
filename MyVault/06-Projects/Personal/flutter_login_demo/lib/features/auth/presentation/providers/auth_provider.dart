import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../data/auth_repository.dart';
import '../../domain/user.dart';
import '../../../../core/session/session_manager.dart';

/// 认证状态机。
///
/// ## 为什么用 StateNotifier 而不是 ChangeNotifier？
///
/// StateNotifier 是 Riverpod 官方推荐的不可变状态管理：
/// - 状态是不可变的 [AuthState]，每次变更都是新对象 → 不会有
///   意外修改问题
/// - [ref.watch] 自动按需重建 UI，性能优于在 [ChangeNotifier] 中
///   手写 [addListener]
/// - 测试友好——没有 BuildContext 依赖
///
/// ## 状态流转
///
/// ```
/// initial ──(checkSession)──> authenticated ──(logout)──> unauthenticated
///    │                            │
///    └──(checkSession)──> unauthenticated
///    │
///    └──(login/register start)──> loading ──(success)──> authenticated
///                                    └──(failure)──> unauthenticated
/// ```
enum AuthStatus { initial, authenticated, unauthenticated, loading }

class AuthState {
  final AuthStatus status;
  final User? user;
  final String? error;

  const AuthState({
    this.status = AuthStatus.initial,
    this.user,
    this.error,
  });

  /// [copyWith] 的特殊规则：
  /// - [clearError] = true → 强制将 error 置 null（用于登录开始前清除上次错误）
  /// - [clearUser] = true → 强制将 user 置 null（登出时使用）
  AuthState copyWith({
    AuthStatus? status,
    User? user,
    String? error,
    bool clearError = false,
    bool clearUser = false,
  }) =>
      AuthState(
        status: status ?? this.status,
        user: clearUser ? null : user ?? this.user,
        error: clearError ? null : error ?? this.error,
      );
}

/// 认证逻辑的 Riverpod Notifier。
///
/// 这是整个认证流的核心——所有认证操作（登录、注册、登出、session 检查）
/// 都通过这里，确保状态始终一致。
class AuthNotifier extends StateNotifier<AuthState> {
  final AuthRepository _repo;
  final SessionManager _session;

  AuthNotifier({AuthRepository? repo, SessionManager? session})
      : _repo = repo ?? AuthRepository(),
        _session = session ?? SessionManager(),
        super(const AuthState());

  /// App 启动时检查是否有有效 session。
  ///
  /// 这在两个地方被调用：
  /// 1. [LoginPage.initState]——首次进入时
  /// 2. go_router 的 redirect 守卫——每次路由变更时
  Future<void> checkSession() async {
    final token = await _session.getSessionToken();
    final objectId = await _session.getObjectId();
    final username = await _session.getUsername();

    if (token == null || objectId == null || username == null) {
      state = const AuthState(status: AuthStatus.unauthenticated);
      return;
    }

    final valid = await _repo.checkSession(objectId);
    if (valid) {
      state = AuthState(
        status: AuthStatus.authenticated,
        user: User(username: username, objectId: objectId, sessionToken: token),
      );
    } else {
      await _session.clear();
      state = const AuthState(status: AuthStatus.unauthenticated);
    }
  }

  /// 登录成功 → 持久化 session → 状态切换为 authenticated。
  Future<void> login(String username, String password) async {
    state = state.copyWith(status: AuthStatus.loading, clearError: true);
    try {
      final user = await _repo.login(username, password);
      await _session.saveSession(
        sessionToken: user.sessionToken,
        objectId: user.objectId,
        username: user.username,
      );
      state = AuthState(status: AuthStatus.authenticated, user: user);
    } on Exception catch (e) {
      state = AuthState(status: AuthStatus.unauthenticated, error: e.toString());
    }
  }

  /// 注册成功 → 状态回到 unauthenticated（让用户去登录）。
  Future<void> register(String username, String password) async {
    state = state.copyWith(status: AuthStatus.loading, clearError: true);
    try {
      await _repo.register(username: username, password: password);
      state = state.copyWith(status: AuthStatus.unauthenticated, clearError: true);
    } on Exception catch (e) {
      state = AuthState(status: AuthStatus.unauthenticated, error: e.toString());
    }
  }

  /// 登出 → 清除本地 session → 状态切换到 unauthenticated。
  Future<void> logout() async {
    await _session.clear();
    state = const AuthState(status: AuthStatus.unauthenticated);
  }

  void clearError() => state = state.copyWith(clearError: true);
}

/// 全局唯一的认证 Provider。
///
/// 任何需要读取或操作认证状态的 Widget 都通过这个 Provider 访问——
/// [ref.watch(authProvider)] 读取状态并自动响应变更，
/// [ref.read(authProvider.notifier)] 获取 [AuthNotifier] 实例执行操作。
final authProvider = StateNotifierProvider<AuthNotifier, AuthState>((ref) {
  return AuthNotifier();
});
