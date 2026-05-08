class User {
  final String username;

  const User({required this.username});

  @override
  String toString() => 'User(username: $username)';

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is User && runtimeType == other.runtimeType && username == other.username;

  @override
  int get hashCode => username.hashCode;
}
