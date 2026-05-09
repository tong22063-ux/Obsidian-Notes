class User {
  final String username;
  final String objectId;
  final String sessionToken;

  const User({
    required this.username,
    required this.objectId,
    required this.sessionToken,
  });

  factory User.fromBmob(Map<String, dynamic> json) {
    return User(
      username: json['username'] as String? ?? '',
      objectId: json['objectId'] as String? ?? '',
      sessionToken: json['sessionToken'] as String? ?? '',
    );
  }
}
