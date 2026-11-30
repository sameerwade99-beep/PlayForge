# PlayForge cloud build

The repository is intended to use GitHub Actions on `ubuntu-latest`.

## Workflows

- `ci.yml`: dependency resolution, formatting, static analysis, tests, and a debug APK.
- `release.yml`: manually triggered release validation and an **unsigned** release APK artifact.

## Important first-run note

The current source snapshot contains an Android placeholder directory rather than a complete
Flutter-generated Android Gradle project. The workflows generate the Android platform scaffold
on the runner when it is absent. This is a bootstrap measure; after the first successful run,
commit the generated Android project files to the repository so subsequent builds are fully
reproducible and reviewed.

## Signing

The release workflow intentionally does not sign the APK. Before distributing updateable
releases, choose and permanently retain the Android application ID and create a release signing
key. Store the key and passwords in GitHub Actions secrets, never in the repository. A future
signed-release workflow must verify that each APK is signed with the same certificate and has an increasing Android `versionCode`.

## Artifact retention

Build artifacts use short retention periods to limit Actions storage consumption. GitHub Releases
should be used for approved long-term releases after signing and device testing.
