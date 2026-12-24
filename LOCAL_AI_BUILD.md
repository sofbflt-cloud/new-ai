# Local AI Android build

The build always starts from the pinned original source:

`google-ai-edge/gallery` commit `8f9a716bf518fd67a0dc288293e71fbc55cdb625`.

The only build-time customizations are the Local AI application ID, display name, launcher icon and Hugging Face OAuth redirect scheme. Model catalog entries and app functionality are not rewritten.

## CI build

Run the GitHub Actions workflow:

`Local AI Android build`

It fetches upstream, applies `overlay/apply_customization.py`, syncs the clean Android source into this repository, executes `testDebugUnitTest`, assembles APK/AAB, verifies signing/package metadata, and installs/launches the APK on Android 14.

## Local build

Requirements: JDK 21, Android SDK/build tools used by the upstream project, Python 3.12 and Pillow.

```bash
git clone https://github.com/google-ai-edge/gallery.git
cd gallery
git checkout 8f9a716bf518fd67a0dc288293e71fbc55cdb625
python3 -m pip install Pillow
python3 /path/to/new-ai/overlay/apply_customization.py .
cd Android/src
./gradlew testDebugUnitTest assembleRelease bundleRelease
```

The script copies the unmodified upstream model catalog `1_0_25.json` to `1_0_52.json` without changing model definitions, so the app version lookup continues to work.

For gated Hugging Face models, configure the Hugging Face OAuth client ID and matching redirect URI in the upstream `ProjectConfig.kt` and app registration. Public models do not require those credentials.
