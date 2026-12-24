# Local AI build notes

- Application ID: com.mouhamed.localai
- Display name: Local AI
- Version: 1.0.40
- Compatible downloaded models run their inference on the device.
- Qwen3-0.6B is included as an additional downloadable LiteRT-LM model.
- Some gated model downloads may require a Hugging Face OAuth application. Configure the Client ID in Android/src/app/src/main/java/com/mouhamed/localai/common/ProjectConfig.kt and register com.mouhamed.localai:/oauth2redirect as its redirect URI.
- Keep the upstream Apache-2.0 license and copyright notices. Model weights have separate licenses.

Build from Android/src/ with ./gradlew assembleRelease bundleRelease.
