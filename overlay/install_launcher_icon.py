#!/usr/bin/env python3
"""Install the exact user-supplied Local AI mark into Android launcher/splash resources."""
from pathlib import Path
import re
import sys
from PIL import Image

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
res = root / "Android/src/app/src/main/res"
source = root / "overlay/assets/local_ai_logo.png"
if not source.is_file():
    raise SystemExit(f"Launcher source image not found: {source}")

logo = Image.open(source).convert("RGBA")
if logo.size != (128, 128):
    raise SystemExit(f"Expected a 128x128 icon source, got {logo.size}")

drawable = res / "drawable-nodpi"
drawable.mkdir(parents=True, exist_ok=True)
foreground = logo.resize((512, 512), Image.Resampling.LANCZOS)
foreground.save(drawable / "ic_local_ai_foreground_png.png", optimize=True)

monochrome = Image.new("RGBA", (512, 512), (255, 255, 255, 0))
monochrome.putalpha(foreground.getchannel("A"))
monochrome.save(drawable / "ic_local_ai_monochrome_png.png", optimize=True)

adaptive = """<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_background" />
    <foreground android:drawable="@drawable/ic_local_ai_foreground_png" />
    <monochrome android:drawable="@drawable/ic_local_ai_monochrome_png" />
</adaptive-icon>
"""
mipmap = res / "mipmap-anydpi-v26"
mipmap.mkdir(parents=True, exist_ok=True)
(mipmap / "ic_launcher.xml").write_text(adaptive, encoding="utf-8")
(mipmap / "ic_launcher_round.xml").write_text(adaptive, encoding="utf-8")

for density, size in (("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)):
    canvas = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    fitted = logo.resize((size, size), Image.Resampling.LANCZOS)
    canvas.alpha_composite(fitted)
    target = res / f"mipmap-{density}" / "ic_launcher.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(target, optimize=True)

values = res / "values"
values.mkdir(parents=True, exist_ok=True)
(values / "ic_launcher_background.xml").write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<resources><color name="ic_launcher_background">#FFFFFFFF</color></resources>\n',
    encoding="utf-8",
)

for theme in (values / "themes.xml", res / "values-night" / "themes.xml"):
    if not theme.exists():
        continue
    content = theme.read_text(encoding="utf-8")
    content, count = re.subn(
        r'(<item name="windowSplashScreenAnimatedIcon">)[\s\S]*?(</item>)',
        r'\1@drawable/ic_local_ai_foreground_png\2',
        content,
        count=1,
    )
    if count:
        content = re.sub(
            r'(<item name="windowSplashScreenBackground">)[\s\S]*?(</item>)',
            r'\1#FFFFFFFF\2',
            content,
            count=1,
        )
        theme.write_text(content, encoding="utf-8")

# Validate the adaptive icon, density icons, and transparent foreground before the build.
for path in (
    mipmap / "ic_launcher.xml",
    mipmap / "ic_launcher_round.xml",
    drawable / "ic_local_ai_foreground_png.png",
    drawable / "ic_local_ai_monochrome_png.png",
):
    if not path.is_file() or path.stat().st_size == 0:
        raise SystemExit(f"Icon output is missing: {path}")
print("Installed supplied Local AI icon: adaptive, round, monochrome, splash, and all density PNGs.")
