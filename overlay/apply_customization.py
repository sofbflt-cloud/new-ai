#!/usr/bin/env python3
"""Minimal Local AI branding layer for the unmodified Google AI Edge Gallery source.

Only application identity, visible product naming, OAuth redirect identity and launcher art
are changed. Model management, downloads, chat, prompts, inference, settings and resources
remain sourced from the pinned upstream commit.
"""
from __future__ import annotations

import html
import re
import shutil
import sys
from pathlib import Path

UPSTREAM_COMMIT = "8f9a716bf518fd67a0dc288293e71fbc55cdb625"
NEW_APPLICATION_ID = "com.mouhamed.localai"
APP_VERSION = "1.0.52"
APP_VERSION_CODE = 87
UPSTREAM_MODEL_LIST_VERSION = "1_0_25"
MODEL_LIST_VERSION = APP_VERSION.replace(".", "_")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def set_string(xml: str, name: str, value: str) -> str:
    pattern = re.compile(
        r'(<string\b(?=[^>]*\bname="' + re.escape(name) + r'")[^>]*>)(.*?)(</string>)',
        re.DOTALL,
    )
    updated, count = pattern.subn(
        lambda match: match.group(1) + html.escape(value, quote=False) + match.group(3),
        xml,
        count=1,
    )
    if count != 1:
        raise RuntimeError(f"Required string resource '{name}' was not found exactly once.")
    return updated


def set_branding(root: Path) -> None:
    app = root / "Android/src/app"
    gradle_path = app / "build.gradle.kts"
    gradle = read(gradle_path)

    gradle, id_count = re.subn(
        r'applicationId\s*=\s*"[^"]+"',
        f'applicationId = "{NEW_APPLICATION_ID}"',
        gradle,
        count=1,
    )
    gradle, code_count = re.subn(
        r'versionCode\s*=\s*\d+',
        f"versionCode = {APP_VERSION_CODE}",
        gradle,
        count=1,
    )
    gradle, version_count = re.subn(
        r'versionName\s*=\s*"[^"]+"',
        f'versionName = "{APP_VERSION}"',
        gradle,
        count=1,
    )
    gradle, scheme_count = re.subn(
        r'(manifestPlaceholders\["appAuthRedirectScheme"\]\s*=\s*\n\s*)"[^"]+"',
        rf'\1"{NEW_APPLICATION_ID}"',
        gradle,
        count=1,
    )
    if (id_count, code_count, version_count, scheme_count) != (1, 1, 1, 1):
        raise RuntimeError(
            "Unexpected upstream Gradle layout: "
            f"applicationId={id_count}, versionCode={code_count}, "
            f"versionName={version_count}, redirectScheme={scheme_count}"
        )
    write(gradle_path, gradle)

    manifest_path = app / "src/main/AndroidManifest.xml"
    manifest = read(manifest_path)
    manifest = manifest.replace(
        'android:label="Edge Gallery"',
        'android:label="@string/app_name"',
        1,
    )
    manifest = manifest.replace(
        'android:scheme="com.google.ai.edge.gallery"',
        f'android:scheme="{NEW_APPLICATION_ID}"',
    )
    manifest = manifest.replace(
        'android:scheme="aiedgegallery"',
        'android:scheme="localai"',
    )

    # Remove the obsolete Google website deep-link filter only. Keep the app's own
    # local scheme and Hugging Face OAuth callback so model sign-in remains possible.
    marker = "developers.google.com/.well-known/assetlinks.json"
    start = manifest.find(marker)
    if start >= 0:
        comment_start = manifest.rfind("<!--", 0, start)
        filter_end = manifest.find("</intent-filter>", start)
        if comment_start < 0 or filter_end < 0:
            raise RuntimeError("Could not safely remove the obsolete Google web deep-link filter.")
        filter_end += len("</intent-filter>")
        manifest = manifest[:comment_start] + manifest[filter_end:]
    write(manifest_path, manifest)

    strings_path = app / "src/main/res/values/strings.xml"
    strings = read(strings_path)
    for name, value in {
        "app_name": "Local AI",
        "app_name_first_part": "Local",
        "app_name_second_part": "AI",
        "gallery_news_notification_title": "Local AI updates",
        "tos_dialog_title_app": "Welcome to Local AI",
    }.items():
        strings = set_string(strings, name, value)

    # Replace only upstream product-name references in the default UI strings.
    strings = strings.replace("Google AI Edge Gallery", "Local AI")
    strings = strings.replace("AI Edge Gallery", "Local AI")
    write(strings_path, strings)

    # Use a matching Hugging Face OAuth redirect scheme. The upstream Client ID remains
    # untouched; gated-model OAuth still requires the project's own Hugging Face app setup.
    project_config = (
        app
        / "src/main/java/com/google/ai/edge/gallery/common/ProjectConfig.kt"
    )
    project_text = read(project_config)
    project_text, redirect_count = re.subn(
        r'const val redirectUri = "[^"]+"',
        f'const val redirectUri = "{NEW_APPLICATION_ID}:/oauth2redirect"',
        project_text,
        count=1,
    )
    if redirect_count != 1:
        raise RuntimeError("Could not configure the upstream Hugging Face redirect URI.")
    write(project_config, project_text)


def set_launcher_icon(root: Path) -> None:
    from PIL import Image
    import io

    app_res = root / "Android/src/app/src/main/res"
    source = Path(__file__).resolve().parent / "assets" / "local-ai-icon-256.webp"
    if not source.is_file():
        raise RuntimeError(f"Local AI launcher icon is missing: {source}")

    with Image.open(source) as original:
        original.load()
        image = original.convert("RGBA")
        if image.width < 128 or image.height < 128:
            raise RuntimeError("Launcher icon must be at least 128x128 pixels.")
        output = io.BytesIO()
        image.save(output, format="PNG", optimize=True)
        png = output.getvalue()

    drawable = app_res / "drawable-nodpi"
    drawable.mkdir(parents=True, exist_ok=True)
    (drawable / "local_ai_icon.png").write_bytes(png)

    adaptive = """<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_background" />
    <foreground android:drawable="@drawable/local_ai_icon" />
</adaptive-icon>
"""
    for name in ("ic_launcher.xml", "ic_launcher_round.xml"):
        write(app_res / "mipmap-anydpi-v26" / name, adaptive)

    for density in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
        target = app_res / f"mipmap-{density}" / "ic_launcher.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(png)

    write(
        app_res / "values/ic_launcher_background.xml",
        """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="ic_launcher_background">#FFFFFFFF</color>
</resources>
""",
    )

    for relative in ("values/themes.xml", "values-night/themes.xml"):
        theme_path = app_res / relative
        if not theme_path.exists():
            continue
        theme = read(theme_path)
        theme, icon_count = re.subn(
            r'(<item name="windowSplashScreenAnimatedIcon">).*?(</item>)',
            r'\1@drawable/local_ai_icon\2',
            theme,
            count=1,
            flags=re.DOTALL,
        )
        if icon_count:
            theme = re.sub(
                r'(<item name="windowSplashScreenBackground">).*?(</item>)',
                r'\1#FFFFFFFF\2',
                theme,
                count=1,
                flags=re.DOTALL,
            )
        write(theme_path, theme)


def prepare_versioned_model_catalog(root: Path) -> None:
    """Mirror the untouched upstream catalog under the rebranded app version.

    The upstream model manager requests model_allowlists/<BuildConfig.VERSION_NAME>.json.
    The branding-only build must keep that lookup working without rewriting any model entry.
    """
    catalog_dir = root / "model_allowlists"
    source = catalog_dir / f"{UPSTREAM_MODEL_LIST_VERSION}.json"
    destination = catalog_dir / f"{MODEL_LIST_VERSION}.json"
    if not source.is_file():
        raise RuntimeError(f"Upstream model catalog not found: {source}")

    import json

    raw = read(source)
    normalized = re.sub(r",\s*([}\]])", r"\1", raw)
    parsed = json.loads(normalized)
    if not isinstance(parsed.get("models"), list) or not parsed["models"]:
        raise RuntimeError("Upstream model catalog is empty or malformed.")
    # Normalize upstream JSON formatting only; preserve every model URL, requirement and value.
    write(destination, json.dumps(parsed, ensure_ascii=False, indent=2) + chr(10))


def verify_branding_only(root: Path) -> None:
    app = root / "Android/src/app"
    gradle = read(app / "build.gradle.kts")
    manifest = read(app / "src/main/AndroidManifest.xml")
    strings = read(app / "src/main/res/values/strings.xml")
    manager = read(
        app / "src/main/java/com/google/ai/edge/gallery/ui/modelmanager/ModelManagerViewModel.kt"
    )
    downloader = read(
        app / "src/main/java/com/google/ai/edge/gallery/worker/DownloadWorker.kt"
    )
    chat = read(
        app / "src/main/java/com/google/ai/edge/gallery/customtasks/agentchat/AgentChatViewModel.kt"
    )

    checks = {
        "custom application ID": f'applicationId = "{NEW_APPLICATION_ID}"' in gradle,
        "version name": f'versionName = "{APP_VERSION}"' in gradle,
        "version code": f"versionCode = {APP_VERSION_CODE}" in gradle,
        "visible app name": '<string name="app_name" translatable="false">Local AI</string>' in strings,
        "launcher label": 'android:label="@string/app_name"' in manifest,
        "upstream model manager": "ALLOWLIST_BASE_URL" in manager,
        "upstream download worker": "openDownloadConnection" in downloader,
        "upstream agent chat": "class AgentChatViewModel" in chat,
        "versioned upstream model catalog": (root / "model_allowlists" / f"{MODEL_LIST_VERSION}.json").is_file(),
        "launcher icon": (app / "src/main/res/drawable-nodpi/local_ai_icon.png").is_file(),
    }
    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        raise RuntimeError("Branding validation failed: " + ", ".join(failed))


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_customization.py /path/to/upstream/gallery")
    root = Path(sys.argv[1]).resolve()
    app = root / "Android/src/app"
    if not (app / "build.gradle.kts").is_file():
        raise SystemExit(f"Android source not found under {root}")

    set_branding(root)
    set_launcher_icon(root)
    prepare_versioned_model_catalog(root)
    verify_branding_only(root)
    print(
        f"Original upstream source {UPSTREAM_COMMIT} branded as Local AI "
        f"{APP_VERSION}; core functionality was not patched."
    )


if __name__ == "__main__":
    main()
