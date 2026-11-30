# Release and in-place update policy

- Keep the Android `applicationId` stable after first release.
- Keep the same release signing key; securely back it up and never commit it.
- Increment the build number (`+N`) for every release.
- Use database migrations; never clear app data during updates.
- Before release run `flutter pub get`, `dart format`, `flutter analyze`, `flutter test`, and a release build.
- Test installing the new APK over the previous signed APK without uninstalling.
- Verify data retention, package identity, signing certificate, app launch, and core flows.
- Report known issues honestly. Never claim tests passed if they were not run.
