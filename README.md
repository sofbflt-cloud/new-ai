# Local AI

**Local AI** is a rebranded Android application for discovering, downloading, and running compatible generative AI models directly on the device.

## Features

- On-device text chat and prompt experiments.
- Model library, downloads, and device performance benchmarks.
- Image, audio, and other demos supported by the device and selected model.
- Agent Skills and local device-action demonstrations.
- Full-screen Settings and About page with developer contact links.
- Qwen3-0.6B added to the downloadable LiteRT-LM model catalog.

## Android app

- Display name: Local AI
- Application ID: com.mouhamed.localai
- Version: 1.0.51
- Minimum Android version: 12
- Main code: Kotlin + Jetpack Compose
- Inference runtime: LiteRT-LM

## Build

GitHub Actions imports the upstream source, applies the Local AI customizations, builds a release APK and App Bundle, validates the package metadata and signature, installs the APK on an Android 14 emulator, uploads the verified outputs, and publishes them as a GitHub Release.

Manual build (Android SDK and JDK 21 required):

```bash
cd Android/src
./gradlew assembleDebug
```

See [LOCAL_AI_BUILD.md](LOCAL_AI_BUILD.md) for setup notes. Some gated model downloads may require a Hugging Face OAuth app. Public models such as Qwen3-0.6B do not require a manually entered access token.

## Developer

- محمد
- Telegram: [@mouhamed_ma](https://t.me/mouhamed_ma)
- Channel: [illctil](https://t.me/illctil)

## Attribution and licensing

This project is a customized build derived from the upstream Android application and is distributed under the Apache-2.0 license. Required upstream copyright and license notices are retained. Third-party libraries and model weights have their own licenses; review the license for each model before use.
