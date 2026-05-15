import 'package:freezed_annotation/freezed_annotation.dart';

part 'user.freezed.dart';
part 'user.g.dart';

/// 用户领域模型。
///
/// ## 为什么用 freezed？
///
/// freezed 自动生成：
/// - `==` / `hashCode`（值相等而非引用相等）
/// - `copyWith`（不可变修改）
/// - JSON 序列化（`fromJson`/`toJson`）
///
/// 手写这些代码无聊且容易出错（尤其是 copyWith 和 equality），
/// freezed 让模型定义变成单一声明。
@freezed
class User with _$User {
  const factory User({
    required String username,
    required String objectId,
    required String sessionToken,
  }) = _User;

  factory User.fromJson(Map<String, dynamic> json) => _$UserFromJson(json);

  /// Bmob API 返回的 JSON 字段名与 User 模型一致（都是 camelCase），
  /// 所以 [fromBmob] 和 [fromJson] 逻辑几乎相同。
  ///
  /// 保留两个工厂方法的原因是：未来如果需要做字段名映射
  ///（如 Bmob 升级 API 后字段名变了），可以只改 [fromBmob]，
  /// 不影响其它 JSON 数据源。
  factory User.fromBmob(Map<String, dynamic> json) {
    return User(
      username: json['username'] as String? ?? '',
      objectId: json['objectId'] as String? ?? '',
      sessionToken: json['sessionToken'] as String? ?? '',
    );
  }
}
