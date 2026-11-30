# Releasing Take One

Two channels only: **Google Play** (Android) and **GitHub Releases** (Windows zip and Android APK).

The version lives in one place, the `VERSION` file. Android's `versionCode` comes from it (1.2.3 becomes 10203), so
raise it before every Play upload.

## What is in this folder

| Path | For |
|---|---|
| `listing/en-US/` | Title, short and full description, ready to paste into the store listing |
| `graphics/icon-512.png`, `graphics/feature-1024x500.png` | Store icon and feature graphic. Sources in `graphics/src/`, rebuilt by `python play/render.py` |
| `graphics/screenshots/` | Phone screenshots, 1080 x 1920 |
| `data-safety.md` | Answers for Data safety, content rating, target audience and the other App content forms |
| `../PRIVACY.md` | The privacy policy. Its GitHub URL goes into Play Console |

## Build

```
python setup_models.py --phone        # once: the phone engine, about 125 MB
cd android
./gradlew bundleRelease assembleRelease
```

You get `android/app/build/outputs/bundle/release/app-release.aab` for Play, and
`android/app/build/outputs/apk/release/app-release.apk` for GitHub. Building needs JDK 17 and the Android SDK
(platform 36, build tools 36.0.0). Point `ANDROID_HOME` at the SDK, or put `sdk.dir=...` in `android/local.properties`.

Without an upload key the release is signed with your computer's debug key. That APK installs for testing, and Google
Play refuses it, so it cannot be uploaded by mistake.

## Steps only you can do

### 1. Google Play developer account

Create a **personal** account at play.google.com/console. There is a one-time registration fee (25 US dollars at the
time of writing) and an identity check. Pick the account email you are happy to show publicly.

### 2. Choose the package name

It is `app.takeone` in `android/app/build.gradle`. It can never change after the first upload, and it must not
already be taken on Play. Change it there before you build, if you want another.

### 3. Create the upload key

Do this once, keep the file and passwords safe, and never commit them (`android/.gitignore` already ignores them).

```
keytool -genkeypair -v -keystore takeone-upload.jks -alias upload -keyalg RSA -keysize 4096 -validity 10000
```

Then create `android/keystore.properties`:

```
storeFile=C:/path/to/takeone-upload.jks
storePassword=...
keyAlias=upload
keyPassword=...
```

Or set `TAKEONE_STORE_FILE`, `TAKEONE_STORE_PASSWORD`, `TAKEONE_KEY_ALIAS` and `TAKEONE_KEY_PASSWORD` instead.

### 4. Play App Signing

When you create the app in Play Console, accept **Play App Signing** with a key Google generates. Google then signs
what users download, and your upload key only proves uploads come from you. If the upload key is lost or leaked, you
can ask Google to reset it.

### 5. Store listing and App content

Paste the files in `listing/en-US/`, upload the graphics and screenshots, and fill in the forms from
`data-safety.md`. Replace `CONTACT_LINK` in `PRIVACY.md` and push it, so the privacy policy URL works.

### 6. Closed test: 12 testers for 14 days

New personal accounts must run a closed test with at least 12 testers who stay opted in for 14 days in a row
before production access can be requested.

1. Upload the AAB to an internal test first and install it yourself.
2. Create a closed testing track, add testers (an email list or a Google Group) and roll out the AAB.
3. Send testers the opt-in link. They install from Play and keep it installed for the 14 days.
4. Then apply for production access in Play Console and answer its questions about the test.

### 7. Production

Create a production release with the same AAB (or a newer one) and send it for review.

### 8. GitHub Release

Push a tag `v` + the version, for example `v1.0.0`. The workflow in `.github/workflows/release.yml` builds the
Windows zip, the APK and the AAB, and attaches them to a draft release for you to check and publish.

To sign the APK in the workflow, add these repository secrets: `TAKEONE_UPLOAD_KEY` (the `.jks` file, base64
encoded), `TAKEONE_STORE_PASSWORD`, `TAKEONE_KEY_ALIAS` and `TAKEONE_KEY_PASSWORD`. Without them the workflow builds a
debug-signed APK and says so in its file name.

Android developer verification: from 2026 in some countries, and everywhere from 2027, Android only installs apps
from outside Play when their package name is registered to a verified developer. Check the Android developer
verification page in Play Console and make sure `app.takeone` is registered with the certificate the GitHub APK is
signed with. An APK signed with your upload key cannot update an app installed from Play, and the reverse is also
true, so tell users to pick one source.
