#!/usr/bin/env python3
"""Fill Arabic and French Android resources from the complete English resource set."""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from xml.sax.saxutils import escape

MARKER_RE = re.compile(r"ZXQITEM(\d{6})QXZ", re.IGNORECASE)
PROTECT_RE = re.compile(
    r'<!\[CDATA\[[\s\S]*?\]\]>|&(?:amp|lt|gt|quot|apos|#\d+|#x[0-9A-Fa-f]+);|<[^>]+>|https?://[^\s<>"]+|'
    r'www\.[^\s<>"]+|%(?:\d+\$)?[sdif]|\\[nrt]|'
    r'\{\{.*?\}\}|\{[A-Za-z0-9_.-]+\}|\x60[^\x60]*\x60|@[A-Za-z0-9_]{2,}',
    re.DOTALL,
)
STRING_RE = re.compile(r"(?P<open><string\b[^>]*>)(?P<body>[\s\S]*?)(?P<close></string>)")
PLURALS_RE = re.compile(r"(?P<open><plurals\b[^>]*>)(?P<body>[\s\S]*?)(?P<close></plurals>)")
ARRAY_RE = re.compile(r"(?P<open><string-array\b[^>]*>)(?P<body>[\s\S]*?)(?P<close></string-array>)")
ITEM_RE = re.compile(r"(?P<open><item\b[^>]*>)(?P<body>[\s\S]*?)(?P<close></item>)")
NAME_RE = re.compile(r'\bname="([^"]+)"')
QUANTITY_RE = re.compile(r'\bquantity="([^"]+)"')
MAX_BATCH_CHARS = 3200
MAX_WORKERS = 1
IDENTICAL_ALLOWED = {
    "ar": set(["xrteacher_hud_language_pair","xrteacher_vocab_popper_pop_banner","xrteacher_vocab_popper_points_pop_banner","xrteacher_vocab_runner_points_passed","xrteacher_game_streak_multiplier","xrteacher_vocab_popper_multiplied_points_pop_banner","xrteacher_vocab_runner_multiplied_points_passed","mcp","hugging_face_url_placeholder","modelitem_optional_components_progress_format","videomomentfinder_config_number_value","tts_download_progress_with_size","tts_download_progress_percent","tts_voice_display_name_format","tts_voice_display_name_language_only_format","live_metrics_context_usage_format","live_metrics_context_usage_empty_format","model_selection_section_count_format","decision_lab_json_button","photocheck_inset_pct_format","dino_game_progress_pct_format","decision_lab_details_pct_format","decision_lab_question_badge_choice_format","language_arabic", "app_name", "app_name_first_part", "app_name_second_part", "enter_hugging_face_url_example_link", "config_label_topk", "config_label_topp", "gemma4_label", "videomomentfinder_similarity_score_format", "dino_game_bezel_brand"]),
    "fr": set(["config_dialog_tab_audio","ok","xrteacher_input_mode_image","xrteacher_input_mode_audio","xrteacher_hud_language_pair","xrteacher_vocab_popper_pop_banner","xrteacher_game_score_label","xrteacher_game_setting_mode","xrteacher_vocab_popper_points_pop_banner","xrteacher_vocab_runner_points_passed","xrteacher_game_streak_multiplier","xrteacher_vocab_popper_multiplied_points_pop_banner","xrteacher_vocab_runner_multiplied_points_passed","xrteacher_language_hindi","xrteacher_date_time","horizontal","vertical","mcp","sensitive_data_skill_script_label","hugging_face_url_placeholder","hf_explore_compatible_badge","modelitem_optional_components_progress_format","smartalbum_pause","smartalbum_pause_camera","videomomentfinder_cd_pause","videomomentfinder_config_preset_action","videomomentfinder_config_seconds_value","videomomentfinder_config_number_value","tts_pause","tts_download_progress_with_size","tts_speed_value","tts_voice_display_name_format","tts_voice_display_name_language_only_format","live_metrics_power_w_format","live_metrics_power_mw_format","live_metrics_context_usage_format","live_metrics_context_usage_empty_format","model_selection_section_count_format","decision_lab_json_button","photocheck_inset_pct_format","dino_game_latency_ms_format","dino_game_pause","dino_game_obstacle_badge_cactus","dino_game_obstacle_badge_drone","dino_game_spawn_cactus_small","dino_game_spawn_bird_low","decision_lab_latency_backend_format","decision_lab_question_prompt_label","photocheck_photo_short_button","decision_lab_question_type_score","language_french", "instructions", "app_name", "app_name_first_part", "app_name_second_part", "enter_hugging_face_url_example_link", "config_label_topk", "config_label_topp", "gemma4_label", "videomomentfinder_similarity_score_format", "dino_game_bezel_brand"]),
}



IDENTICAL_PLURAL_ALLOWED = {
    "ar": {
        "model_selection_asr_models_selected_short",
        "model_selection_tts_models_selected_short",
    },
    "fr": {
        "model_selection_asr_models_selected_short",
        "model_selection_tts_models_selected_short",
        "smartalbum_photos_format",
    },
}


def extract_name(opening: str) -> str:
    match = NAME_RE.search(opening)
    return match.group(1) if match else ""


def is_untranslatable(opening: str) -> bool:
    return bool(re.search(r'\btranslatable="false"', opening))


def protect(value: str, serial: int) -> tuple[str, dict[str, str]]:
    # Keep Android XML entities encoded; decoding here would turn placeholders into invalid tags.
    tokens: dict[str, str] = {}
    serial_counter = [serial]

    def replace(match: re.Match[str]) -> str:
        token = f"ZXQPH{serial_counter[0]:06d}QXZ"
        serial_counter[0] += 1
        tokens[token] = match.group(0)
        return token

    return PROTECT_RE.sub(replace, value), tokens


def escape_android_apostrophes(value: str) -> str:
    # Android resource strings require a backslash before literal apostrophes.
    # Do not double-escape strings that already use the Android escape.
    return re.sub(r"(?<!\\)'", r"\'", value)



def restore_xml(value: str, tokens: dict[str, str]) -> str:
    if not tokens:
        return escape(value)
    token_re = re.compile("|".join(re.escape(k) for k in sorted(tokens, key=len, reverse=True)), re.I)
    pieces: list[str] = []
    cursor = 0
    for match in token_re.finditer(value):
        pieces.append(escape(value[cursor:match.start()]))
        original = next(
            (original for key, original in tokens.items() if key.lower() == match.group(0).lower()),
            match.group(0),
        )
        pieces.append(original)
        cursor = match.end()
    pieces.append(escape(value[cursor:]))
    return "".join(pieces)


def google_translate(text: str, target: str) -> str:
    params = urllib.parse.urlencode({
        "client": "gtx",
        "sl": "en",
        "tl": target,
        "dt": "t",
        "q": text,
    })
    request = urllib.request.Request(
        "https://translate.googleapis.com/translate_a/single?" + params,
        headers={"User-Agent": "Mozilla/5.0 LocalAI-Android-Builder/1.0"},
    )
    with urllib.request.urlopen(request, timeout=25) as response:
        payload = json.loads(response.read().decode("utf-8"))
    segments = payload[0] if payload and payload[0] else []
    return "".join(str(part[0]) for part in segments if part and part[0])


def translate_batch(items: list[dict], target: str) -> tuple[dict[str, str], int]:
    markers: list[str] = []
    protected: list[str] = []
    token_maps: list[dict[str, str]] = []
    for index, item in enumerate(items):
        markers.append(f"ZXQITEM{index:06d}QXZ")
        value, token_map = protect(item["body"], index * 1000)
        protected.append(value)
        token_maps.append(token_map)

    query = " ".join(f"{markers[i]} {protected[i]} " for i in range(len(items)))
    translated = ""
    error = None
    for attempt in range(5):
        try:
            translated = google_translate(query, target)
            error = None
            break
        except Exception as exc:
            error = exc
            time.sleep(min(2 ** attempt, 10))
    if error is not None:
        print(f"[{target}] translation request unavailable: {error}")
        return {}, len(items)

    matches = list(MARKER_RE.finditer(translated))
    if len(matches) != len(items):
        print(f"[{target}] marker mismatch in a batch ({len(matches)}/{len(items)}); using source text for this batch.")
        return {}, len(items)

    results: dict[str, str] = {}
    for index, item in enumerate(items):
        start = matches[index].end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(translated)
        result = translated[start:end].strip()
        if not result and item["body"].strip():
            continue
        results[item["id"]] = restore_xml(result, token_maps[index])
    return results, len(items) - len(results)


def parse_existing(path: Path) -> tuple[dict, dict, dict]:
    if not path.exists():
        return {}, {}, {}
    raw = path.read_text(encoding="utf-8")
    strings = {extract_name(m.group("open")): m.group("body") for m in STRING_RE.finditer(raw)}
    plurals: dict[str, dict[str, str]] = {}
    for match in PLURALS_RE.finditer(raw):
        key = extract_name(match.group("open"))
        plurals[key] = {}
        for item in ITEM_RE.finditer(match.group("body")):
            quantity = QUANTITY_RE.search(item.group("open"))
            if quantity:
                plurals[key][quantity.group(1)] = item.group("body")
    arrays = {
        extract_name(match.group("open")): [item.group("body") for item in ITEM_RE.finditer(match.group("body"))]
        for match in ARRAY_RE.finditer(raw)
    }
    return strings, plurals, arrays


def make_batches(items: list[dict]) -> list[list[dict]]:
    batches: list[list[dict]] = []
    batch: list[dict] = []
    chars = 0
    for item in items:
        cost = len(item["body"]) + 24
        if batch and chars + cost > MAX_BATCH_CHARS:
            batches.append(batch)
            batch, chars = [], 0
        batch.append(item)
        chars += cost
    if batch:
        batches.append(batch)
    return batches


def translate_items(items: list[dict], target: str) -> tuple[dict[str, str], int]:
    batches = make_batches(items)
    results: dict[str, str] = {}
    failures = 0
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(translate_batch, batch, target): batch for batch in batches}
        for future in as_completed(futures):
            batch_results, batch_failures = future.result()
            results.update(batch_results)
            failures += batch_failures
    return results, failures


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: translate_android_resources.py /path/to/res")
    res = Path(sys.argv[1]).resolve()
    base_path = res / "values/strings.xml"
    if not base_path.exists():
        raise SystemExit(f"Default strings resource not found: {base_path}")
    base = base_path.read_text(encoding="utf-8")
    root_match = re.search(r"<resources\b[^>]*>", base)
    root_open = root_match.group(0) if root_match else "<resources>"

    string_matches = list(STRING_RE.finditer(base))
    plural_matches = list(PLURALS_RE.finditer(base))
    array_matches = list(ARRAY_RE.finditer(base))
    base_total = sum(not is_untranslatable(m.group("open")) for m in string_matches)
    base_total += sum(len(ITEM_RE.findall(m.group("body"))) for m in plural_matches if not is_untranslatable(m.group("open")))
    base_total += sum(len(ITEM_RE.findall(m.group("body"))) for m in array_matches if not is_untranslatable(m.group("open")))

    for target in ("ar", "fr"):
        locale_path = res / f"values-{target}/strings.xml"
        old_strings, old_plurals, old_arrays = parse_existing(locale_path)
        pending: list[dict] = []
        for match in string_matches:
            key = extract_name(match.group("open"))
            if key and not is_untranslatable(match.group("open")) and (key not in old_strings or (old_strings[key].strip() == match.group("body").strip() and key not in IDENTICAL_ALLOWED[target])):
                pending.append({"id": f"s:{key}", "body": match.group("body")})
        for match in plural_matches:
            key = extract_name(match.group("open"))
            if not key or is_untranslatable(match.group("open")):
                continue
            known = old_plurals.get(key, {})
            for index, item in enumerate(ITEM_RE.finditer(match.group("body"))):
                quantity = QUANTITY_RE.search(item.group("open"))
                q = quantity.group(1) if quantity else str(index)
                if (q not in known or known[q].strip() == item.group("body").strip()) and key not in IDENTICAL_PLURAL_ALLOWED[target]:
                    pending.append({"id": f"p:{key}:{q}", "body": item.group("body")})
        for match in array_matches:
            key = extract_name(match.group("open"))
            if not key or is_untranslatable(match.group("open")):
                continue
            known = old_arrays.get(key, [])
            for index, item in enumerate(ITEM_RE.finditer(match.group("body"))):
                if index >= len(known) or known[index].strip() == item.group("body").strip():
                    pending.append({"id": f"a:{key}:{index}", "body": item.group("body")})

        print(f"[{target}] {len(old_strings)} existing strings retained; {len(pending)} resources need translation.")
        if pending:
            print(f"[{target}] pending resource IDs: " + ", ".join(item["id"] for item in pending))
        translated, failures = translate_items(pending, target)
        fallback = len(pending) - len(translated)
        print(f"[{target}] translated {len(translated)}/{len(pending)} missing entries; {fallback} retain English fallback.")
        if failures:
            raise RuntimeError(f"[{target}] {failures} resources could not be translated; release blocked to prevent English fallbacks.")

        output: list[str] = ['<?xml version="1.0" encoding="utf-8"?>', root_open]
        for match in string_matches:
            opening, body = match.group("open"), match.group("body")
            key = extract_name(opening)
            if is_untranslatable(opening):
                continue
            value = old_strings.get(key)
            if value is None or (value.strip() == body.strip() and key not in IDENTICAL_ALLOWED[target]):
                value = translated.get(f"s:{key}", body)
            value = escape_android_apostrophes(value)
            output.append(f"  {opening}{value}{match.group('close')}")
        for match in plural_matches:
            opening, body = match.group("open"), match.group("body")
            key = extract_name(opening)
            if is_untranslatable(opening):
                continue
            output.append(f"  {opening}")
            known = old_plurals.get(key, {})
            for index, item in enumerate(ITEM_RE.finditer(body)):
                quantity = QUANTITY_RE.search(item.group("open"))
                q = quantity.group(1) if quantity else str(index)
                value = known.get(q)
                source_body = item.group("body")
                if value is None or value.strip() == source_body.strip():
                    value = translated.get(f"p:{key}:{q}", source_body)
                value = escape_android_apostrophes(value)
                output.append(f"    {item.group('open')}{value}{item.group('close')}")
            output.append(match.group("close"))
        for match in array_matches:
            opening, body = match.group("open"), match.group("body")
            key = extract_name(opening)
            if is_untranslatable(opening):
                continue
            output.append(f"  {opening}")
            known = old_arrays.get(key, [])
            for index, item in enumerate(ITEM_RE.finditer(body)):
                value = known[index] if index < len(known) else None
                source_body = item.group("body")
                if value is None or value.strip() == source_body.strip():
                    value = translated.get(f"a:{key}:{index}", source_body)
                value = escape_android_apostrophes(value)
                output.append(f"    {item.group('open')}{value}{item.group('close')}")
            output.append(match.group("close"))
        output.append("</resources>")
        locale_path.parent.mkdir(parents=True, exist_ok=True)
        locale_path.write_text("\n".join(output) + "\n", encoding="utf-8")
        ET.parse(locale_path)  # Fail early if translated Android XML is malformed.

        final_strings, final_plurals, final_arrays = parse_existing(locale_path)
        remaining_english = []
        source_strings = {
            extract_name(match.group("open")): match
            for match in string_matches
            if extract_name(match.group("open")) and not is_untranslatable(match.group("open"))
        }
        for key, source_match in source_strings.items():
            if key in IDENTICAL_ALLOWED[target]:
                continue
            source_body = source_match.group("body").strip()
            translated_body = final_strings.get(key, "").strip()
            if source_body and translated_body == source_body:
                remaining_english.append(key)
        if remaining_english:
            preview = ", ".join(remaining_english[:30])
            raise RuntimeError(
                f"[{target}] unchanged English strings remain: "
                f"{len(remaining_english)} ({preview}). Release blocked."
            )

        final_total = len(final_strings) + sum(len(x) for x in final_plurals.values()) + sum(len(x) for x in final_arrays.values())
        print(f"[{target}] locale now contains {final_total} resource entries; base translatable resources: {base_total}.")
        if final_total < base_total:
            raise RuntimeError(f"[{target}] locale is incomplete: {final_total}/{base_total} resources.")

    print("Arabic and French Android resource generation finished.")


if __name__ == "__main__":
    main()
