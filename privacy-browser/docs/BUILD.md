# Build

## Requirements

JDK 21, about 6 GB of free disk space, and the Android SDK with these packages:

```bash
sdkmanager "platform-tools" "platforms;android-37.2" "build-tools;37.0.0"
```

Set `ANDROID_HOME` to the SDK folder. The engine is downloaded ready-built from maven.mozilla.org.

## Signing key

A release build needs a key. Create it once and keep it safe: Android only accepts an update signed with the same key.

```bash
keytool -genkeypair -keystore facet-release.jks -alias facet -keyalg RSA -keysize 4096 -validity 10000
```

Then create `keystore.properties` next to `settings.gradle.kts`. Git ignores both files.

```properties
storeFile=facet-release.jks
storePassword=...
keyAlias=facet
keyPassword=...
```

## Commands

```bash
./gradlew :app:testArm64DebugUnitTest    # logic tests
./gradlew :app:assembleArm64Release      # APK for phones
./gradlew :app:assembleX64Release        # APK for the emulator
adb install -r app/build/outputs/apk/arm64/release/app-arm64-release.apk
```

## Updating the engine

Change `geckoVersion` in `app/build.gradle.kts` to the newest one on <https://maven.mozilla.org/maven2/org/mozilla/geckoview/geckoview-omni-arm64-v8a/maven-metadata.xml>, raise `versionCode`, then run the tests in [TESTING.md](TESTING.md). User agents follow the engine version by themselves.

## Why there is no Chromium build

The specification asks for Chromium build instructions only if Chromium has to be modified. It does not: GeckoView supplies the needed controls. Building Chromium for Android was not attempted here, so this document does not offer commands for it. The official guide is <https://chromium.googlesource.com/chromium/src/+/main/docs/android_build_instructions.md>. It needs a Linux machine, roughly 100 GB of disk space and many hours.
