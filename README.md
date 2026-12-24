# Local AI

Local AI is a branded build of the official Google AI Edge Gallery Android application. The Android implementation is taken from the pinned upstream source commit:

- Upstream: https://github.com/google-ai-edge/gallery
- Upstream commit: `8f9a716bf518fd67a0dc288293e71fbc55cdb625`
- License: Apache-2.0

## What is customized

Only the application identity is customized:

- Display name: **Local AI**
- Application ID: `com.mouhamed.localai`
- Launcher icon: the Local AI icon in `overlay/assets/local-ai-icon-256.webp`
- Hugging Face OAuth redirect scheme: `com.mouhamed.localai`
- Android version: `1.0.52` (version code `87`)

The source's model manager, model catalog entries, download worker, chat, inference, system prompts, settings, speech/model language support and other demos are kept from the pinned upstream commit. The catalog is copied byte-for-value (JSON formatting normalized only) to `model_allowlists/1_0_52.json` because the upstream app selects its catalog by the app version.

No custom chat prompt, model redirects, alternate download worker, UI restyling, or machine-generated language resource layer is applied.

## Build and source synchronization

GitHub Actions:

1. Fetches the exact upstream commit above.
2. Applies the minimal Local AI identity layer.
3. Saves the refreshed Android source and matching upstream model catalog into this repository.
4. Runs the upstream unit tests and assembles the APK/AAB.
5. Verifies package metadata and signatures.
6. Installs and launches the APK on an Android 14 emulator.
7. Publishes the verified outputs as a GitHub Release.

The build workflow is `.github/workflows/local-ai-android.yml`.

## Android requirements

- Minimum Android version: 12 (API 31), as defined by upstream.
- Application ID: `com.mouhamed.localai`.
- Main implementation: Kotlin and Jetpack Compose.
- On-device inference runtime: LiteRT-LM.

## Language behavior

The pinned upstream snapshot contains its standard default UI string resources and its own speech/model language handling. It does not include separate Arabic and French UI resource directories. This build deliberately removes the previous machine-generated translation layer rather than shipping its inaccurate strings. Model response languages depend on the selected model.

## Model downloads

The official upstream catalog and download implementation are retained. Public models can be downloaded according to their upstream availability and device requirements. Models that require Hugging Face authentication still depend on a valid Hugging Face OAuth app configuration; the redirect scheme is branded for Local AI, but a client ID is not fabricated.

## Attribution

Google's source files and required copyright notices remain intact. The application is distributed under the applicable Apache-2.0 license. Third-party libraries and model weights retain their own licenses.
