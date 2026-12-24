#!/usr/bin/env python3
"""Apply the Local AI white-label build to the upstream Android source tree.

The upstream Apache-2.0 license and required copyright notices are intentionally retained.
"""
from __future__ import annotations

import base64
import json
import re
import shutil
import struct
import sys
import zlib
import urllib.parse
from pathlib import Path

OLD_PACKAGE = "com.google.ai.edge.gallery"
OLD_APP_ID = "com.google.aiedge.gallery"
NEW_PACKAGE = "com.mouhamed.localai"
APP_VERSION = "1.0.50"
APP_VERSION_CODE = 85

if len(sys.argv) != 2:
    raise SystemExit("Usage: apply_customization.py /path/to/upstream/gallery")

ROOT = Path(sys.argv[1]).resolve()
APP = ROOT / "Android/src/app"
if not (APP / "build.gradle.kts").exists():
    raise SystemExit(f"Android app source not found under {ROOT}")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def replace_in_text_tree() -> None:
    allowed = {".kt", ".java", ".xml", ".kts", ".gradle", ".toml", ".properties", ".json", ".proto"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in allowed:
            continue
        if any(part in {".git", "build", ".gradle"} for part in path.parts):
            continue
        try:
            text = read(path)
        except (UnicodeDecodeError, OSError):
            continue
        updated = text.replace(OLD_PACKAGE, NEW_PACKAGE)
        updated = updated.replace(OLD_APP_ID, NEW_PACKAGE)
        updated = updated.replace("GalleryApplication", "LocalAiApplication")
        updated = updated.replace("aiedgegallery", "localai")
        updated = updated.replace("Google AI Edge Gallery", "Local AI")
        updated = updated.replace("AI Edge Gallery", "Local AI")
        if updated != text:
            write(path, updated)


def move_java_package_roots() -> None:
    for source_root in (
        APP / "src/main/java",
        APP / "src/androidTest/java",
        APP / "src/test/java",
    ):
        old = source_root / "com/google/ai/edge/gallery"
        if not old.exists():
            continue
        new = source_root / "com/mouhamed/localai"
        new.parent.mkdir(parents=True, exist_ok=True)
        new.mkdir(parents=True, exist_ok=True)
        for child in list(old.iterdir()):
            destination = new / child.name
            if destination.exists():
                raise RuntimeError(f"Refusing to overwrite {destination}")
            shutil.move(str(child), str(destination))
        for parent in (old, old.parent, old.parent.parent, old.parent.parent.parent):
            try:
                parent.rmdir()
            except OSError:
                break

    for path in ROOT.rglob("GalleryApplication.kt"):
        path.rename(path.with_name("LocalAiApplication.kt"))


def set_xml_string(xml: str, key: str, value: str) -> str:
    pattern = re.compile(r'(<string\s+name="' + re.escape(key) + r'"[^>]*>)(.*?)(</string>)', re.S)
    updated, count = pattern.subn(lambda m: m.group(1) + value + m.group(3), xml, count=1)
    if count == 0:
        raise RuntimeError(f"Could not find string resource: {key}")
    return updated



APP_LANGUAGE_SOURCE = """/*
 * Copyright 2026 Local AI contributors.
 * Licensed under the Apache License, Version 2.0.
 */
package com.mouhamed.localai

import android.content.Context
import android.content.res.Configuration
import java.util.Locale

/** Persists app language without changing the device language. */
object AppLanguage {
  private const val PREFS = "local_ai_preferences"
  private const val KEY_LANGUAGE = "app_language"

  fun current(context: Context): String {
    val saved = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
      .getString(KEY_LANGUAGE, null)
    if (!saved.isNullOrBlank()) return saved
    return when (Locale.getDefault().language) {
      "ar" -> "ar"
      "fr" -> "fr"
      else -> "en"
    }
  }

  fun set(context: Context, languageTag: String) {
    require(languageTag in setOf("en", "ar", "fr")) { "Unsupported language: $languageTag" }
    context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
      .edit()
      .putString(KEY_LANGUAGE, languageTag)
      .apply()
  }

  fun wrap(context: Context): Context {
    val saved = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
      .getString(KEY_LANGUAGE, null)
    if (saved.isNullOrBlank()) return context
    val locale = Locale.forLanguageTag(saved)
    Locale.setDefault(locale)
    val configuration = Configuration(context.resources.configuration)
    configuration.setLocale(locale)
    configuration.setLayoutDirection(locale)
    return context.createConfigurationContext(configuration)
  }
}
"""


def update_language_resources() -> None:
    base_path = APP / "src/main/res/values/strings.xml"
    base_xml = read(base_path)
    additions = {
        "app_language_title": "App language",
        "language_english": "English",
        "language_arabic": "العربية",
        "language_french": "Français",
        "about_local_ai_title": "About Local AI",
        "about_local_ai_description": "Download compatible AI models and run them directly on your phone. After a model is downloaded, supported conversations can run locally on your device.",
        "developer_label": "Developer: Muhammad",
        "telegram_contact": "Contact the developer on Telegram",
        "telegram_channel": "Local AI developer channel on Telegram",
        "home_intro_text": "Download a compatible AI model once, then chat and explore its capabilities directly on your phone. Supported models can run offline after download.",
        "privacy_policy_title": "Privacy policy",
        "terms_of_use_title": "Terms of use",
        "settings_tab_general": "General",
        "settings_tab_voice": "Voice",
        "settings_tab_about": "About",
        "model_catalog_empty_title": "No models are available",
        "model_catalog_empty_description": "Check your connection or retry the model catalog. You can also import a model from a file.",
        "privacy_policy_body": "Local AI is designed to run compatible downloaded models on your device. When you chat with a fully local model, the prompt and response are processed by that model on your phone.\n\nInternet is used to browse and download model files and may be required for optional connected services. Model hosting providers receive normal network requests needed for downloads.\n\nIf you enable Usage diagnostics in Settings, the app may send anonymous usage and diagnostic signals through its analytics component. You can turn this option off in Settings.\n\nWhen you connect third-party tools, MCP servers, or skills, information required by those services may be sent to their operators. Review their privacy terms before sharing personal or confidential information.\n\nThe app stores preferences and downloaded model files locally. Third-party models and services may follow different privacy practices.",
        "terms_of_use_body": "Use Local AI lawfully and responsibly. AI output can be inaccurate, incomplete, biased, or inappropriate. Verify important information and do not treat output as professional advice.\n\nEach model has its own license and usage restrictions. Check the model license before downloading or using it. You are responsible for complying with those terms.\n\nDownloading models and using connected services may require internet access and may be subject to provider terms, fees, and availability.\n\nDo not use the app or connected tools to violate laws, infringe rights, distribute malware, or access data without authorization.\n\nThe app and third-party components are provided as available. Features and model performance vary by device hardware, memory, and third-party availability.",
    }
    for key, value in additions.items():
        if re.search(r'<string\s+name="' + re.escape(key) + r'"', base_xml):
            base_xml = set_xml_string(base_xml, key, value)
        else:
            base_xml = base_xml.replace(
                "</resources>",
                f'  <string name="{key}">{value}</string>\n</resources>',
            )
    write(base_path, base_xml)

    translations = {
        "ar": {
            "app_language_title": "لغة التطبيق",
            "language_english": "English",
            "language_arabic": "العربية",
            "language_french": "Français",
            "about_local_ai_title": "حول Local AI",
            "about_local_ai_description": "نزّل نماذج ذكاء اصطناعي متوافقة وشغّلها مباشرة على هاتفك. بعد تنزيل النموذج، يمكن تشغيل المحادثات المدعومة محليًا على جهازك.",
            "developer_label": "المطوّر: محمد",
            "telegram_contact": "التواصل مع المطوّر عبر تيليجرام",
            "telegram_channel": "قناة المطوّر على تيليجرام",
            "home_intro_text": "نزّل نموذج ذكاء اصطناعي متوافقًا مرة واحدة، ثم تحدث واستكشف إمكاناته مباشرة على هاتفك. تعمل النماذج المدعومة دون اتصال بعد تنزيلها.",
            "privacy_policy_title": "سياسة الخصوصية",
            "terms_of_use_title": "شروط الاستخدام",
            "settings_tab_general": "عام",
            "settings_tab_voice": "الصوت",
            "settings_tab_about": "حول التطبيق",
            "model_catalog_empty_title": "لا توجد نماذج متاحة",
            "model_catalog_empty_description": "تحقق من اتصالك أو أعد تحميل قائمة النماذج. ويمكنك أيضًا استيراد نموذج من ملف.",
            "privacy_policy_body": "صُمّم Local AI لتشغيل نماذج الذكاء الاصطناعي المتوافقة بعد تنزيلها على جهازك. عند استخدام نموذج محلي بالكامل، تتم معالجة رسالتك والرد على هاتفك.\n\nيُستخدم الإنترنت لتصفح ملفات النماذج وتنزيلها، وقد يلزم لبعض الخدمات المتصلة الاختيارية. وتتلقى مواقع استضافة النماذج طلبات الشبكة اللازمة للتنزيل.\n\nعند تفعيل خيار تشخيص الاستخدام في الإعدادات، قد يرسل التطبيق إشارات استخدام وتشخيص مجهولة عبر مكوّن التحليلات. يمكنك إيقاف هذا الخيار من الإعدادات.\n\nعند ربط أدوات أو خوادم MCP أو مهارات من جهات خارجية، قد تُرسل المعلومات اللازمة إلى مشغّلي تلك الخدمات. راجع سياساتهم قبل مشاركة معلومات شخصية أو سرية.\n\nيحفظ التطبيق التفضيلات وملفات النماذج التي تم تنزيلها محليًا. وقد تتبع النماذج والخدمات الخارجية ممارسات خصوصية مختلفة.",
            "terms_of_use_body": "استخدم Local AI بطريقة قانونية ومسؤولة. قد تكون مخرجات الذكاء الاصطناعي غير دقيقة أو ناقصة أو متحيزة أو غير مناسبة. تحقق من المعلومات المهمة ولا تعتبر المخرجات استشارة مهنية.\n\nلكل نموذج ترخيص وقيود استخدام خاصة به. راجع ترخيص النموذج قبل تنزيله أو استخدامه، وتتحمل مسؤولية الالتزام بشروطه.\n\nقد يتطلب تنزيل النماذج واستخدام الخدمات المتصلة اتصالًا بالإنترنت، وقد يخضع لشروط المزوّد ورسومه ومدى توفر خدماته.\n\nلا تستخدم التطبيق أو الأدوات المتصلة لمخالفة القانون أو انتهاك الحقوق أو نشر البرمجيات الضارة أو الوصول إلى بيانات دون تصريح.\n\nيُقدّم التطبيق والمكونات الخارجية حسب توفرها. وتختلف الميزات وأداء النماذج بحسب عتاد الجهاز والذاكرة وتوفر خدمات الجهات الخارجية.",
            "drawer_settings_label": "الإعدادات",
            "theme_title": "المظهر",
            "theme_auto": "تلقائي",
            "theme_light": "فاتح",
            "theme_dark": "داكن",
            "asr_engine_title": "محرك التعرّف على الكلام",
            "asr_engine_system_default": "إعداد النظام الافتراضي",
            "asr_engine_mlkit_basic": "التعرّف الأساسي",
            "asr_engine_mlkit_advanced": "التعرّف المتقدم",
            "asr_engine_speech_processor": "معالج الكلام",
            "model_unavailable_status": "غير متاح",
            "settings_dialog_firebase_analytics_title": "تشخيص الاستخدام",
            "settings_dialog_firebase_analytics_description": "مشاركة بيانات استخدام مجهولة للمساعدة في تحسين Local AI.",
            "close": "إغلاق",
            "cancel": "إلغاء",
            "download": "تنزيل",
            "delete": "حذف",
            "search": "بحث",
            "retry": "إعادة المحاولة",
            "back": "رجوع",
            "next": "التالي",
            "loading": "جارٍ التحميل",
            "model_download_failed_status": "فشل التنزيل",
            "model_download_error_no_internet": "لا يوجد اتصال بالإنترنت",
            "model_download_error_connection_lost": "انقطع الاتصال",
            "model_download_error_timed_out": "انتهت مهلة الاتصال",
            "model_download_error_not_enough_storage": "مساحة التخزين غير كافية",
            "model_unavailable_generic": "هذا النموذج غير متاح على هذا الجهاز.",
            "model_download_error_server_unavailable": "الخادم غير متاح",
            "model_download_error_storage_shortfall": "مساحة التخزين غير كافية (المتبقي %1$s)",
            "model_download_paused_status": "تم تنزيل %1$s من %2$s",
            "model_download_unknown_total_status": "تم تنزيل %1$s",
            "model_not_support_image_message": "النموذج الحالي لا يدعم إدخال الصور.",
            "model_not_support_audio_message": "النموذج الحالي لا يدعم إدخال الصوت.",
            "model_list_experimental_label": "تجريبي",
            "chat_textinput_placeholder": "اكتب رسالة...",
            "chat_you": "أنت",
            "chat_llm_agent_name": "النموذج اللغوي",
            "chat_agent_agent_name": "المساعد",
            "chat_generic_agent_name": "النموذج",
            "chat_generic_result_name": "النتيجة",
            "downloaded_size": "تم تنزيل %1$s",
            "drawer_settings_description": "إدارة إعدادات التطبيق",
            "drawer_models_label": "النماذج",
            "drawer_models_description": "تصفّح النماذج وجربها وقارن أداءها",
            "drawer_notifications_label": "الإشعارات",
            "drawer_notifications_description": "عرض الإشعارات المجدولة",
            "model_not_available_memory_content": "هذا النموذج غير متاح على جهازك بسبب عدم كفاية الذاكرة.",
            "model_not_available_title": "النموذج غير متاح",
            "model_is_initializing_msg": "جارٍ تهيئة النموذج...",
            "model_list_imported_models_title": "النماذج المستوردة",
            "model_list_recommended_models_title": "النماذج المقترحة",
            "model_manager": "مدير النماذج",
            "model_manager_select_task_title": "اختر حالة استخدام لتجربتها",
            "model_not_downloaded_msg": "لم يتم تنزيل النموذج بعد",
            "search_skill": "البحث عن مهارة",
            "search_mcp_server": "البحث عن خادم MCP",
            "chat_history_title": "سجل المحادثات",
            "chat_history_demo_notice": "لا يتم الاحتفاظ بسجل المحادثات بين العروض التوضيحية.",
            "download_sample_images_optional": "تنزيل الصور التجريبية (اختياري)",
            "download_optional_component_format": "تنزيل %1$s (اختياري)",
            "download_extra_data_notification_title_success": "اكتمل تنزيل ملف البيانات الإضافية",
            "download_extra_data_notification_title_fail": "فشل تنزيل ملف البيانات الإضافية",
            "download_extra_data_notification_title_paused": "توقف تنزيل ملف البيانات الإضافية",
            "model_manager_models_count_title": "النماذج (%1$d)",
            "asr_config_section_title": "التعرّف التلقائي على الكلام (ASR)",
            "asr_config_model_title": "نموذج التعرّف على الكلام",
            "asr_config_model_description": "حدد النموذج المستخدم للتعرّف على الكلام.",
            "asr_config_live_transcription_title": "إظهار التفريغ المباشر",
            "asr_config_live_transcription_description": "اعرض كلماتك أثناء التحدث. عند الإيقاف، يظهر النص بعد التوقف.",
            "asr_android_speech_builtin_name": "التعرّف على الكلام في Android (على الجهاز)",
            "model_status_ready_builtin": "جاهز · مدمج",
            "model_status_ready": "جاهز",
            "model_status_initializing": "جارٍ التهيئة...",
            "model_status_downloading_percent": "جارٍ التنزيل (%1$d%%)...",
            "model_status_not_downloaded": "لم يتم التنزيل",
            "model_tag_asr": "ASR",
            "model_tag_tts": "TTS",
            "asr_default_for_speech_input": "استخدام هذا النموذج افتراضيًا للإدخال الصوتي",
            "model_selection_main_models_title": "النماذج الرئيسية",
            "model_selection_asr_models_title": "نماذج ASR",
            "model_selection_tts_models_title": "نماذج TTS",
            "model_selection_summary_collapsed": "المحدد: %1$s",
            "model_selection_summary_none": "لا شيء",
            "model_selection_open_tts_settings": "فتح إعدادات تحويل النص إلى كلام",
            "model_selection_no_main_models": "لا توجد نماذج رئيسية متاحة على هذا الجهاز",
            "model_selection_no_asr_models": "لا توجد نماذج تعرّف على الكلام متاحة على هذا الجهاز",
            "model_selection_no_tts_models": "لا توجد نماذج تحويل نص إلى كلام متاحة على هذا الجهاز",
            "model_selection_supported_languages_title": "اللغات المدعومة",
            "model_selection_system_asr_info": "يستخدم ميزة التعرّف على الكلام المدمجة في Android وتعمل على الجهاز.",
            "model_selection_system_tts_info": "يستخدم أصوات تحويل النص إلى كلام المثبتة على هذا الجهاز.",

        },
        "fr": {
            "app_language_title": "Langue de l’application",
            "language_english": "English",
            "language_arabic": "العربية",
            "language_french": "Français",
            "about_local_ai_title": "À propos de Local AI",
            "about_local_ai_description": "Téléchargez des modèles d’IA compatibles et exécutez-les directement sur votre téléphone. Une fois téléchargées, les conversations prises en charge peuvent fonctionner localement.",
            "developer_label": "Développeur : Muhammad",
            "telegram_contact": "Contacter le développeur sur Telegram",
            "telegram_channel": "Chaîne Telegram du développeur",
            "home_intro_text": "Téléchargez un modèle d’IA compatible, puis discutez et découvrez ses capacités directement sur votre téléphone. Les modèles compatibles fonctionnent hors ligne après le téléchargement.",
            "privacy_policy_title": "Politique de confidentialité",
            "terms_of_use_title": "Conditions d’utilisation",
            "settings_tab_general": "Général",
            "settings_tab_voice": "Audio",
            "settings_tab_about": "À propos",
            "model_catalog_empty_title": "Aucun modèle disponible",
            "model_catalog_empty_description": "Vérifiez votre connexion ou rechargez le catalogue. Vous pouvez aussi importer un modèle depuis un fichier.",
            "privacy_policy_body": "Local AI est conçu pour exécuter sur votre appareil les modèles compatibles que vous avez téléchargés. Avec un modèle entièrement local, votre message et la réponse sont traités sur votre téléphone.\n\nInternet sert à parcourir et télécharger les fichiers des modèles et peut être nécessaire pour certains services connectés facultatifs. Les hébergeurs reçoivent les requêtes réseau nécessaires au téléchargement.\n\nSi vous activez les diagnostics d’utilisation dans les paramètres, l’application peut envoyer des signaux anonymes d’utilisation et de diagnostic via son composant d’analyse. Vous pouvez désactiver cette option dans les paramètres.\n\nLorsque vous connectez des outils tiers, des serveurs MCP ou des compétences, les informations nécessaires peuvent être transmises à leurs opérateurs. Consultez leurs politiques avant de partager des informations personnelles ou confidentielles.\n\nL’application conserve localement les préférences et les fichiers de modèles téléchargés. Les modèles et services tiers peuvent appliquer des pratiques différentes.",
            "terms_of_use_body": "Utilisez Local AI de manière légale et responsable. Les réponses de l’IA peuvent être inexactes, incomplètes, biaisées ou inappropriées. Vérifiez les informations importantes et ne considérez pas ces réponses comme un conseil professionnel.\n\nChaque modèle possède sa propre licence et ses propres restrictions. Consultez sa licence avant de le télécharger ou de l’utiliser. Vous êtes responsable du respect de ces conditions.\n\nLe téléchargement de modèles et l’utilisation de services connectés peuvent nécessiter Internet et être soumis aux conditions, frais et disponibilités des fournisseurs.\n\nN’utilisez pas l’application ou les outils connectés pour enfreindre la loi, violer des droits, diffuser des logiciels malveillants ou accéder à des données sans autorisation.\n\nL’application et les composants tiers sont fournis selon leur disponibilité. Les fonctions et performances varient selon le matériel, la mémoire et les services tiers.",
            "drawer_settings_label": "Paramètres",
            "theme_title": "Apparence",
            "theme_auto": "Automatique",
            "theme_light": "Clair",
            "theme_dark": "Sombre",
            "asr_engine_title": "Moteur de reconnaissance vocale",
            "asr_engine_system_default": "Paramètre système",
            "asr_engine_mlkit_basic": "Reconnaissance de base",
            "asr_engine_mlkit_advanced": "Reconnaissance avancée",
            "asr_engine_speech_processor": "Traitement vocal",
            "model_unavailable_status": "Indisponible",
            "settings_dialog_firebase_analytics_title": "Diagnostic d’utilisation",
            "settings_dialog_firebase_analytics_description": "Partager des données d’utilisation anonymes pour améliorer Local AI.",
            "close": "Fermer",
            "cancel": "Annuler",
            "download": "Télécharger",
            "delete": "Supprimer",
            "search": "Rechercher",
            "retry": "Réessayer",
            "back": "Retour",
            "next": "Suivant",
            "loading": "Chargement",
            "model_download_failed_status": "Échec du téléchargement",
            "model_download_error_no_internet": "Pas de connexion Internet",
            "model_download_error_connection_lost": "Connexion perdue",
            "model_download_error_timed_out": "Délai de connexion dépassé",
            "model_download_error_not_enough_storage": "Espace de stockage insuffisant",
            "model_unavailable_generic": "Ce modèle n’est pas disponible sur cet appareil.",
            "model_download_error_server_unavailable": "Serveur indisponible",
            "model_download_error_storage_shortfall": "Espace de stockage insuffisant (manque %1$s)",
            "model_download_paused_status": "%1$s sur %2$s téléchargés",
            "model_download_unknown_total_status": "%1$s téléchargés",
            "model_not_support_image_message": "Le modèle actuel ne prend pas en charge les images.",
            "model_not_support_audio_message": "Le modèle actuel ne prend pas en charge l’audio.",
            "model_list_experimental_label": "EXPÉRIMENTAL",
            "chat_textinput_placeholder": "Écrire un message…",
            "chat_you": "Vous",
            "chat_llm_agent_name": "Modèle de langage",
            "chat_agent_agent_name": "Assistant",
            "chat_generic_agent_name": "Modèle",
            "chat_generic_result_name": "Résultat",
            "downloaded_size": "%1$s téléchargés",
            "drawer_settings_description": "Gérer les paramètres de l’application",
            "drawer_models_label": "Modèles",
            "drawer_models_description": "Parcourir, essayer et comparer les modèles",
            "drawer_notifications_label": "Notifications",
            "drawer_notifications_description": "Afficher les notifications programmées",
            "model_not_available_memory_content": "Ce modèle n’est pas disponible en raison d’une mémoire insuffisante.",
            "model_not_available_title": "Modèle indisponible",
            "model_is_initializing_msg": "Initialisation du modèle…",
            "model_list_imported_models_title": "Modèles importés",
            "model_list_recommended_models_title": "Modèles recommandés",
            "model_manager": "Gestionnaire de modèles",
            "model_manager_select_task_title": "Choisissez un cas d’utilisation à essayer",
            "model_not_downloaded_msg": "Modèle pas encore téléchargé",
            "search_skill": "Rechercher une compétence",
            "search_mcp_server": "Rechercher un serveur MCP",
            "chat_history_title": "Historique des conversations",
            "chat_history_demo_notice": "L’historique n’est pas conservé entre les démonstrations.",
            "download_sample_images_optional": "Télécharger des images d’exemple (facultatif)",
            "download_optional_component_format": "Télécharger %1$s (facultatif)",
            "download_extra_data_notification_title_success": "Téléchargement des données supplémentaires réussi",
            "download_extra_data_notification_title_fail": "Échec du téléchargement des données supplémentaires",
            "download_extra_data_notification_title_paused": "Téléchargement des données supplémentaires suspendu",
            "model_manager_models_count_title": "Modèles (%1$d)",
            "asr_config_section_title": "Reconnaissance automatique de la parole (ASR)",
            "asr_config_model_title": "Modèle de reconnaissance vocale",
            "asr_config_model_description": "Choisissez le modèle utilisé pour reconnaître la parole.",
            "asr_config_live_transcription_title": "Afficher la transcription en direct",
            "asr_config_live_transcription_description": "Affichez vos mots pendant que vous parlez. Sinon, le texte apparaît après votre pause.",
            "asr_android_speech_builtin_name": "Reconnaissance vocale Android (sur l’appareil)",
            "model_status_ready_builtin": "Prêt · intégré",
            "model_status_ready": "Prêt",
            "model_status_initializing": "Initialisation…",
            "model_status_downloading_percent": "Téléchargement (%1$d%%)…",
            "model_status_not_downloaded": "Non téléchargé",
            "model_tag_asr": "ASR",
            "model_tag_tts": "TTS",
            "asr_default_for_speech_input": "Utiliser ce modèle par défaut pour la saisie vocale",
            "model_selection_main_models_title": "Modèles principaux",
            "model_selection_asr_models_title": "Modèles ASR",
            "model_selection_tts_models_title": "Modèles TTS",
            "model_selection_summary_collapsed": "Sélectionné : %1$s",
            "model_selection_summary_none": "Aucun",
            "model_selection_open_tts_settings": "Ouvrir les paramètres de synthèse vocale",
            "model_selection_no_main_models": "Aucun modèle principal disponible sur cet appareil",
            "model_selection_no_asr_models": "Aucun modèle de reconnaissance vocale disponible sur cet appareil",
            "model_selection_no_tts_models": "Aucun modèle de synthèse vocale disponible sur cet appareil",
            "model_selection_supported_languages_title": "Langues prises en charge",
            "model_selection_system_asr_info": "Utilise la reconnaissance vocale Android intégrée, exécutée sur l’appareil.",
            "model_selection_system_tts_info": "Utilise les voix de synthèse vocale installées sur cet appareil.",

        },
    }
    existing_keys = set(re.findall(r'<string\s+name="([^"]+)"', base_xml))
    for locale, entries in translations.items():
        resource_dir = APP / f"src/main/res/values-{locale}"
        resource_dir.mkdir(parents=True, exist_ok=True)
        lines = ['<?xml version="1.0" encoding="utf-8"?>', '<resources>']
        for key, value in entries.items():
            if key in existing_keys:
                lines.append(f'  <string name="{key}">{value}</string>')
        lines.append('</resources>')
        write(resource_dir / "strings.xml", "\n".join(lines) + "\n")



def restore_translation_templates() -> None:
    """Seed locales with reviewed translations before translating newly-added resources."""
    template_root = Path(__file__).resolve().parent / "assets" / "locales"
    for locale in ("ar", "fr"):
        source = template_root / f"values-{locale}" / "strings.xml"
        if not source.exists():
            raise RuntimeError(f"Reviewed {locale} translation template is missing: {source}")
        target = APP / f"src/main/res/values-{locale}/strings.xml"
        write(target, read(source))



def set_or_add_xml_string(xml: str, base_xml: str, key: str, value: str) -> str:
    if "<![CDATA[" in value:
        encoded = value
    else:
        encoded = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        encoded = re.sub(r"(?<!\\)'", r"\\'", encoded)
    if re.search(r'<string\s+name="' + re.escape(key) + r'"', xml):
        return set_xml_string(xml, key, encoded)
    base_match = re.search(r'<string\s+name="' + re.escape(key) + r'"([^>]*)>', base_xml)
    if not base_match:
        raise RuntimeError(f"Reviewed translation key is absent from English resources: {key}")
    attrs = ' translatable="false"' if 'translatable="false"' in base_match.group(1) else ""
    insertion = f'  <string name="{key}"{attrs}>{encoded}</string>\n</resources>'
    if "</resources>" not in xml:
        raise RuntimeError("Malformed locale resources: missing </resources>")
    return xml.replace("</resources>", insertion, 1)


def set_xml_plural_item(xml: str, key: str, quantity: str, value: str) -> str:
    encoded = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    outer = re.compile(r'(<plurals\s+name="' + re.escape(key) + r'"[^>]*>)([\s\S]*?)(</plurals>)', re.S)
    item = re.compile(r'(<item\s+quantity="' + re.escape(quantity) + r'"[^>]*>)(.*?)(</item>)', re.S)
    match = outer.search(xml)
    if not match:
        raise RuntimeError(f"Plural resource not found: {key}")
    body, count = item.subn(lambda m: m.group(1) + encoded + m.group(3), match.group(2), count=1)
    if not count:
        raise RuntimeError(f"Plural quantity not found: {key}/{quantity}")
    return xml[:match.start()] + match.group(1) + body + match.group(3) + xml[match.end():]


def apply_reviewed_locale_fixes() -> None:
    """Apply checked Arabic/French strings and fill all gaps without machine-translation fallbacks."""
    base_xml = read(APP / "src/main/res/values/strings.xml")
    translations = {
  "ar": {
    "app_name": "Local AI",
    "app_name_first_part": "Local",
    "app_name_second_part": "AI",
    "askimage_emptystate_title": "اسأل عن صورة",
    "askaudio_emptystate_title": "تفريغ الصوت",
    "benchmark": "اختبار الأداء",
    "config_dialog_title": "إعدادات التكوين",
    "mobile_actions_title": "الإجراءات على الهاتف",
    "mobile_actions_tab_model_response": "رد النموذج",
    "mobile_actions_tab_function_called": "الدوال المستدعاة",
    "xrteacher_engine_mlkit_asr": "التعرّف على الكلام (ML Kit)",
    "xrteacher_engine_parakeet_asr": "التعرّف على الكلام (Parakeet)",
    "xrteacher_engine_mlkit_tts": "تحويل النص إلى كلام (ML Kit)",
    "xrteacher_engine_kokoro_tts": "تحويل النص إلى كلام (Kokoro)",
    "xrteacher_engine_pocket_tts": "تحويل النص إلى كلام (PocketTTS)",
    "aichat_emptystate_title": "محادثة AI",
    "agent_skills": "مهارات الوكيل",
    "enter_hugging_face_url_example_link": "https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm",
    "config_label_max_tokens": "الحد الأقصى للرموز",
    "config_label_max_output_tokens": "الحد الأقصى لرموز الإخراج",
    "config_label_topk": "TopK",
    "config_label_topp": "TopP",
    "config_label_temperature": "درجة الحرارة",
    "config_label_default_max_tokens": "الحد الافتراضي للرموز",
    "config_label_default_topk": "TopK الافتراضي",
    "config_label_default_topp": "TopP الافتراضي",
    "config_label_default_temperature": "درجة الحرارة الافتراضية",
    "config_label_support_image": "دعم الصور",
    "config_label_support_audio": "دعم الصوت",
    "config_label_support_tiny_garden": "دعم Tiny Garden",
    "config_label_support_mobile_actions": "دعم إجراءات الهاتف",
    "config_label_support_thinking": "دعم التفكير",
    "config_label_support_speculative_decoding": "دعم فك الترميز التكهني",
    "config_label_enable_thinking": "تفعيل التفكير",
    "config_label_enable_speculative_decoding": "تفعيل فك الترميز التكهني",
    "config_label_max_result_count": "الحد الأقصى لعدد النتائج",
    "config_label_use_gpu": "استخدام GPU",
    "config_label_accelerator": "المسرّع",
    "config_label_vision_accelerator": "مسرّع الرؤية",
    "config_label_visual_token_budget": "ميزانية رموز الرؤية",
    "config_label_compatible_accelerators": "المسرّعات المتوافقة",
    "config_label_warm_up_iterations": "مرات التهيئة",
    "config_label_benchmark_iterations": "مرات اختبار الأداء",
    "config_label_iterations": "عدد التكرارات",
    "config_label_model_type": "نوع النموذج",
    "config_label_model": "النموذج",
    "config_label_reset_conversation_turn_count": "عدد الأدوار قبل إعادة ضبط المحادثة",
    "config_label_prefill_tokens": "رموز الإدخال المسبق",
    "config_label_decode_tokens": "رموز فك الترميز",
    "config_label_number_of_runs": "عدد مرات التشغيل",
    "gemma4_label": "Gemma 4",
    "config_label_show_3d_spinner": "إظهار مؤشر ثلاثي الأبعاد أثناء إنشاء الصور",
    "config_label_font_size": "حجم الخط",
    "config_label_max_char_count": "الحد الأقصى لعدد الأحرف",
    "task_label_ai_chat": "محادثة AI",
    "task_label_prompt_lab": "مختبر المطالبات",
    "task_label_ask_image": "اسأل عن صورة",
    "task_label_audio_scribe": "تفريغ الصوت",
    "task_label_tiny_garden": "الحديقة الصغيرة",
    "task_label_agent_skills": "مهارات الوكيل",
    "task_label_smart_album": "بحث فوري في الوسائط",
    "videomomentfinder_feature_name": "العثور على لحظات الفيديو",
    "videomomentfinder_similarity_score_format": "%.2f",
    "dino_game_bezel_brand": "LOCAL AI",
    "baseline": "خط الأساس",
    "category_llm": "النماذج اللغوية",
    "config_dialog_tab_model_configs": "إعدادات النموذج",
    "config_dialog_tab_system_prompt": "تعليمات النظام",
    "instructions": "التعليمات",
    "supplementary_models": "نماذج إضافية",
    "xrteacher_xr_task_title": "معلّم اللغات بالواقع الممتد (XR)",
    "xrteacher_persona_wizard_name": "الساحر",
    "xrteacher_vocab_popper_title": "فرقعة المفردات",
    "xrteacher_vocab_popper_pop_banner": "+%1$d %2$s",
    "xrteacher_vocab_runner_title": "عدّاء المفردات",
    "xrteacher_open_vocab_runner": "فتح عدّاء المفردات",
    "xrteacher_game_setting_mode": "الوضع",
    "xrteacher_vocab_popper_points_pop_banner": "+%1$d %2$s",
    "xrteacher_vocab_runner_points_passed": "+%1$d %2$s",
    "xrteacher_vocab_popper_multiplied_points_pop_banner": "+%1$d (%2$d×) %3$s",
    "xrteacher_vocab_runner_multiplied_points_passed": "+%1$d (%2$d×) %3$s",
    "rows": "الصفوف",
    "tab_collage": "الكولاج",
    "mcp_tool_schema": "مخطط الأداة",
    "mcp_server_auth_oauth_wip": "OAuth (قيد التطوير)",
    "incompatible_device_warning": "قد لا يتوافق مع عتاد الجهاز",
    "import_selected_model": "استيراد النموذج المحدد",
    "copy_url": "نسخ الرابط",
    "url_copied": "تم نسخ الرابط إلى الحافظة",
    "compatible_files_header": "الملفات المتوافقة (%1$d):",
    "compatible_files_subheader": "ملفات LiteRT-LM المتوافقة مع Local AI.",
    "other_files_header": "ملفات أخرى (%1$d):",
    "other_files_subheader": "ملفات قد لا تكون متوافقة مع Local AI.",
    "incompatible_file_selection_prompt": "قد لا يكون هذا الملف متوافقًا. يمكنك نسخ رابط الملف لاستيراده مباشرة.",
    "hf_no_model_files_in_card": "لم يتم العثور على ملفات نموذج LiteRT (.litertlm) في بطاقة النموذج هذه.",
    "hf_last_updated": "آخر تحديث: %1$s",
    "could_not_fetch_model_details": "تعذر تحميل تفاصيل النموذج %1$s. تحقق من الرابط وحاول مجددًا.",
    "test_chat": "اختبار المحادثة",
    "task_desc_test": "جرّب محادثة نموذج أُضيف من ملف خارجي.",
    "test_it": "جرّبه",
    "test_chat_limited_functionality_note": "ملاحظة: إمكانات المحادثة في النماذج المضافة خارجيًا محدودة.",
    "dont_show_again": "لا تعرض هذا مجددًا",
    "hf_explore_title": "استكشاف Hugging Face",
    "hf_explore_search_placeholder": "ابحث عن نماذج LiteRT-LM…",
    "hf_explore_sort_trending": "الرائجة",
    "hf_explore_sort_downloads": "التنزيلات",
    "hf_explore_sort_likes": "الإعجابات",
    "hf_explore_sort_recent": "الأحدث",
    "hf_explore_recommended_badge": "موصى به",
    "hf_explore_compatible_badge": "متوافق",
    "hf_explore_incompatible_badge": "قد لا يكون متوافقًا",
    "hf_explore_empty_results": "لم يتم العثور على نماذج LiteRT-LM مطابقة.",
    "hf_explore_error_loading": "تعذر تحميل النماذج من Hugging Face.",
    "hf_explore_retry": "إعادة المحاولة",
    "cd_hf_import_from_url_button": "استيراد من رابط Hugging Face",
    "cd_clear_search_button": "مسح البحث",
    "cd_add_icon": "إضافة",
    "cd_import_model_button": "استيراد النموذج",
    "cd_error": "خطأ",
    "cd_import_model_from_local_file_button": "استيراد نموذج من ملف محلي",
    "cd_navigate_back_icon": "رجوع",
    "cd_app_settings_icon": "الإعدادات",
    "cd_done_icon": "تم",
    "cd_collapse_icon": "طيّ",
    "cd_expand_icon": "توسيع",
    "cd_stop_icon": "إيقاف",
    "cd_delete_icon": "حذف",
    "cd_close_icon": "إغلاق",
    "cd_selected_icon": "محدد",
    "cd_model_settings_icon": "إعدادات النموذج",
    "cd_reset_session_icon": "إعادة تعيين الجلسة",
    "cd_change_model": "النموذج الحالي هو %1$s. اضغط لتغييره.",
    "cd_close_image_viewer_icon": "إغلاق عارض الصور",
    "cd_copy_to_clipboard_icon": "نسخ إلى الحافظة",
    "cd_prompt_input_text_field": "حقل إدخال المطالبة",
    "cd_slash_skill_suggestions": "المهارات المطابقة",
    "cd_send_prompt_icon": "إرسال المطالبة",
    "cd_model_response_text": "نص رد النموذج",
    "cd_clear_input_history_icon": "مسح سجل الإدخال",
    "cd_delete_input_history_entry_icon": "حذف عنصر من سجل الإدخال",
    "cd_content_input_field": "حقل إدخال المحتوى",
    "cd_add_example_prompt_icon": "إضافة مطالبة مثال",
    "smartalbum_onboarding_title_3": "ميزانية رموز الرؤية",
    "smartalbum_onboarding_budget_card_title": "ميزانية مشفّر الرؤية",
    "model_tag_asr": "ASR",
    "model_tag_tts": "TTS",
    "live_metrics_speed_empty": "-- tok/s",
    "live_metrics_context_usage_empty_format": "-- / %1$d",
    "model_selection_header_count_separator": "\" • \"",
    "speech_engine_error_update": "تحديث",
    "camera_access_denied_title": "تم رفض الوصول إلى الكاميرا",
    "model_selection_section_count_format": "(%1$d)",
    "task_name_decision_lab": "مختبر القرارات",
    "photocheck_live_badge": "مباشر",
    "photocheck_live_short_button": "مباشر",
    "photocheck_take_short_button": "التقاط",
    "decision_lab_tab_dino_run": "سباق الديناصور AI",
    "dino_game_mode_side_by_side": "مواجهة الذكاء الاصطناعي",
    "dino_game_state_text": "حالة نصية",
    "dino_game_state_vision": "الرؤية (768×192)",
    "dino_game_ai_lane_label": "AI · EmbeddingGemma-2",
    "dino_game_ai_lane_latency_format": "⚡ MP Decision API · %1$d ms",
    "dino_game_ai_lane_latency_format_aicore": "⚡ ML Kit Decision API · %1$d ms",
    "dino_game_score_ai_format": "AI %1$d",
    "dino_game_spawn_cactus_small": "+ صبّار",
    "dino_game_vision_preview_label": "768×192 TGA · شبكة ViT مقاس 16×4",
    "decision_lab_decisions_header": "القرارات",
    "decision_lab_question_prompt_label": "السؤال",
    "photocheck_status_borderline": "على الحد",
    "photocheck_status_pass": "اجتياز",
    "decision_lab_question_options_label": "الخيارات",
    "dino_game_vision_size_suffix": "768×192"
  },
  "fr": {
    "app_name": "Local AI",
    "app_name_first_part": "Local",
    "app_name_second_part": "AI",
    "askimage_emptystate_title": "Interroger une image",
    "askaudio_emptystate_title": "Transcription audio",
    "benchmark": "Test de performance",
    "config_dialog_title": "Configurations",
    "mobile_actions_title": "Actions sur mobile",
    "mobile_actions_tab_model_response": "Réponse du modèle",
    "mobile_actions_tab_function_called": "Fonction(s) appelée(s)",
    "xrteacher_engine_mlkit_asr": "Reconnaissance vocale ML Kit",
    "xrteacher_engine_parakeet_asr": "Reconnaissance vocale Parakeet",
    "xrteacher_engine_mlkit_tts": "Synthèse vocale ML Kit",
    "xrteacher_engine_kokoro_tts": "Synthèse vocale Kokoro",
    "xrteacher_engine_pocket_tts": "Synthèse vocale PocketTTS",
    "aichat_emptystate_title": "Chat IA",
    "agent_skills": "Compétences de l’agent",
    "enter_hugging_face_url_example_link": "https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm",
    "config_label_max_tokens": "Nombre maximal de jetons",
    "config_label_max_output_tokens": "Nombre maximal de jetons de sortie",
    "config_label_topk": "TopK",
    "config_label_topp": "TopP",
    "config_label_temperature": "Température",
    "config_label_default_max_tokens": "Nombre maximal de jetons par défaut",
    "config_label_default_topk": "TopK par défaut",
    "config_label_default_topp": "TopP par défaut",
    "config_label_default_temperature": "Température par défaut",
    "config_label_support_image": "Prise en charge des images",
    "config_label_support_audio": "Prise en charge de l’audio",
    "config_label_support_tiny_garden": "Prise en charge de Tiny Garden",
    "config_label_support_mobile_actions": "Prise en charge des actions mobiles",
    "config_label_support_thinking": "Prise en charge du raisonnement",
    "config_label_support_speculative_decoding": "Prise en charge du décodage spéculatif",
    "config_label_enable_thinking": "Activer le raisonnement",
    "config_label_enable_speculative_decoding": "Activer le décodage spéculatif",
    "config_label_max_result_count": "Nombre maximal de résultats",
    "config_label_use_gpu": "Utiliser le GPU",
    "config_label_accelerator": "Accélérateur",
    "config_label_vision_accelerator": "Accélérateur visuel",
    "config_label_visual_token_budget": "Budget de jetons visuels",
    "config_label_compatible_accelerators": "Accélérateurs compatibles",
    "config_label_warm_up_iterations": "Itérations de préchauffage",
    "config_label_benchmark_iterations": "Itérations du test de performance",
    "config_label_iterations": "Itérations",
    "config_label_model_type": "Type de modèle",
    "config_label_model": "Modèle",
    "config_label_reset_conversation_turn_count": "Nombre de tours avant la réinitialisation de la conversation",
    "config_label_prefill_tokens": "Jetons de préremplissage",
    "config_label_decode_tokens": "Jetons de décodage",
    "config_label_number_of_runs": "Nombre d’exécutions",
    "gemma4_label": "Gemma 4",
    "config_label_show_3d_spinner": "Afficher l’indicateur 3D pendant la génération d’images",
    "config_label_font_size": "Taille de police",
    "config_label_max_char_count": "Nombre maximal de caractères",
    "task_label_ai_chat": "Chat IA",
    "task_label_prompt_lab": "Laboratoire de prompts",
    "task_label_ask_image": "Interroger une image",
    "task_label_audio_scribe": "Transcription audio",
    "task_label_tiny_garden": "Petit jardin",
    "task_label_agent_skills": "Compétences de l’agent",
    "task_label_smart_album": "Recherche multimédia instantanée",
    "videomomentfinder_feature_name": "Recherche de moments vidéo",
    "videomomentfinder_similarity_score_format": "%.2f",
    "dino_game_bezel_brand": "LOCAL AI",
    "baseline": "Référence",
    "category_llm": "LLM",
    "config_dialog_tab_model_configs": "Configs du modèle",
    "config_dialog_tab_system_prompt": "Prompt système",
    "instructions": "Instructions",
    "supplementary_models": "Modèles supplémentaires",
    "xrteacher_xr_task_title": "Professeur de langues XR",
    "xrteacher_persona_wizard_name": "Sorcier",
    "xrteacher_vocab_popper_title": "Vocabulaire éclaté",
    "xrteacher_vocab_popper_pop_banner": "+%1$d %2$s",
    "xrteacher_vocab_runner_title": "Course de vocabulaire",
    "xrteacher_open_vocab_runner": "Ouvrir la course de vocabulaire",
    "xrteacher_game_setting_mode": "Mode",
    "xrteacher_vocab_popper_points_pop_banner": "+%1$d %2$s",
    "xrteacher_vocab_runner_points_passed": "+%1$d %2$s",
    "xrteacher_vocab_popper_multiplied_points_pop_banner": "+%1$d (%2$d×) %3$s",
    "xrteacher_vocab_runner_multiplied_points_passed": "+%1$d (%2$d×) %3$s",
    "rows": "Lignes",
    "tab_collage": "Collage",
    "mcp_tool_schema": "Schéma",
    "mcp_server_auth_oauth_wip": "OAuth (en cours)",
    "incompatible_device_warning": "Probablement incompatible avec le matériel de l’appareil",
    "import_selected_model": "Importer le modèle sélectionné",
    "copy_url": "Copier l’URL",
    "url_copied": "URL copiée dans le presse-papiers",
    "compatible_files_header": "Fichiers compatibles (%1$d) :",
    "compatible_files_subheader": "Fichiers LiteRT-LM compatibles avec Local AI.",
    "other_files_header": "Autres fichiers (%1$d) :",
    "other_files_subheader": "Fichiers pouvant ne pas être compatibles avec Local AI.",
    "incompatible_file_selection_prompt": "Ce fichier n’est peut-être pas compatible. Vous pouvez copier son URL pour l’importer directement.",
    "hf_no_model_files_in_card": "Aucun fichier LiteRT (.litertlm) trouvé dans cette fiche de modèle.",
    "hf_last_updated": "Mis à jour : %1$s",
    "could_not_fetch_model_details": "Impossible de charger les détails du modèle %1$s. Vérifiez l’URL et réessayez.",
    "test_chat": "Tester le chat",
    "task_desc_test": "Essayez de discuter avec un modèle chargé depuis un fichier externe.",
    "test_it": "Essayer",
    "test_chat_limited_functionality_note": "Remarque : les modèles importés manuellement ont des fonctions de chat limitées.",
    "dont_show_again": "Ne plus afficher",
    "hf_explore_title": "Explorer Hugging Face",
    "hf_explore_search_placeholder": "Rechercher des modèles LiteRT-LM…",
    "hf_explore_sort_trending": "Tendances",
    "hf_explore_sort_downloads": "Téléchargements",
    "hf_explore_sort_likes": "Mentions J’aime",
    "hf_explore_sort_recent": "Récents",
    "hf_explore_recommended_badge": "Recommandé",
    "hf_explore_compatible_badge": "Compatible",
    "hf_explore_incompatible_badge": "Peut être incompatible",
    "hf_explore_empty_results": "Aucun modèle LiteRT-LM correspondant trouvé.",
    "hf_explore_error_loading": "Échec du chargement des modèles depuis Hugging Face.",
    "hf_explore_retry": "Réessayer",
    "cd_hf_import_from_url_button": "Importer depuis une URL Hugging Face",
    "cd_clear_search_button": "Effacer la recherche",
    "cd_add_icon": "Ajouter",
    "cd_import_model_button": "Importer le modèle",
    "cd_error": "Erreur",
    "cd_import_model_from_local_file_button": "Importer un modèle depuis un fichier local",
    "cd_navigate_back_icon": "Retour",
    "cd_app_settings_icon": "Paramètres",
    "cd_done_icon": "Terminé",
    "cd_collapse_icon": "Réduire",
    "cd_expand_icon": "Développer",
    "cd_stop_icon": "Arrêter",
    "cd_delete_icon": "Supprimer",
    "cd_close_icon": "Fermer",
    "cd_selected_icon": "Sélectionné",
    "cd_model_settings_icon": "Paramètres du modèle",
    "cd_reset_session_icon": "Réinitialiser la session",
    "cd_change_model": "Le modèle actuel est %1$s. Appuyez pour le modifier.",
    "cd_close_image_viewer_icon": "Fermer la visionneuse d’images",
    "cd_copy_to_clipboard_icon": "Copier dans le presse-papiers",
    "cd_prompt_input_text_field": "Saisie du prompt",
    "cd_slash_skill_suggestions": "Compétences correspondantes",
    "cd_send_prompt_icon": "Envoyer le prompt",
    "cd_model_response_text": "Texte de la réponse du modèle",
    "cd_clear_input_history_icon": "Effacer l’historique de saisie",
    "cd_delete_input_history_entry_icon": "Supprimer cet élément de l’historique",
    "cd_content_input_field": "Saisie du contenu",
    "cd_add_example_prompt_icon": "Ajouter un exemple de prompt",
    "smartalbum_onboarding_title_3": "Budget de jetons visuels",
    "smartalbum_onboarding_budget_card_title": "Budget de l’encodeur visuel",
    "model_tag_asr": "ASR",
    "model_tag_tts": "TTS",
    "live_metrics_speed_empty": "-- tok/s",
    "live_metrics_context_usage_empty_format": "-- / %1$d",
    "model_selection_header_count_separator": "\" • \"",
    "speech_engine_error_update": "Mettre à jour",
    "camera_access_denied_title": "Accès à l’appareil photo refusé",
    "model_selection_section_count_format": "(%1$d)",
    "task_name_decision_lab": "Laboratoire de décision",
    "photocheck_live_badge": "EN DIRECT",
    "photocheck_live_short_button": "Direct",
    "photocheck_take_short_button": "Capturer",
    "decision_lab_tab_dino_run": "Course du dinosaure IA",
    "dino_game_mode_side_by_side": "Face-à-face contre l’IA",
    "dino_game_state_text": "État textuel",
    "dino_game_state_vision": "Vision (768×192)",
    "dino_game_ai_lane_label": "IA · EmbeddingGemma-2",
    "dino_game_ai_lane_latency_format": "⚡ MP Decision API · %1$d ms",
    "dino_game_ai_lane_latency_format_aicore": "⚡ ML Kit Decision API · %1$d ms",
    "dino_game_score_ai_format": "IA %1$d",
    "dino_game_spawn_cactus_small": "+ Cactus",
    "dino_game_vision_preview_label": "768×192 TGA · grille de patches ViT 16×4",
    "decision_lab_decisions_header": "Décisions",
    "decision_lab_question_prompt_label": "Question",
    "photocheck_status_borderline": "Limite",
    "photocheck_status_pass": "Réussi",
    "decision_lab_question_options_label": "Options",
    "dino_game_vision_size_suffix": "768×192",
    "add_audio": "+ Audio",
    "category_agents": "Agents",
    "error": "Erreur",
    "config_dialog_tab_audio": "Audio",
    "description_required": "Description*",
    "drawer_notifications_label": "Notifications",
    "notifications_title": "Notifications",
    "secret": "Secret",
    "test": "Test",
    "mobile_actions_challenge_instruction_1": "1. Ouvrez Local AI et choisissez la démo Actions mobiles pour découvrir les actions prises en charge.",
    "mobile_actions_challenge_instruction_2": "2. Suivez les instructions pour ajuster le modèle et le convertir au format .litertlm.",
    "mobile_actions_challenge_instruction_3": "3. Transférez le fichier sur ce téléphone.",
    "mobile_actions_challenge_instruction_4": "4. Appuyez sur <![CDATA[<b>Charger le modèle</b>]]> ci-dessous pour déverrouiller la démo.",
    "mobile_actions_challenge_email_colab": "M’envoyer le guide par e-mail",
    "mobile_actions_challenge_load_model": "Charger le modèle",
    "xrteacher_engine_warming": "%1$s (Préchauffage…)",
    "xrteacher_engine_error": "%1$s (Erreur)",
    "xrteacher_engine_asr_native": "ASR (intégré)",
    "xrteacher_engine_tts_native": "TTS (intégré)",
    "xrteacher_asr_engine_status": "Moteur de reconnaissance vocale : %1$s",
    "xrteacher_tts_engine_status": "Moteur de synthèse vocale : %1$s",
    "xrteacher_task_title": "Professeur de langues XR",
    "xrteacher_task_description": "Professeur de langues XR interactif avec dictée vocale et personnages.",
    "xrteacher_task_short_description": "Apprenez des langues avec votre caméra",
    "xrteacher_xr_task_description": "Professeur de langues XR interactif avec dictée vocale et personnages.",
    "xrteacher_switch_to_xr": "Passer aux lunettes connectées",
    "xrteacher_switch_to_phone": "Revenir au téléphone",
    "xrteacher_xr_not_connected": "Lunettes non connectées",
    "xrteacher_xr_running_title": "Cette caméra fonctionne actuellement sur vos lunettes connectées",
    "xrteacher_xr_running_subtitle": "Appuyez sur le bouton ci-dessous pour revenir à cet appareil.",
    "xrteacher_xr_listening_title": "Écoute sur les lunettes…",
    "xrteacher_xr_follow_up_listening_title": "Poser une question complémentaire",
    "xrteacher_xr_listening_subtitle": "Touchez à nouveau le pavé des lunettes lorsque vous avez terminé.",
    "xrteacher_xr_speaking_title": "L’enseignant parle…",
    "xrteacher_xr_speaking_subtitle": "Touchez le pavé pour un nouvel objet ou balayez vers l’avant pour une question complémentaire.",
    "xrteacher_xr_tap_to_speak": "Touchez le pavé pour scanner un objet ou balayez vers l’avant pour continuer.",
    "xrteacher_xr_no_glasses": "Aucune lunette connectée. Associez-les dans les paramètres Bluetooth pour utiliser ce mode.",
    "xrteacher_xr_permission_required": "L’autorisation de la caméra des lunettes est nécessaire pour activer ce mode.",
    "xrteacher_xr_disconnected": "Lunettes déconnectées. Retour à la caméra du téléphone.",
    "xrteacher_quoted_text": "« %1$s »",
    "xrteacher_xr_mic_unavailable": "Microphone des lunettes indisponible.",
    "xrteacher_xr_camera_streaming": "Flux vidéo des lunettes",
    "xrteacher_xr_screen_off_hint": "Fonctionne même lorsque l’écran du téléphone est éteint",
    "xrteacher_xr_connected": "Lunettes connectées",
    "xrteacher_xr_status_ready": "Prêt",
    "xrteacher_xr_status_listening": "Écoute…",
    "xrteacher_xr_status_thinking": "Réflexion…",
    "xrteacher_xr_status_speaking": "Parle",
    "xrteacher_xr_status_asr_failed": "Impossible de vous entendre. Touchez pour réessayer.",
    "xrteacher_tab_camera": "Caméra",
    "xrteacher_tab_vocabulary": "Vocabulaire",
    "xrteacher_tab_study": "Étude",
    "xrteacher_initializing_model": "Initialisation du modèle de l’enseignant…",
    "xrteacher_init_step_teacher_model": "Modèle de l’enseignant",
    "xrteacher_init_step_speech_recognition": "Reconnaissance vocale",
    "xrteacher_input_mode_image": "Image",
    "xrteacher_input_mode_audio": "Audio",
    "xrteacher_open_vocab_popper": "Ouvrir Vocabulaire éclaté",
    "xrteacher_game_score_label": "Score",
    "xrteacher_game_unique_label": "Unique",
    "xrteacher_game_streak_label": "Série",
    "blur_normal_label": "Normal",
    "collage": "Collage",
    "columns": "Colonnes",
    "horizontal": "Horizontal",
    "vertical": "Vertical",
    "mcp_tool_description": "Description",
    "sensitive_data_skill_script_label": "Script",
    "sensitive_data_action_parameters_label": "Paramètres",
    "cd_menu": "Menu",
    "prompt_lab_label_style": "Style",
    "smartalbum_pause": "Pause",
    "smartalbum_pause_camera": "Pause",
    "videomomentfinder_cd_pause": "Pause",
    "videomomentfinder_config_preset_action": "Action",
    "tts_pause": "Pause",
    "live_metrics_tokens": "Jetons",
    "photocheck_auto_snap_toggle": "Capture automatique",
    "photocheck_snap_now_button": "Capturer maintenant",
    "photocheck_auto_snapped_badge": "Capture automatique",
    "dino_game_pause": "Pause",
    "dino_game_spawn_cactus_group": "+ Groupe",
    "dino_game_spawn_bird_low": "+ Drone",
    "dino_game_input_vision_short": "Vision",
    "photocheck_photo_short_button": "Photo",
    "photocheck_status_pct_pass": "Réussi · %1$d%%",
    "decision_lab_question_type_score": "Score"
  }
}
    translations["ar"].update({
        "cd_task_card": "مهمة %1$s تضم %2$d نموذجًا",
        "videomomentfinder_config_seconds_value": "%1$d ث",
        "tts_speed_value": "%1$s×",
        "live_metrics_decode_speed_format": "%1$.1f رمز/ث",
        "live_metrics_speed_empty": "-- رمز/ث",
        "dino_game_obstacle_badge_cactus": "صبار",
        "dino_game_obstacle_badge_cluster": "مجموعة",
        "dino_game_obstacle_badge_drone": "مسيّرة",
        "dino_game_control_jump": "قفز",
        "dino_game_control_duck": "انحناء",
        "dino_game_control_sprint": "اندفاع",
        "dino_game_action_jump": "اقفز",
        "dino_game_action_duck": "انحنِ",
        "dino_game_action_sprint": "انطلق",
    })
    translations["fr"].update({
        "config_dialog_title": "Paramètres",
        "mobile_actions_challenge_title": "Défi de réglage fin %s",
        "live_metrics_tokens_gen_format": "%1$d générés",
        "live_metrics_tokens_total_format": "%1$d au total",
        "live_metrics_ram_percent_format": "%1$.0f%% de RAM",
        "dino_game_hits_cd": "%1$d coups",
        "dino_game_spawn_bird_low": "+ Drone",
        "dino_game_spawn_cactus_small": "+ Cactus",
    })
    translations["ar"].update({
        "language_english": "الإنجليزية",
        "language_french": "الفرنسية",
        "dino_game_score_ai_format": "الذكاء الاصطناعي %1$d",
    })
    translations["fr"].update({
        "language_english": "Anglais",
        "language_arabic": "Arabe",
        "language_french": "Français",
        "dino_game_control_sprint": "COURSE",
        "dino_game_action_sprint": "SPRINTER",
    })
    translations["ar"].update({
        "category_agents": "الوكلاء",
        "secret": "المفتاح السري",
        "test": "اختبار",
        "blur_normal_label": "عادي",
        "collage": "تجميعة صور",
        "tab_collage": "تجميعة الصور",
        "horizontal": "أفقي",
        "vertical": "عمودي",
        "mcp_tool_description": "وصف الأداة",
        "sensitive_data_skill_script_label": "النص البرمجي",
        "cd_menu": "القائمة",
        "prompt_lab_label_style": "النمط",
        "smartalbum_pause": "إيقاف مؤقت",
        "smartalbum_pause_camera": "إيقاف الكاميرا مؤقتًا",
        "videomomentfinder_cd_pause": "إيقاف مؤقت",
        "videomomentfinder_config_preset_action": "الإجراء",
        "tts_pause": "إيقاف مؤقت",
        "live_metrics_tokens": "الرموز",
        "live_metrics_ram": "ذاكرة RAM",
        "live_metrics_decode_speed_format": "%1$.1f رمز/ث",
        "live_metrics_speed_empty": "-- رمز/ث",
        "live_metrics_power_w_format": "%1$.2f واط",
        "live_metrics_power_mw_format": "%1$.0f ملي واط",
        "live_metrics_context_usage_empty_format": "-- / %1$d",
        "model_tag_asr": "التعرّف على الكلام",
        "model_tag_tts": "تحويل النص إلى كلام",
        "dino_game_ai_lane_label": "الذكاء الاصطناعي · EmbeddingGemma-2",
        "dino_game_ai_lane_latency_format": "⚡ محرك قرار MediaPipe · %1$d مللي ثانية",
        "dino_game_ai_lane_latency_format_aicore": "⚡ محرك قرار ML Kit · %1$d مللي ثانية",
        "dino_game_latency_ms_format": "%1$d مللي ثانية",
        "dino_game_input_vision_short": "الرؤية",
        "dino_game_spawn_bird_low": "+ مسيّرة",
        "photocheck_photo_short_button": "صورة",
        "decision_lab_question_prompt_label": "السؤال",
        "decision_lab_question_options_label": "الخيارات",
        "decision_lab_question_type_score": "النتيجة",
    })
    translations["fr"].update({
        "category_llm": "Modèles de langage",
        "category_agents": "Agents IA",
        "description_required": "Description obligatoire*",
        "drawer_notifications_label": "Alertes",
        "notifications_title": "Alertes",
        "instructions": "Consignes",
        "secret": "Clé secrète",
        "test": "Tester",
        "xrteacher_game_unique_label": "Mot unique",
        "blur_normal_label": "Standard",
        "collage": "Mosaïque",
        "tab_collage": "Mosaïque",
        "horizontal": "Horizontal",
        "vertical": "Vertical",
        "mcp_tool_description": "Description de l’outil",
        "cd_menu": "Menu principal",
        "prompt_lab_label_style": "Style de réponse",
        "live_metrics_tokens": "Jetons",
        "live_metrics_decode_speed_format": "%1$.1f jetons/s",
        "live_metrics_speed_empty": "-- jetons/s",
        "live_metrics_ram": "Mémoire RAM",
        "live_metrics_power_w_format": "%1$.2f W",
        "model_tag_asr": "Reconnaissance vocale",
        "model_tag_tts": "Synthèse vocale",
        "dino_game_ai_lane_label": "IA · EmbeddingGemma-2",
        "dino_game_ai_lane_latency_format": "⚡ Moteur de décision MediaPipe · %1$d ms",
        "dino_game_ai_lane_latency_format_aicore": "⚡ Moteur de décision ML Kit · %1$d ms",
        "dino_game_latency_ms_format": "%1$d ms",
        "dino_game_obstacle_badge_cluster": "GROUPE",
        "dino_game_input_vision_short": "Visuel",
        "decision_lab_question_options_label": "Choix",
    })
    translations["ar"].update({
        "resume_download": "استئناف التنزيل",
        "cd_resume_download": "استئناف تنزيل النموذج",
        "mobile_actions_challenge_instructions_title": "تعليمات التحدي",
        "live_metrics_ram": "الذاكرة",
        "category_llm": "نماذج اللغة",
        "category_agents": "وكلاء الذكاء الاصطناعي",
        "instructions": "التعليمات",
        "description_required": "الوصف مطلوب",
        "smartalbum_pause": "إيقاف مؤقت",
        "smartalbum_pause_camera": "إيقاف الكاميرا مؤقتًا",
        "tts_pause": "إيقاف مؤقت",
        "secret": "المفتاح السري",
        "test": "اختبار",
        "live_metrics_tokens": "الرموز",
    })
    translations["fr"].update({
        "resume_download": "Reprendre",
        "cd_resume_download": "Reprendre le téléchargement",
        "mobile_actions_challenge_instructions_title": "Instructions du défi",
        "category_llm": "Modèles de langage",
        "category_agents": "Agents IA",
        "description_required": "Description requise",
        "secret": "Clé secrète",
        "test": "Tester",
        "instructions": "Instructions",
        "live_metrics_ram": "Mémoire RAM",
        "smartalbum_pause": "Mettre en pause",
        "smartalbum_pause_camera": "Suspendre la caméra",
        "tts_pause": "Mettre en pause",
    })
    translations["ar"].update({
        "settings_tab_general": "عام",
        "settings_tab_voice": "الصوت",
        "settings_tab_about": "حول التطبيق",
        "model_catalog_empty_title": "لا توجد نماذج متاحة",
        "model_catalog_empty_description": "تحقق من اتصالك أو أعد تحميل قائمة النماذج. ويمكنك أيضًا استيراد نموذج من ملف.",
    })
    translations["fr"].update({
        "settings_tab_general": "Général",
        "settings_tab_voice": "Audio",
        "settings_tab_about": "À propos",
        "model_catalog_empty_title": "Aucun modèle disponible",
        "model_catalog_empty_description": "Vérifiez votre connexion ou rechargez le catalogue. Vous pouvez aussi importer un modèle depuis un fichier.",
    })
    translations["ar"].update({
        "xrteacher_game_score_label": "النقاط",
        "xrteacher_game_setting_mode": "الوضع",
        "horizontal": "أفقي",
        "vertical": "عمودي",
        "sensitive_data_skill_script_label": "النص البرمجي",
        "hf_explore_compatible_badge": "متوافق",
        "smartalbum_pause": "إيقاف مؤقت",
        "smartalbum_pause_camera": "إيقاف الكاميرا مؤقتًا",
        "videomomentfinder_cd_pause": "إيقاف مؤقت",
        "videomomentfinder_config_preset_action": "الإجراء",
        "tts_pause": "إيقاف مؤقت",
        "dino_game_pause": "إيقاف مؤقت",
        "dino_game_obstacle_badge_cactus": "صبار",
        "dino_game_obstacle_badge_drone": "مسيّرة",
        "dino_game_spawn_bird_low": "+ مسيّرة",
        "photocheck_photo_short_button": "صورة",
        "decision_lab_question_prompt_label": "السؤال",
        "decision_lab_question_type_score": "النتيجة",
    })
    translations["fr"].update({
        "config_dialog_tab_audio": "Audio",
        "ok": "OK",
        "xrteacher_input_mode_image": "Image",
        "xrteacher_input_mode_audio": "Audio",
        "xrteacher_game_score_label": "Score",
        "xrteacher_game_setting_mode": "Mode",
        "xrteacher_language_hindi": "Hindi",
        "horizontal": "Horizontal",
        "vertical": "Vertical",
        "sensitive_data_skill_script_label": "Script",
        "hf_explore_compatible_badge": "Compatible",
        "smartalbum_pause": "Pause",
        "smartalbum_pause_camera": "Suspendre la caméra",
        "videomomentfinder_cd_pause": "Mettre en pause",
        "videomomentfinder_config_preset_action": "Action",
        "tts_pause": "Mettre en pause",
        "dino_game_pause": "Pause",
        "dino_game_obstacle_badge_cactus": "CACTUS",
        "dino_game_obstacle_badge_drone": "DRONE",
        "dino_game_spawn_cactus_small": "+ Cactus",
        "dino_game_spawn_bird_low": "+ Drone",
        "decision_lab_question_prompt_label": "Question",
        "photocheck_photo_short_button": "Photo",
        "decision_lab_question_type_score": "Score",
        "language_french": "Français",
    })
    do_not_translate = {
        "app_name", "app_name_first_part", "app_name_second_part",
        "enter_hugging_face_url_example_link", "config_label_topk", "config_label_topp",
        "gemma4_label", "videomomentfinder_similarity_score_format", "dino_game_bezel_brand",
    }
    base_path = APP / "src/main/res/values/strings.xml"
    # Upstream currently marks several real UI labels as non-translatable. Remove that
    # flag for reviewed localized keys so Android actually selects the Arabic/French values.
    for key in set(translations["ar"]) | set(translations["fr"]):
        if key in do_not_translate:
            continue
        match = re.search(r'<string\s+name="' + re.escape(key) + r'"[^>]*>', base_xml)
        if match and 'translatable="false"' in match.group(0):
            opening = match.group(0).replace(' translatable="false"', "")
            base_xml = base_xml[:match.start()] + opening + base_xml[match.end():]
    write(base_path, base_xml)

    plural_overrides = {
        "ar": {("model_selection_main_models_selected_short", "one"): "%d رئيسي",
               ("model_selection_main_models_selected_short", "other"): "%d رئيسي"},
        "fr": {("parameter", "other"): "Paramètres",
               ("model_selection_main_models_selected_short", "one"): "%d principal",
               ("model_selection_main_models_selected_short", "other"): "%d principaux"},
    }
    for locale, entries in translations.items():
        path = APP / f"src/main/res/values-{locale}/strings.xml"
        xml = read(path)
        for key, value in entries.items():
            xml = set_or_add_xml_string(xml, base_xml, key, value)
        for (key, quantity), value in plural_overrides.get(locale, {}).items():
            xml = set_xml_plural_item(xml, key, quantity, value)
        write(path, xml)


def validate_locale_resources() -> None:
    """Fail a release if locales omit resources or change Android formatting placeholders."""
    import xml.etree.ElementTree as ET
    base_root = ET.parse(APP / "src/main/res/values/strings.xml").getroot()
    intentionally_unlocalized = {
        "app_name", "app_name_first_part", "app_name_second_part",
        "enter_hugging_face_url_example_link", "config_label_topk", "config_label_topp",
        "gemma4_label", "videomomentfinder_similarity_score_format", "dino_game_bezel_brand",
    }
    base_strings = {
        node.attrib.get("name"): node
        for node in base_root.findall("string")
        if node.attrib.get("translatable", "true") != "false"
        and node.attrib.get("name") not in intentionally_unlocalized
    }
    base_plurals = {node.attrib.get("name"): node for node in base_root.findall("plurals")}
    base_arrays = {node.attrib.get("name"): node for node in base_root.findall("string-array")}
    required_localized = {
        "ar": {
            "secret", "test", "blur_normal_label", "collage", "tab_collage",
            "mcp_tool_description", "cd_menu", "live_metrics_decode_speed_format",
            "live_metrics_speed_empty", "model_tag_asr", "model_tag_tts",
            "dino_game_ai_lane_label", "dino_game_ai_lane_latency_format",
            "dino_game_latency_ms_format", "decision_lab_question_type_score",
        },
        "fr": {
            "category_llm", "category_agents", "secret", "test",
            "xrteacher_game_unique_label", "blur_normal_label", "collage",
            "tab_collage", "live_metrics_decode_speed_format", "live_metrics_speed_empty",
            "model_tag_asr", "model_tag_tts", "dino_game_ai_lane_label",
            "dino_game_ai_lane_latency_format", "dino_game_obstacle_badge_cluster",
            "decision_lab_question_options_label",
        },
    }
    for locale, keys in required_localized.items():
        locale_root = ET.parse(APP / f"src/main/res/values-{locale}/strings.xml").getroot()
        locale_values = {
            node.attrib.get("name"): "".join(node.itertext()).strip()
            for node in locale_root.findall("string")
        }
        base_values = {
            node.attrib.get("name"): "".join(node.itertext()).strip()
            for node in base_root.findall("string")
        }
        for key in keys:
            if key not in locale_values or not locale_values[key]:
                raise RuntimeError(f"{locale}: required localized string is missing: {key}")
            if locale_values[key] == base_values.get(key):
                raise RuntimeError(f"{locale}: untranslated English UI string: {key}")

    placeholder_re = re.compile(r"%(?:[0-9]+\$)?[sdif]")
    for locale in ("ar", "fr"):
        root = ET.parse(APP / f"src/main/res/values-{locale}/strings.xml").getroot()
        strings = {node.attrib.get("name"): node for node in root.findall("string")}
        plurals = {node.attrib.get("name"): node for node in root.findall("plurals")}
        arrays = {node.attrib.get("name"): node for node in root.findall("string-array")}
        missing = sorted(set(base_strings) - set(strings))
        if missing:
            raise RuntimeError(f"{locale}: missing {len(missing)} string resources: {', '.join(missing[:20])}")
        missing_plurals = sorted(set(base_plurals) - set(plurals))
        if missing_plurals:
            raise RuntimeError(f"{locale}: missing plural resources: {', '.join(missing_plurals)}")
        missing_arrays = sorted(set(base_arrays) - set(arrays))
        if missing_arrays:
            raise RuntimeError(f"{locale}: missing string arrays: {', '.join(missing_arrays)}")
        for key, base_node in base_strings.items():
            translated_text = "".join(strings[key].itertext())
            expected = sorted(placeholder_re.findall("".join(base_node.itertext())))
            actual = sorted(placeholder_re.findall(translated_text))
            if expected != actual:
                raise RuntimeError(f"{locale}: placeholder mismatch in string {key}: {expected} != {actual}")
            if not translated_text.strip():
                raise RuntimeError(f"{locale}: empty translation for {key}")
        suspicious_values = {":", "CV"}
        for key, node in strings.items():
            value = "".join(node.itertext()).strip()
            if value in suspicious_values:
                raise RuntimeError(f"{locale}: suspicious translation in {key}: {value!r}")

        for key, base_node in base_plurals.items():
            originals = {item.attrib.get("quantity"): item for item in base_node.findall("item")}
            localized = {item.attrib.get("quantity"): item for item in plurals[key].findall("item")}
            if set(originals) != set(localized):
                raise RuntimeError(f"{locale}: plural quantities mismatch for {key}")
            for quantity, base_item in originals.items():
                expected = sorted(placeholder_re.findall("".join(base_item.itertext())))
                actual = sorted(placeholder_re.findall("".join(localized[quantity].itertext())))
                if expected != actual:
                    raise RuntimeError(f"{locale}: plural placeholder mismatch for {key}/{quantity}")
        for key, base_node in base_arrays.items():
            source_items = base_node.findall("item")
            localized_items = arrays[key].findall("item")
            if len(source_items) != len(localized_items):
                raise RuntimeError(f"{locale}: array size mismatch for {key}")
            for index, (source_item, localized_item) in enumerate(zip(source_items, localized_items)):
                expected = sorted(placeholder_re.findall("".join(source_item.itertext())))
                actual = sorted(placeholder_re.findall("".join(localized_item.itertext())))
                if expected != actual:
                    raise RuntimeError(f"{locale}: array placeholder mismatch in {key}[{index}]")
                if not "".join(localized_item.itertext()).strip():
                    raise RuntimeError(f"{locale}: empty array item in {key}[{index}]")




def redesign_settings_navigation() -> None:
    """Turn Settings into three animated, focused pages while preserving all existing controls."""
    path = APP / "src/main/java/com/mouhamed/localai/ui/home/SettingsDialog.kt"
    text = read(path)
    text = text.replace(
        "import androidx.compose.foundation.border\n",
        "import androidx.compose.foundation.border\nimport androidx.compose.animation.AnimatedContent\nimport androidx.compose.ui.graphics.Brush\n",
        1,
    )
    if "var settingsTab by remember" not in text:
        text = text.replace(
            '  var legalPage by remember { mutableStateOf<String?>(null) }\n',
            '  var legalPage by remember { mutableStateOf<String?>(null) }\n'
            '  var settingsTab by remember { mutableStateOf("general") }\n',
            1,
        )

    # A cobalt-to-violet header gives the page a distinct identity without recoloring every card.
    text = text.replace(
        """modifier = Modifier.fillMaxWidth().background(
            color = MaterialTheme.colorScheme.primary,
            shape = RoundedCornerShape(22.dp),
          ).padding(horizontal = 18.dp, vertical = 20.dp),""",
        """modifier = Modifier.fillMaxWidth().background(
            brush = Brush.linearGradient(listOf(Color(0xFF245BDD), Color(0xFF8756D5))),
            shape = RoundedCornerShape(22.dp),
          ).padding(horizontal = 18.dp, vertical = 18.dp),""",
        1,
    )
    scroll_marker = """        Column(
          modifier = Modifier.verticalScroll(rememberScrollState()).weight(1f, fill = true),
          verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {"""
    scroll_start = text.find(scroll_marker)
    if scroll_start < 0:
        raise RuntimeError("Settings scrolling container was not found.")
    theme_start = text.find("          // Theme switcher.", scroll_start)
    asr_vars_start = text.find("          val selectedAsrEngine by", theme_start)
    language_start = text.find("          // App language selector.", asr_vars_start)
    about_start = text.find("          // Local AI identity and developer information.", language_start)
    voice_start = text.find("          // Speech Recognition Engine switcher.", about_start)
    analytics_start = text.find(
        "            Row(\n              modifier = Modifier.fillMaxWidth()\n                .background(MaterialTheme.colorScheme.surfaceContainerHigh",
        voice_start,
    )
    button_start = text.find("        // Button row.", analytics_start)
    if min(theme_start, asr_vars_start, language_start, about_start, voice_start, analytics_start, button_start) < 0:
        raise RuntimeError("One or more Settings section markers were not found.")
    inner_close = text.rfind("\n        }", scroll_start, button_start)
    if inner_close < 0 or not (theme_start < asr_vars_start < language_start < about_start < voice_start < analytics_start < inner_close):
        raise RuntimeError("Settings sections are not in the expected order.")

    theme_section = text[theme_start:asr_vars_start].strip("\n")
    voice_state = text[asr_vars_start:language_start].strip("\n")
    language_section = text[language_start:about_start].strip("\n")
    about_section = text[about_start:voice_start].strip("\n")
    voice_section = text[voice_start:analytics_start].strip("\n")
    analytics_section = text[analytics_start:inner_close].strip("\n")

    replacement = """
        Column(
          modifier = Modifier.weight(1f, fill = true),
          verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
        Row(
          modifier = Modifier.fillMaxWidth()
            .background(MaterialTheme.colorScheme.surfaceContainerLow, RoundedCornerShape(16.dp))
            .padding(5.dp),
          horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
          SettingsTabOption(
            title = stringResource(R.string.settings_tab_general),
            selected = settingsTab == "general",
            onClick = { settingsTab = "general" },
            modifier = Modifier.weight(1f),
          )
          SettingsTabOption(
            title = stringResource(R.string.settings_tab_voice),
            selected = settingsTab == "voice",
            onClick = { settingsTab = "voice" },
            modifier = Modifier.weight(1f),
          )
          SettingsTabOption(
            title = stringResource(R.string.settings_tab_about),
            selected = settingsTab == "about",
            onClick = { settingsTab = "about" },
            modifier = Modifier.weight(1f),
          )
        }
        AnimatedContent(
          targetState = settingsTab,
          modifier = Modifier.weight(1f),
          label = "settings-page-transition",
        ) { currentTab ->
          Column(
            modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(14.dp),
          ) {
            when (currentTab) {
              "general" -> {
""" + theme_section + "\n\n" + language_section + "\n\n" + analytics_section + """
              }
              "voice" -> {
""" + voice_state + "\n\n" + voice_section + """
              }
              else -> {
""" + about_section + """
              }
            }
          }
        }
"""
    text = text[:scroll_start] + replacement + text[inner_close:]
    helper_marker = "@Composable\nprivate fun SettingsSectionHeading("
    tab_helper = """@Composable
private fun SettingsTabOption(
  title: String,
  selected: Boolean,
  onClick: () -> Unit,
  modifier: Modifier = Modifier,
) {
  if (selected) {
    Button(
      onClick = onClick,
      modifier = modifier.height(44.dp),
      shape = RoundedCornerShape(12.dp),
    ) {
      Text(title, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
  } else {
    OutlinedButton(
      onClick = onClick,
      modifier = modifier.height(44.dp),
      border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
      shape = RoundedCornerShape(12.dp),
    ) {
      Text(title, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
  }
}

"""
    if helper_marker not in text:
        raise RuntimeError("Settings helper insertion point not found.")
    text = text.replace(helper_marker, tab_helper + helper_marker, 1)

    # Replace the old muted accents with a crisp cobalt, teal, and violet system.
    replacements = {
        "0xFF365B83": "0xFF245BDD",
        "0xFFEAF1F6": "0xFFEAF0FF",
        "0xFFD6E0EA": "0xFFD9E3F5",
        "0xFF4D807A": "0xFF009F96",
        "0xFFEAF3F1": "0xFFDFF7F3",
        "0xFFD7E9E5": "0xFFCDEFEA",
        "0xFF7664A8": "0xFF8756D5",
        "0xFFF0EDF8": "0xFFF0E9FF",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    write(path, text)



def patch_global_model_manager() -> None:
    """Show animated progress and actionable empty states instead of a blank model catalog."""
    path = APP / "src/main/java/com/mouhamed/localai/ui/modelmanager/GlobalModelManager.kt"
    text = read(path)
    if "import androidx.compose.foundation.shape.RoundedCornerShape\n" not in text:
        text = text.replace(
            "import androidx.compose.material.icons.Icons\n",
            "import androidx.compose.foundation.shape.RoundedCornerShape\nimport androidx.compose.material.icons.Icons\n",
            1,
        )
    imports = {
        "import androidx.compose.material3.Button\n":
            "import androidx.compose.material3.Button\nimport androidx.compose.material3.CircularProgressIndicator\nimport androidx.compose.material3.TextButton\n",
        "import androidx.compose.runtime.Composable\n":
            "import androidx.compose.animation.core.RepeatMode\nimport androidx.compose.animation.core.animateFloat\n"
            "import androidx.compose.animation.core.infiniteRepeatable\nimport androidx.compose.animation.core.rememberInfiniteTransition\n"
            "import androidx.compose.animation.core.tween\nimport androidx.compose.runtime.Composable\n",
    }
    for old, new in imports.items():
        if new not in text:
            if old not in text:
                raise RuntimeError(f"Global model manager import marker missing: {old.strip()}")
            text = text.replace(old, new, 1)

    lazy_marker = """          val showSupplementaryTab = selectedTab == ModelManagerTab.SUPPLEMENTARY
          if (showSupplementaryTab && supplementaryUiState != null) {
            supplementaryModelItems(
              uiState = supplementaryUiState,
              modelItemExpandedStates = modelItemExpandedStates,
              viewModel = viewModel,
              tosViewModel = tosViewModel,
              actions = supplementaryActions,
            )
          }
          if (!showSupplementaryTab) {
            items(mainListItems, key = { it.key }) { item ->"""
    lazy_replacement = """          val showSupplementaryTab = selectedTab == ModelManagerTab.SUPPLEMENTARY
          if (showSupplementaryTab && supplementaryUiState != null) {
            when {
              loadingModelAllowlist && supplementaryModelCount == 0 -> {
                item(key = "supplementary_catalog_loading") { ModelCatalogLoadingState() }
              }
              supplementaryModelCount == 0 -> {
                item(key = "supplementary_catalog_empty") {
                  ModelCatalogEmptyState(onRetry = { viewModel.loadModelAllowlist() })
                }
              }
              else -> supplementaryModelItems(
                uiState = supplementaryUiState,
                modelItemExpandedStates = modelItemExpandedStates,
                viewModel = viewModel,
                tosViewModel = tosViewModel,
                actions = supplementaryActions,
              )
            }
          }
          if (!showSupplementaryTab) {
            if (mainListItems.isEmpty()) {
              item(key = "main_catalog_state") {
                if (loadingModelAllowlist) {
                  ModelCatalogLoadingState()
                } else {
                  ModelCatalogEmptyState(onRetry = { viewModel.loadModelAllowlist() })
                }
              }
            } else {
              items(mainListItems, key = { it.key }) { item ->"""
    if lazy_marker not in text:
        raise RuntimeError("Global model manager LazyColumn marker was not found.")
    text = text.replace(lazy_marker, lazy_replacement, 1)

    # The additional closing brace belongs to the new 'else { items(...) }' wrapper.
    end_items = """              }
            }
          }
        }
      }

      SnackbarHost("""
    if end_items not in text:
        raise RuntimeError("Global model manager item-list close marker was not found.")
    text = text.replace(end_items, """              }
            }
            }
          }
        }
      }

      SnackbarHost(""", 1)

    # Surface the retry action even if the user entered the catalog after the home-screen dialog.
    alert_marker = "  if (showTaskSelectorBottomSheet) {"
    error_dialog = """  if (uiState.loadingModelAllowlistError.isNotEmpty()) {
    AlertDialog(
      icon = { Icon(Icons.Rounded.Error, contentDescription = null, tint = MaterialTheme.colorScheme.error) },
      title = { Text(uiState.loadingModelAllowlistError) },
      text = { Text(stringResource(R.string.error_internet_connection)) },
      onDismissRequest = { viewModel.clearLoadModelAllowlistError() },
      confirmButton = {
        TextButton(onClick = { viewModel.loadModelAllowlist() }) {
          Text(stringResource(R.string.retry))
        }
      },
      dismissButton = {
        TextButton(onClick = { viewModel.clearLoadModelAllowlistError() }) {
          Text(stringResource(R.string.cancel))
        }
      },
    )
  }

"""
    if alert_marker not in text:
        raise RuntimeError("Global model manager error-dialog insertion point missing.")
    text = text.replace(alert_marker, error_dialog + alert_marker, 1)

    helper_marker = "private const val TAG ="
    helpers = """@Composable
private fun ModelCatalogLoadingState() {
  val transition = rememberInfiniteTransition(label = "catalog-loading")
  val shimmerAlpha by transition.animateFloat(
    initialValue = 0.35f,
    targetValue = 0.92f,
    animationSpec = infiniteRepeatable(
      animation = tween(durationMillis = 850),
      repeatMode = RepeatMode.Reverse,
    ),
    label = "catalog-skeleton-alpha",
  )
  Column(
    modifier = Modifier.fillMaxWidth().padding(top = 28.dp, bottom = 24.dp),
    horizontalAlignment = Alignment.CenterHorizontally,
    verticalArrangement = Arrangement.spacedBy(14.dp),
  ) {
    CircularProgressIndicator(
      modifier = Modifier.size(34.dp),
      strokeWidth = 3.dp,
      color = MaterialTheme.colorScheme.primary,
    )
    Text(
      stringResource(R.string.loading_model_list),
      style = MaterialTheme.typography.titleSmall,
      color = MaterialTheme.colorScheme.onSurfaceVariant,
    )
    repeat(3) {
      Box(
        modifier = Modifier.fillMaxWidth().height(86.dp)
          .background(
            MaterialTheme.colorScheme.surfaceContainerHigh.copy(alpha = shimmerAlpha),
            RoundedCornerShape(18.dp),
          )
      )
    }
  }
}

@Composable
private fun ModelCatalogEmptyState(onRetry: () -> Unit) {
  Column(
    modifier = Modifier.fillMaxWidth().padding(horizontal = 20.dp, vertical = 52.dp),
    horizontalAlignment = Alignment.CenterHorizontally,
    verticalArrangement = Arrangement.spacedBy(12.dp),
  ) {
    Icon(
      Icons.Rounded.Error,
      contentDescription = null,
      tint = MaterialTheme.colorScheme.primary,
      modifier = Modifier.size(36.dp),
    )
    Text(
      stringResource(R.string.model_catalog_empty_title),
      style = MaterialTheme.typography.titleMedium,
      color = MaterialTheme.colorScheme.onSurface,
    )
    Text(
      stringResource(R.string.model_catalog_empty_description),
      style = MaterialTheme.typography.bodyMedium,
      color = MaterialTheme.colorScheme.onSurfaceVariant,
      textAlign = androidx.compose.ui.text.style.TextAlign.Center,
    )
    Button(onClick = onRetry) { Text(stringResource(R.string.retry)) }
  }
}

"""
    if helper_marker not in text:
        raise RuntimeError("Global model manager helper insertion point missing.")
    text = text.replace(helper_marker, helpers + helper_marker, 1)
    write(path, text)


def update_model_list_links() -> None:
    path = APP / "src/main/java/com/mouhamed/localai/ui/modelmanager/ModelList.kt"
    text = read(path)
    start = text.find("      // Urls.")
    end = text.find("      // Models available.", start)
    if start < 0 or end < 0:
        raise RuntimeError("Model documentation/example link section was not found")
    text = text[:start] + text[end:]
    write(path, text)


def update_typography() -> None:
    path = APP / "src/main/java/com/mouhamed/localai/ui/theme/Type.kt"
    text = read(path)
    start = text.find("val AppTypography =")
    end = text.find("\nval titleMediumNarrow =", start)
    if start < 0 or end < 0:
        raise RuntimeError("AppTypography block was not found")
    block = text[start:end]
    block = re.sub(
        r"copy\(fontFamily = appFontFamily\)",
        "copy(fontFamily = appFontFamily, fontWeight = FontWeight.SemiBold)",
        block,
    )
    block = block.replace("fontWeight = FontWeight.Medium,", "fontWeight = FontWeight.Bold,")
    text = text[:start] + block + text[end:]
    text = text.replace(
        "baseline.bodyMedium.copy(fontFamily = appFontFamily, fontWeight = FontWeight.Medium)",
        "baseline.bodyMedium.copy(fontFamily = appFontFamily, fontWeight = FontWeight.SemiBold)",
    )
    write(path, text)


def update_locale_support() -> None:
    write(APP / "src/main/java/com/mouhamed/localai/AppLanguage.kt", APP_LANGUAGE_SOURCE)
    path = APP / "src/main/java/com/mouhamed/localai/MainActivity.kt"
    text = read(path)
    if "import android.content.Context\n" not in text:
        text = text.replace(
            "import android.animation.ObjectAnimator\n",
            "import android.animation.ObjectAnimator\nimport android.content.Context\n",
        )
    marker = "class MainActivity : ComponentActivity(), VirtualDevicePermissionsHost {\n"
    if marker not in text:
        raise RuntimeError("MainActivity declaration was not found")
    if "AppLanguage.wrap(newBase)" not in text:
        text = text.replace(
            marker,
            marker + "\n  override fun attachBaseContext(newBase: Context) {\n"
            "    super.attachBaseContext(AppLanguage.wrap(newBase))\n"
            "  }\n",
        )
    write(path, text)



def update_strings() -> None:
    path = APP / "src/main/res/values/strings.xml"
    xml = read(path)
    replacements = {
        "app_name": "Local AI",
        "app_name_first_part": "Local",
        "app_name_second_part": "AI",
        "gallery_news_notification_title": "Local AI updates",
        "tos_dialog_title_app": "Welcome to Local AI",
        "tos_dialog_body": "By using Local AI, you agree to use the app responsibly. Each AI model may have separate license and usage requirements. Optional usage analytics can be managed in Settings.",
        "model_unavailable_speech_services_outdated": "Speech services are missing or outdated. Update your speech provider to use this feature.",
        "model_selection_system_asr_info": "Uses Android built-in on-device speech recognition.",
        "aicore_agent_chat_only_intro": "Chat directly with the on-device AI model.",
        "supported_languages_info_tooltip": "Language downloads are managed by the speech service on your device. Open its app settings to manage installed languages.",
        "speech_engine_error_outdated_message": "This model needs a newer version of your device speech service. Update it from your app store, then try again.",
        "dino_game_ai_lane_label_aicore": "AI · On-device model",
        "promo_gemma4_description": "Gemma 4 brings capable on-device AI to phones and edge devices.",
        "gemma4_intro_part_1": "Discover on-device AI models from the",
        "gemma4_intro_part_2": ", including",
        "tos_dialog_title_gemma": "Model usage notice",
        "settings_dialog_gemma_prohibited_use_policy": "Model usage notice",
        "settings_dialog_firebase_analytics_title": "Usage diagnostics",
        "settings_dialog_firebase_analytics_description": "Share anonymous usage signals to help improve Local AI.",
        "learn_more_about_mcp": "Learn about connected tools",
        "mobile_actions_challenge_instruction_1": "1. Open Local AI and choose the Mobile Actions demo to explore supported actions.",
        "tts_voice_preview_text": "Welcome to Local AI.",
        "dino_game_bezel_brand": "LOCAL AI",
        "videomomentfinder_config_adjust_description_v2": "Local AI splits your video into short segments and analyzes them on your device so you can search it. Choose what you plan to search for, or adjust the settings below.",
        "videomomentfinder_analyzing_description_v2": "Local AI is indexing your video on your device. Once it is done, you can search for moments in plain language.",
        "videomomentfinder_analyzing_keep_open": "Keep Local AI open until analysis finishes. If you close the app, it starts over next time you open this video.",
        "disclaimer_dialog_content": "Third-party skills are not created or endorsed by the Local AI developer. The developer is not responsible for their contents, security, or data handling practices.\\n\\nUse care before providing sensitive information such as personal identification, passwords, tokens, or API keys.\\n\\nEach skill may have its own terms and privacy practices.",
        "mcp_disclaimer_dialog_content": "Third-party tool servers are not created or endorsed by the Local AI developer. The developer is not responsible for their contents, security, or data handling practices.\\n\\nUse care before connecting services or sharing sensitive information.\\n\\nEach server may have its own terms and privacy practices."
    }
    for key, value in replacements.items():
        xml = set_xml_string(xml, key, value)

    def clean_string(match: re.Match[str]) -> str:
        opening, body, closing = match.group(1), match.group(2), match.group(3)
        body = body.replace("Google AI Edge Gallery", "Local AI")
        body = body.replace("AI Edge Gallery", "Local AI")
        body = body.replace("Google is not responsible", "The Local AI developer is not responsible")
        body = body.replace("not authored or endorsed by Google", "not created or endorsed by the Local AI developer")
        body = body.replace("Welcome to AI Edge Gallery", "Welcome to Local AI")
        body = body.replace("compatible with AI Edge Gallery", "compatible with Local AI")
        return opening + body + closing

    xml = re.sub(r'(<string\b[^>]*>)(.*?)(</string>)', clean_string, xml, flags=re.S)
    write(path, xml)


def update_home() -> None:
    path = APP / "src/main/java/com/mouhamed/localai/ui/home/HomeScreen.kt"
    text = read(path)
    text = text.replace('val text1 = "Google"', 'val text1 = "Local"')
    text = text.replace('val text2 = "Local AI"', 'val text2 = "AI"')

    start = text.find("@Composable\nprivate fun IntroText(enableAnimation: Boolean)")
    if start < 0:
        raise RuntimeError("IntroText function not found")
    next_composable = text.find("\n@Composable", start + len("@Composable") + 10)
    if next_composable < 0:
        raise RuntimeError("Could not find end of IntroText function")

    intro = '''@Composable
private fun IntroText(enableAnimation: Boolean) {
  val progress =
    if (!enableAnimation) {
      1f
    } else {
      rememberDelayedAnimationProgress(
        initialDelay = TITLE_SECOND_LINE_ANIMATION_START,
        animationDurationMs = CONTENT_COMPOSABLES_ANIMATION_DURATION,
        animationLabel = "Local AI intro",
      )
    }

  Text(
    "Download a compatible AI model once, then chat and explore its capabilities directly on your phone. Supported models can run offline after download.",
    style = MaterialTheme.typography.bodyMedium,
    modifier =
      Modifier.graphicsLayer {
        alpha = progress
        translationY = (CONTENT_COMPOSABLES_OFFSET_Y.dp * (1 - progress)).toPx()
      },
  )
}
'''
    intro = intro.replace(
        '"Download a compatible AI model once, then chat and explore its capabilities directly on your phone. Supported models can run offline after download."',
        'stringResource(R.string.home_intro_text)',
    )
    text = text[:start] + intro + text[next_composable:]
    write(path, text)


def update_settings() -> None:
    path = APP / "src/main/java/com/mouhamed/localai/ui/home/SettingsDialog.kt"
    text = read(path)
    text = text.replace("import android.app.UiModeManager\n", "import android.app.Activity\nimport android.content.ContextWrapper\nimport android.app.UiModeManager\n")
    text = text.replace("import android.content.Intent\n", "")
    text = text.replace("import androidx.compose.foundation.clickable\n", "import androidx.compose.foundation.clickable\nimport androidx.compose.foundation.BorderStroke\n")
    text = text.replace("import androidx.compose.material.icons.rounded.CheckCircle\n", "import androidx.compose.material.icons.rounded.CheckCircle\nimport androidx.compose.material.icons.outlined.Send\n")
    text = text.replace("import com.google.android.gms.oss.licenses.OssLicensesMenuActivity\n", "")
    text = text.replace("import com.mouhamed.localai.BuildConfig\n", "import com.mouhamed.localai.AppLanguage\nimport com.mouhamed.localai.BuildConfig\n")
    text = text.replace("import com.mouhamed.localai.ui.common.tos.AppTosDialog\n", "")
    text = text.replace("  var showTos by remember { mutableStateOf(false) }\n", "")
    text = text.replace(") {\n  var selectedTheme by remember", ") {\n  val context = LocalContext.current\n  var selectedLanguage by remember { mutableStateOf(AppLanguage.current(context)) }\n  var legalPage by remember { mutableStateOf<String?>(null) }\n  var selectedTheme by remember")
    text = text.replace("          val context = LocalContext.current\n", "")

    if "import androidx.compose.ui.window.DialogProperties" not in text:
        text = text.replace(
            "import androidx.compose.ui.window.Dialog\n",
            "import androidx.compose.ui.window.Dialog\nimport androidx.compose.ui.window.DialogProperties\n",
        )
    if "import androidx.compose.foundation.layout.fillMaxSize" not in text:
        text = text.replace(
            "import androidx.compose.foundation.layout.fillMaxWidth\n",
            "import androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.fillMaxSize\n",
        )

    text = text.replace(
        "Dialog(onDismissRequest = onDismissed) {",
        "Dialog(\n    onDismissRequest = onDismissed,\n    properties = DialogProperties(usePlatformDefaultWidth = false),\n  ) {",
    )
    text = text.replace(
        "modifier =\n        Modifier.fillMaxWidth().clickable(",
        "modifier =\n        Modifier.fillMaxSize().clickable(",
        1,
    )
    text = text.replace("shape = RoundedCornerShape(16.dp),", "shape = RoundedCornerShape(0.dp),", 1)
    text = text.replace(
        "modifier = Modifier.padding(20.dp),",
        "modifier = Modifier.fillMaxSize().padding(20.dp),",
        1,
    )
    text = text.replace("weight(1f, fill = false)", "weight(1f, fill = true)", 1)

    text = re.sub(
        r"\s*// HF Token management\.\s*.*?(?=\s*// Third party licenses\.)",
        "\n",
        text,
        flags=re.S,
    )

    # Remove now-unused local token-entry state; gated downloads still use OAuth when required.
    text = re.sub(
        r"  var hfToken by remember \{ mutableStateOf\(modelManagerViewModel\.getTokenStatusAndData\(\)\.data\) \}\n"
        r"  val dateFormatter = remember \{\n.*?\n  \}\n"
        r"  var customHfToken by remember \{ mutableStateOf\(\"\"\) \}\n"
        r"  var isFocused by remember \{ mutableStateOf\(false\) \}\n"
        r"  val focusRequester = remember \{ FocusRequester\(\) \}\n",
        "",
        text,
        flags=re.S,
    )

    text = re.sub(
        r'\s*ClickableLink\(\s*url = "https://ai\.google\.dev/gemma/terms".*?\n\s*\)\s*',
        "\n",
        text,
        flags=re.S,
    )
    text = re.sub(
        r'\s*ClickableLink\(\s*url = "https://ai\.google\.dev/gemma/prohibited_use_policy".*?\n\s*\)\s*',
        "\n",
        text,
        flags=re.S,
    )

    about = '''
          // App language selector.
          Column(
            modifier = Modifier.fillMaxWidth().border(1.dp, MaterialTheme.colorScheme.outline, RoundedCornerShape(12.dp)).padding(10.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
          ) {
            Text(
              stringResource(R.string.app_language_title),
              style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.SemiBold),
            )
            Row(
              modifier = Modifier.fillMaxWidth().border(1.dp, MaterialTheme.colorScheme.outline, RoundedCornerShape(12.dp)).padding(10.dp),
              horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
              listOf(
                "en" to stringResource(R.string.language_english),
                "ar" to stringResource(R.string.language_arabic),
                "fr" to stringResource(R.string.language_french),
              ).forEach { (languageTag, label) ->
                OutlinedButton(
                  onClick = {
                    if (selectedLanguage != languageTag) {
                      AppLanguage.set(context, languageTag)
                      selectedLanguage = languageTag
                      // LocalContext can be a ContextThemeWrapper; walk back to the Activity
                      // before recreating so the saved locale is applied on every Android version.
                      var activityContext: Context = context
                      while (activityContext !is Activity && activityContext is ContextWrapper) {
                        activityContext = activityContext.baseContext
                      }
                      (activityContext as? Activity)?.recreate()
                    }
                  },
                  modifier = Modifier.weight(1f),
                  border = BorderStroke(
                    1.dp,
                    if (selectedLanguage == languageTag) MaterialTheme.colorScheme.primary
                    else MaterialTheme.colorScheme.outline,
                  ),
                  shape = RoundedCornerShape(14.dp),
                ) {
                  Text(
                    label,
                    fontWeight = if (selectedLanguage == languageTag) FontWeight.Bold else FontWeight.Medium,
                    maxLines = 1,
                  )
                }
              }
            }
          }

          // Local AI identity and developer information.
          Card(
            modifier = Modifier.fillMaxWidth().border(1.dp, MaterialTheme.colorScheme.outline, RoundedCornerShape(12.dp)).padding(10.dp),
            shape = RoundedCornerShape(20.dp),
          ) {
            Column(
              modifier = Modifier.padding(18.dp),
              verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
              Text(
                stringResource(R.string.about_local_ai_title),
                style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.SemiBold),
              )
              Text(
                stringResource(R.string.about_local_ai_description),
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
              )
              Text(
                stringResource(R.string.developer_label),
                style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.SemiBold),
              )
              ClickableLink(
                url = "https://t.me/mouhamed_ma",
                linkText = stringResource(R.string.telegram_contact),
                icon = Icons.Outlined.Send,
                textAlign = TextAlign.Start,
                modifier = Modifier.fillMaxWidth().border(1.dp, MaterialTheme.colorScheme.outline, RoundedCornerShape(12.dp)).padding(10.dp),
              )
              ClickableLink(
                url = "https://t.me/illctil",
                linkText = stringResource(R.string.telegram_channel),
                icon = Icons.Outlined.Send,
                textAlign = TextAlign.Start,
                modifier = Modifier.fillMaxWidth().border(1.dp, MaterialTheme.colorScheme.outline, RoundedCornerShape(12.dp)).padding(10.dp),
              )
              OutlinedButton(
                onClick = { legalPage = "privacy" },
                modifier = Modifier.fillMaxWidth(),
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline),
                shape = RoundedCornerShape(12.dp),
              ) {
                Text(stringResource(R.string.privacy_policy_title), fontWeight = FontWeight.SemiBold)
              }
              OutlinedButton(
                onClick = { legalPage = "terms" },
                modifier = Modifier.fillMaxWidth(),
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline),
                shape = RoundedCornerShape(12.dp),
              ) {
                Text(stringResource(R.string.terms_of_use_title), fontWeight = FontWeight.SemiBold)
              }
            }
          }

'''
    marker = "          // Speech Recognition Engine switcher."
    if marker not in text:
        raise RuntimeError("Settings insertion point not found")
    text = text.replace(marker, about + marker, 1)
    remove_start = text.find("          // Third party licenses.")
    button_row = text.find("        // Button row.", remove_start)
    remove_end = text.rfind("        }", remove_start, button_row)
    if remove_start < 0 or button_row < 0 or remove_end < 0:
        raise RuntimeError("Settings license and terms sections were not found")
    text = text[:remove_start] + text[remove_end:]
    tos_start = text.find("  if (showTos) {")
    if tos_start >= 0:
        tos_end = text.find("\n}\n\n@StringRes", tos_start)
        if tos_end < 0:
            raise RuntimeError("Old terms dialog block could not be removed")
        text = text[:tos_start] + text[tos_end + 1:]
    text = text.replace(
        "Button(onClick = { onDismissed() }) { Text(stringResource(R.string.close)) }",
        "OutlinedButton(\n            onClick = { onDismissed() },\n            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline),\n            shape = RoundedCornerShape(12.dp),\n          ) { Text(stringResource(R.string.close), fontWeight = FontWeight.SemiBold) }",
    )
    write(path, text)

    marker = "\n}\n\n@StringRes\nprivate fun themeLabelRes"
    legal_page_code = """
  legalPage?.let { page ->
    val isPrivacy = page == "privacy"
    LegalDocumentDialog(
      title = stringResource(if (isPrivacy) R.string.privacy_policy_title else R.string.terms_of_use_title),
      body = stringResource(if (isPrivacy) R.string.privacy_policy_body else R.string.terms_of_use_body),
      onDismissed = { legalPage = null },
    )
  }
}

@Composable
private fun LegalDocumentDialog(title: String, body: String, onDismissed: () -> Unit) {
  Dialog(onDismissRequest = onDismissed, properties = DialogProperties(usePlatformDefaultWidth = false)) {
    Card(modifier = Modifier.fillMaxSize(), shape = RoundedCornerShape(0.dp)) {
      Column(modifier = Modifier.fillMaxSize().padding(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Text(title, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        Text(body, style = MaterialTheme.typography.bodyMedium, modifier = Modifier.weight(1f).verticalScroll(rememberScrollState()))
        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
          OutlinedButton(onClick = onDismissed, border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline), shape = RoundedCornerShape(12.dp)) {
            Text(stringResource(R.string.close), fontWeight = FontWeight.SemiBold)
          }
        }
      }
    }
  }
}

@StringRes
private fun themeLabelRes
"""
    if marker not in text:
        raise RuntimeError("Settings legal-page insertion marker was not found")
    text = text.replace(marker, "\n" + legal_page_code, 1)
    write(path, text)



def restyle_settings_ui() -> None:
    """Polish the full-screen settings UI with themed sections and clear iconography."""
    path = APP / "src/main/java/com/mouhamed/localai/ui/home/SettingsDialog.kt"
    text = read(path)
    text = text.replace(
        "import androidx.compose.foundation.border\n",
        "import androidx.compose.foundation.border\nimport androidx.compose.foundation.background\n",
        1,
    )
    text = text.replace(
        "import androidx.compose.material.icons.rounded.CheckCircle\n",
        """import androidx.compose.material.icons.rounded.CheckCircle
import androidx.compose.material.icons.rounded.Tune
import androidx.compose.material.icons.rounded.Palette
import androidx.compose.material.icons.rounded.Language
import androidx.compose.material.icons.rounded.Info
import androidx.compose.material.icons.rounded.GraphicEq
import androidx.compose.material.icons.rounded.Analytics
import androidx.compose.material.icons.rounded.PrivacyTip
import androidx.compose.material.icons.rounded.Description
import androidx.compose.material.icons.rounded.Close
""",
        1,
    )
    text = text.replace(
        "import androidx.compose.ui.graphics.SolidColor\n",
        "import androidx.compose.ui.graphics.SolidColor\nimport androidx.compose.ui.graphics.Color\nimport androidx.compose.ui.graphics.vector.ImageVector\n",
        1,
    )

    # Gradient hero header.
    start = text.find("        // Dialog title and subtitle.")
    end = text.find("        Column(\n          modifier = Modifier.verticalScroll", start)
    if start < 0 or end < 0:
        raise RuntimeError("Settings header markers were not found")
    hero = """
        Box(
          modifier = Modifier.fillMaxWidth().background(
            color = MaterialTheme.colorScheme.primary,
            shape = RoundedCornerShape(22.dp),
          ).padding(horizontal = 18.dp, vertical = 20.dp),
        ) {
          Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.dp)) {
            Box(modifier = Modifier.background(Color.White.copy(alpha = 0.18f), CircleShape).padding(13.dp)) {
              Icon(Icons.Rounded.Tune, contentDescription = null, tint = Color.White)
            }
            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
              Text(stringResource(R.string.drawer_settings_label), style = MaterialTheme.typography.titleLarge.copy(fontWeight = FontWeight.Bold), color = Color.White)
              Text("Local AI · v" + BuildConfig.VERSION_NAME, style = MaterialTheme.typography.labelMedium, color = Color.White.copy(alpha = 0.88f))
            }
            IconButton(onClick = onDismissed) {
              Icon(Icons.Rounded.Close, contentDescription = null, tint = Color.White)
            }
          }
        }
"""
    text = text[:start] + hero + text[end:]

    # Theme card.
    start = text.find("          // Theme switcher.")
    end = text.find("          val selectedAsrEngine by", start)
    if start < 0 or end < 0:
        raise RuntimeError("Theme selector markers were not found")
    block = text[start:end]
    block = block.replace(
        "Column(modifier = Modifier.fillMaxWidth().semantics(mergeDescendants = true) {})",
        """Column(
            modifier = Modifier.fillMaxWidth()
              .background(MaterialTheme.colorScheme.surfaceContainerLow, RoundedCornerShape(22.dp))
              .border(1.dp, MaterialTheme.colorScheme.outlineVariant, RoundedCornerShape(22.dp))
              .padding(16.dp)
              .semantics(mergeDescendants = true) {},
            verticalArrangement = Arrangement.spacedBy(12.dp),
          )""",
        1,
    )
    block = block.replace(
        """Text(
              stringResource(R.string.theme_title),
              style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Medium),
            )""",
        """SettingsSectionHeading(
              title = stringResource(R.string.theme_title),
              icon = Icons.Rounded.Palette,
              accent = Color(0xFF527CB8),
              iconBackground = Color(0xFFEAF1FA),
            )""",
        1,
    )
    text = text[:start] + block + text[end:]

    # Language card.
    start = text.find("          // App language selector.")
    end = text.find("          // Local AI identity and developer information.", start)
    if start < 0 or end < 0:
        raise RuntimeError("Language selector markers were not found")
    language = """
          // App language selector.
          Card(
            modifier = Modifier.fillMaxWidth().border(1.dp, MaterialTheme.colorScheme.outlineVariant, RoundedCornerShape(22.dp)),
            shape = RoundedCornerShape(22.dp),
          ) {
            Column(
              modifier = Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.surfaceContainerLow, RoundedCornerShape(22.dp)).padding(16.dp),
              verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
              SettingsSectionHeading(
                title = stringResource(R.string.app_language_title),
                icon = Icons.Rounded.Language,
                accent = Color(0xFF258F88),
                iconBackground = Color(0xFFE8F5F2),
              )
              Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf(
                  "en" to stringResource(R.string.language_english),
                  "ar" to stringResource(R.string.language_arabic),
                  "fr" to stringResource(R.string.language_french),
                ).forEach { (languageTag, label) ->
                  val chooseLanguage = {
                    if (selectedLanguage != languageTag) {
                      AppLanguage.set(context, languageTag)
                      selectedLanguage = languageTag
                      (context as? Activity)?.recreate()
                    }
                  }
                  if (selectedLanguage == languageTag) {
                    Button(onClick = chooseLanguage, modifier = Modifier.weight(1f), shape = RoundedCornerShape(14.dp)) {
                      Text(label, fontWeight = FontWeight.Bold, maxLines = 1)
                    }
                  } else {
                    OutlinedButton(onClick = chooseLanguage, modifier = Modifier.weight(1f), border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant), shape = RoundedCornerShape(14.dp)) {
                      Text(label, fontWeight = FontWeight.Medium, maxLines = 1)
                    }
                  }
                }
              }
            }
          }

"""
    text = text[:start] + language + text[end:]

    # About card with colored Telegram and legal-document actions.
    start = text.find("          // Local AI identity and developer information.")
    end = text.find("          // Speech Recognition Engine switcher.", start)
    if start < 0 or end < 0:
        raise RuntimeError("About section markers were not found")
    about = """
          // Local AI identity and developer information.
          Card(
            modifier = Modifier.fillMaxWidth().border(1.dp, MaterialTheme.colorScheme.outlineVariant, RoundedCornerShape(20.dp)),
            shape = RoundedCornerShape(24.dp),
          ) {
            Column(
              modifier = Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.surfaceContainerLow, RoundedCornerShape(24.dp)).padding(18.dp),
              verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
              SettingsSectionHeading(
                title = stringResource(R.string.about_local_ai_title),
                icon = Icons.Rounded.Info,
                accent = Color(0xFF7664A8),
                iconBackground = Color(0xFFF0EDF8),
              )
              Text(stringResource(R.string.about_local_ai_description), style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
              Text(stringResource(R.string.developer_label), style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Bold))
              ClickableLink(
                url = "https://t.me/mouhamed_ma",
                linkText = stringResource(R.string.telegram_contact),
                icon = Icons.Outlined.Send,
                textAlign = TextAlign.Start,
                modifier = Modifier.fillMaxWidth().background(Color(0xFFEAF1FA), RoundedCornerShape(15.dp)).border(1.dp, Color(0xFFD7E2F1), RoundedCornerShape(15.dp)).padding(12.dp),
              )
              ClickableLink(
                url = "https://t.me/illctil",
                linkText = stringResource(R.string.telegram_channel),
                icon = Icons.Outlined.Send,
                textAlign = TextAlign.Start,
                modifier = Modifier.fillMaxWidth().background(Color(0xFFE8F5F2), RoundedCornerShape(15.dp)).border(1.dp, Color(0xFFD2EAE5), RoundedCornerShape(15.dp)).padding(12.dp),
              )
              OutlinedButton(
                onClick = { legalPage = "privacy" },
                modifier = Modifier.fillMaxWidth(),
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                shape = RoundedCornerShape(14.dp),
              ) {
                Icon(Icons.Rounded.PrivacyTip, contentDescription = null, tint = Color(0xFF7664A8))
                Text(stringResource(R.string.privacy_policy_title), fontWeight = FontWeight.SemiBold)
              }
              OutlinedButton(
                onClick = { legalPage = "terms" },
                modifier = Modifier.fillMaxWidth(),
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant),
                shape = RoundedCornerShape(14.dp),
              ) {
                Icon(Icons.Rounded.Description, contentDescription = null, tint = Color(0xFF258F88))
                Text(stringResource(R.string.terms_of_use_title), fontWeight = FontWeight.SemiBold)
              }
            }
          }

"""
    text = text[:start] + about + text[end:]

    # Speech/audio panel and analytics panel.
    start = text.find("          // Speech Recognition Engine switcher.")
    if start >= 0:
        block = text[start:]
        block = block.replace(
            "modifier = Modifier.fillMaxWidth().semantics(mergeDescendants = true) {},\n            verticalArrangement = Arrangement.spacedBy(4.dp),",
            """modifier = Modifier.fillMaxWidth()
              .background(MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.22f), RoundedCornerShape(22.dp))
              .border(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.18f), RoundedCornerShape(22.dp))
              .padding(16.dp)
              .semantics(mergeDescendants = true) {},
            verticalArrangement = Arrangement.spacedBy(12.dp),""",
            1,
        )
        block = block.replace(
            """Text(
              stringResource(R.string.asr_engine_title),
              style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Medium),
            )""",
            """SettingsSectionHeading(
              title = stringResource(R.string.asr_engine_title),
              icon = Icons.Rounded.GraphicEq,
              accent = Color(0xFF248A9B),
              iconBackground = Color(0xFFEAF5F7),
            )""",
            1,
        )
        analytics_marker = "            Row(\n              modifier = Modifier.fillMaxWidth().semantics(mergeDescendants = true) {},"
        position = block.find(analytics_marker)
        if position >= 0:
            analytics = block[position:]
            analytics = analytics.replace(
                analytics_marker,
                """            Row(
              modifier = Modifier.fillMaxWidth()
                .background(MaterialTheme.colorScheme.surfaceContainerHigh, RoundedCornerShape(20.dp))
                .border(1.dp, MaterialTheme.colorScheme.outlineVariant, RoundedCornerShape(20.dp))
                .padding(16.dp)
                .semantics(mergeDescendants = true) {},""",
                1,
            )
            analytics = analytics.replace(
                "horizontalArrangement = Arrangement.SpaceBetween,\n            ) {",
                """horizontalArrangement = Arrangement.spacedBy(12.dp),
            ) {
              Box(modifier = Modifier.background(MaterialTheme.colorScheme.tertiaryContainer, CircleShape).padding(10.dp)) {
                Icon(Icons.Rounded.Analytics, contentDescription = null, tint = MaterialTheme.colorScheme.tertiary)
              }""",
                1,
            )
            block = block[:position] + analytics
        text = text[:start] + block

    # Full-width close button.
    old_close = """        Row(
          modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
          horizontalArrangement = Arrangement.End,
        ) {
          // Close button
          OutlinedButton(
            onClick = { onDismissed() },
            border = BorderStroke(1.dp, MaterialTheme.colorScheme.outline),
            shape = RoundedCornerShape(12.dp),
          ) { Text(stringResource(R.string.close), fontWeight = FontWeight.SemiBold) }
        }"""
    new_close = """        Button(
          onClick = onDismissed,
          modifier = Modifier.fillMaxWidth().height(52.dp),
          shape = RoundedCornerShape(16.dp),
        ) {
          Icon(Icons.Rounded.Close, contentDescription = null, tint = Color.White)
          Text(stringResource(R.string.close), fontWeight = FontWeight.Bold)
        }"""
    text = text.replace(old_close, new_close, 1)
    text = text.replace(
        "modifier = Modifier.fillMaxSize().padding(20.dp),",
        "modifier = Modifier.fillMaxSize().padding(horizontal = 16.dp, vertical = 14.dp),",
        1,
    )
    text = text.replace(
        "verticalArrangement = Arrangement.spacedBy(16.dp),\n        ) {",
        "verticalArrangement = Arrangement.spacedBy(14.dp),\n        ) {",
        1,
    )

    helper = '''
@Composable
private fun SettingsSectionHeading(
  title: String,
  icon: ImageVector,
  accent: Color,
  iconBackground: Color,
) {
  Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
    Box(modifier = Modifier.background(iconBackground, CircleShape).padding(10.dp)) {
      Icon(imageVector = icon, contentDescription = null, tint = accent)
    }
    Text(text = title, style = MaterialTheme.typography.titleMedium.copy(fontWeight = FontWeight.Bold))
  }
}

'''
    helper_marker = "@Composable\nprivate fun LegalDocumentDialog"
    if helper_marker not in text:
        raise RuntimeError("Settings section helper insertion point was not found")
    text = text.replace(helper_marker, helper + helper_marker, 1)
    text = text.replace(
        "Modifier.fillMaxSize().clickable(",
        "Modifier.fillMaxSize().padding(10.dp).clickable(",
        1,
    )
    text = text.replace(
        "shape = RoundedCornerShape(0.dp),",
        "shape = RoundedCornerShape(28.dp),",
        1,
    )
    text = text.replace(
        "Modifier.fillMaxSize().padding(horizontal = 16.dp, vertical = 14.dp)",
        "Modifier.fillMaxSize().padding(horizontal = 18.dp, vertical = 18.dp)",
        1,
    )
    text = text.replace(
        "Card(modifier = Modifier.fillMaxSize(), shape = RoundedCornerShape(0.dp))",
        "Card(modifier = Modifier.fillMaxSize().padding(10.dp), shape = RoundedCornerShape(28.dp))",
        1,
    )
    write(path, text)


def polish_settings_screen() -> None:
    """Make settings a full-window page with a restrained navy/teal icon system."""
    path = APP / "src/main/java/com/mouhamed/localai/ui/home/SettingsDialog.kt"
    text = read(path)
    outer = "Modifier.fillMaxSize().padding(10.dp).clickable("
    if outer not in text:
        raise RuntimeError("Full-screen settings container marker was not found.")
    text = text.replace(outer, "Modifier.fillMaxSize().padding(8.dp).clickable(", 1)
    # Keep all four corners rounded for a balanced full-window settings page.
    text = text.replace("Color(0xFF527CB8)", "Color(0xFF0C1A31)")
    text = text.replace("Color(0xFFEAF1FA)", "MaterialTheme.colorScheme.primaryContainer")
    text = text.replace("Color(0xFFD7E2F1)", "MaterialTheme.colorScheme.outlineVariant")
    text = text.replace("Color(0xFF7664A8)", "Color(0xFF0C1A31)")
    text = text.replace(
        "icon = Icons.Rounded.Info,\n                accent = Color(0xFF0C1A31),\n                iconBackground = MaterialTheme.colorScheme.primaryContainer,",
        "icon = Icons.Rounded.Info,\n                accent = Color(0xFF4D807A),\n                iconBackground = MaterialTheme.colorScheme.primaryContainer,",
        1,
    )
    text = text.replace(
        "Box(modifier = Modifier.background(MaterialTheme.colorScheme.tertiaryContainer, CircleShape).padding(10.dp))",
        "Box(modifier = Modifier.background(MaterialTheme.colorScheme.primaryContainer, CircleShape).padding(10.dp))",
        1,
    )
    text = text.replace(
        "Icon(Icons.Rounded.Analytics, contentDescription = null, tint = MaterialTheme.colorScheme.tertiary)",
        "Icon(Icons.Rounded.Analytics, contentDescription = null, tint = Color(0xFF4D807A))",
        1,
    )
    text = text.replace("Color(0xFFF0EDF8)", "MaterialTheme.colorScheme.primaryContainer")
    text = text.replace("Color(0xFF258F88)", "Color(0xFF4D807A)")
    text = text.replace("Color(0xFF248A9B)", "Color(0xFF4D807A)")
    text = text.replace("Color(0xFFE8F5F2)", "MaterialTheme.colorScheme.primaryContainer")
    text = text.replace("Color(0xFFEAF5F7)", "MaterialTheme.colorScheme.primaryContainer")
    text = text.replace("Color(0xFFD2EAE5)", "MaterialTheme.colorScheme.outlineVariant")
    write(path, text)


def brand_home_title() -> None:
    path = APP / "src/main/java/com/mouhamed/localai/ui/home/HomeScreen.kt"
    text = read(path)
    text = text.replace('val text1 = "Google"', 'val text1 = "Local"')
    text = text.replace('val text2 = "Local AI"', 'val text2 = "AI"')
    text = text.replace('val text2 = "AI Edge Gallery"', 'val text2 = "AI"')
    write(path, text)


def optimize_startup_and_home() -> None:
    """Remove only the artificial startup delay; preserve the original animated home UI."""
    activity_path = APP / "src/main/java/com/mouhamed/localai/MainActivity.kt"
    activity = read(activity_path)
    delayed_fallback = """    // Set the content when the system-provided splash screen is not shown.
    //
    // This is necessary on some Android versions where the splash screen is optimized away (e.g.,
    // after a force-quit) to ensure the main content is displayed immediately and correctly.
    lifecycleScope.launch {
      delay(1000)
      if (!splashScreenAboutToExit) {
        setContent()
      }
    }
"""
    if delayed_fallback in activity:
        activity = activity.replace(
            delayed_fallback,
            "    // Prepare Compose immediately; Android handles the splash transition.\n    setContent()\n",
            1,
        )
    activity = activity.replace("  private var splashScreenAboutToExit: Boolean = false\n", "", 1)
    activity = activity.replace("      splashScreenAboutToExit = true\n\n", "", 1)
    activity = activity.replace("import android.view.WindowManager\n", "", 1)
    activity = activity.replace(
        "    // Keep the screen on while the app is running for better demo experience.\n"
        "    window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)\n",
        "",
        1,
    )
    write(activity_path, activity)



def fix_startup_flow() -> None:
    """Initialize AndroidX SplashScreen before super and let Android dismiss it normally."""
    path = APP / "src/main/java/com/mouhamed/localai/MainActivity.kt"
    activity = read(path)
    marker = "  override fun onCreate(savedInstanceState: Bundle?) {\n"
    if marker not in activity:
        raise RuntimeError("MainActivity onCreate was not found.")
    if "installSplashScreen()" not in activity:
        activity = activity.replace(
            marker,
            marker + "    // AndroidX requires splash installation before super.onCreate().\n"
            "    installSplashScreen()\n",
            1,
        )
    elif activity.find("installSplashScreen()") > activity.find("super.onCreate(null)"):
        activity = activity.replace(
            "    // We intentionally pass null to discard the saved instance state bundle.\n"
            "    // This prevents Jetpack Compose from automatically restoring the previous screen\n"
            "    // and forces the app to start cleanly on the Home Screen after an OS kill.\n"
            "    super.onCreate(null)",
            "    // AndroidX SplashScreen must be installed before the Activity is created.\n"
            "    installSplashScreen()\n"
            "    // Do not restore stale navigation state after an OS kill.\n"
            "    super.onCreate(null)",
            1,
        )
    activity = activity.replace(
        "    modelManagerViewModel.loadModelAllowlist()\n\n"
        "    // Show splash screen.\n"
        "    val splashScreen = installSplashScreen()\n\n",
        "",
        1,
    )
    listener_start = activity.find("    splashScreen.setOnExitAnimationListener {")
    if listener_start >= 0:
        listener_end = activity.find("    SystemBars.configureEdgeToEdge(window)", listener_start)
        if listener_end < 0:
            raise RuntimeError("Could not locate the end of the splash animation block.")
        activity = activity[:listener_start] + activity[listener_end:]
    activity = activity.replace(
        "    // Prepare Compose immediately behind the system splash screen; no artificial blank wait.\n"
        "    setContent()\n",
        "    // Render the first frame immediately; Android handles splash dismissal.\n"
        "    setContent()\n"
        "    // Start remote model-list loading only after the first frame is scheduled.\n"
        "    modelManagerViewModel.loadModelAllowlist()\n",
        1,
    )
    if "splashScreen.setOnExitAnimationListener" in activity:
        raise RuntimeError("Manual splash callback remains in MainActivity.")
    write(path, activity)



def patch_json_fetch_timeout() -> None:
    """Prevent synchronous HttpURLConnection requests from holding the startup loader forever."""
    path = APP / "src/main/java/com/mouhamed/localai/common/Utils.kt"
    text = read(path)
    old = """    val connection = URL(url).openConnection() as HttpURLConnection
    connection.requestMethod = "GET"
    connection.connect()
"""
    new = """    val connection = URL(url).openConnection() as HttpURLConnection
    connection.requestMethod = "GET"
    // Model-catalog startup must not wait forever on a stalled DNS/TLS/HTTP connection.
    connection.connectTimeout = 5_000
    connection.readTimeout = 10_000
    connection.instanceFollowRedirects = true
    connection.useCaches = false
    connection.connect()
"""
    if old not in text:
        if "connection.connectTimeout = 5_000" in text and "connection.readTimeout = 10_000" in text:
            return
        raise RuntimeError("Could not locate the shared JSON HTTP connection setup.")
    text = text.replace(old, new, 1)
    write(path, text)


def patch_model_allowlist_fallback() -> None:
    """Load a packaged model catalog when the versioned network catalog is unavailable."""
    path = APP / "src/main/java/com/mouhamed/localai/ui/modelmanager/ModelManagerViewModel.kt"
    text = read(path)
    old_fetch = """                val data = allowlistFetcher(url)
                modelAllowlist = data?.jsonObj

                if (modelAllowlist == null) {
                  Log.w(
                    TAG,
                    "Failed to load model allowlist from internet. Trying to load it from disk",
                  )
                  modelAllowlist = readModelAllowlistFromDisk()
                } else {
                  Log.d(TAG, "Done: loading model allowlist from internet")
                  saveModelAllowlistToDisk(modelAllowlistContent = data?.textContent ?: "{}")
                }"""
    new_fetch = """                val data =
                  withTimeoutOrNull(15_000L) {
                    try {
                      allowlistFetcher(url)
                    } catch (networkError: CancellationException) {
                      throw networkError
                    } catch (networkError: Exception) {
                      Log.w(TAG, "Remote model catalog is unavailable; trying local catalogs.", networkError)
                      null
                    }
                  }
                if (data == null) {
                  Log.w(TAG, "Remote model catalog request timed out or failed; using local catalogs.")
                }
                modelAllowlist = data?.jsonObj

                if (modelAllowlist == null) {
                  Log.w(TAG, "Remote model catalog was unavailable. Trying the saved catalog.")
                  modelAllowlist = readModelAllowlistFromDisk()
                }
                if (modelAllowlist == null) {
                  Log.w(TAG, "Saved model catalog was unavailable. Trying the bundled catalog.")
                  modelAllowlist = readBundledModelAllowlist()
                }
                if (modelAllowlist != null && data?.jsonObj != null) {
                  Log.d(TAG, "Done: loading model allowlist from internet")
                  saveModelAllowlistToDisk(modelAllowlistContent = data.textContent)
                }"""
    if old_fetch not in text:
        raise RuntimeError("Model allowlist network loading block was not found.")
    text = text.replace(old_fetch, new_fetch, 1)

    failed_state = """                _uiState.update {
                  it.copy(loadingModelAllowlistError = "Failed to load model list")
                }"""
    if failed_state not in text:
        raise RuntimeError("Model catalog empty-state update was not found.")
    text = text.replace(
        failed_state,
        """                _uiState.update {
                  it.copy(
                    loadingModelAllowlist = false,
                    loadingModelAllowlistError = "Failed to load model list",
                  )
                }""",
        1,
    )

    catch_state = """            } catch (e: Exception) {
              Log.e(TAG, "Failed to load model allowlist", e)
            }"""
    if catch_state not in text:
        raise RuntimeError("Model catalog catch block was not found.")
    text = text.replace(
        catch_state,
        """            } catch (e: Exception) {
              Log.e(TAG, "Failed to load model allowlist", e)
              _uiState.update {
                it.copy(
                  loadingModelAllowlist = false,
                  loadingModelAllowlistError = "Failed to load model list",
                )
              }
            }""",
        1,
    )

    disk_marker = "  private fun createEmptyUiState(): ModelManagerUiState {"
    bundled_reader = """  private fun readBundledModelAllowlist(): ModelAllowlist? {
    return try {
      val content =
        context.resources.openRawResource(R.raw.local_ai_model_allowlist)
          .bufferedReader()
          .use { it.readText() }
      val parsed = Gson().fromJson(content, ModelAllowlist::class.java)
      if (parsed != null) {
        saveModelAllowlistToDisk(modelAllowlistContent = content)
      }
      parsed
    } catch (e: Exception) {
      Log.e(TAG, "Failed to read bundled model catalog", e)
      null
    }
  }

"""
    if disk_marker not in text:
        raise RuntimeError("Bundled allowlist reader insertion point was not found.")
    text = text.replace(disk_marker, bundled_reader + disk_marker, 1)
    write(path, text)


def unify_brand_palette() -> None:
    """Use the supplied navy/white identity throughout Material and app surfaces."""
    color_path = APP / "src/main/java/com/mouhamed/localai/ui/theme/Color.kt"
    color = read(color_path)
    values = {
        "primaryLight": "0xFF245BDD",
        "onPrimaryLight": "0xFFFFFFFF",
        "primaryContainerLight": "0xFFDCE8FF",
        "onPrimaryContainerLight": "0xFF173B8C",
        "secondaryLight": "0xFF009F96",
        "onSecondaryLight": "0xFFFFFFFF",
        "secondaryContainerLight": "0xFFD5F5F1",
        "onSecondaryContainerLight": "0xFF004E49",
        "tertiaryLight": "0xFF8756D5",
        "onTertiaryLight": "0xFFFFFFFF",
        "tertiaryContainerLight": "0xFFEEE4FF",
        "onTertiaryContainerLight": "0xFF351A6B",
        "backgroundLight": "0xFFF4F6FB",
        "onBackgroundLight": "0xFF172338",
        "surfaceLight": "0xFFFFFFFF",
        "onSurfaceLight": "0xFF172338",
        "surfaceVariantLight": "0xFFE9EEF7",
        "onSurfaceVariantLight": "0xFF56647A",
        "surfaceContainerLowestLight": "0xFFFFFFFF",
        "surfaceContainerLowLight": "0xFFF7F8FC",
        "surfaceContainerLight": "0xFFEDF1F8",
        "surfaceContainerHighLight": "0xFFE4EAF4",
        "surfaceContainerHighestLight": "0xFFD9E1EE",
        "outlineLight": "0xFF77849A",
        "outlineVariantLight": "0xFFD5DEEB",
        "inversePrimaryLight": "0xFFC3D5FF",
        "surfaceDimLight": "0xFFE2E7EF",
        "surfaceBrightLight": "0xFFFFFFFF",
        "primaryDark": "0xFFA9C4FF",
        "onPrimaryDark": "0xFF0B2453",
        "primaryContainerDark": "0xFF1C3D77",
        "onPrimaryContainerDark": "0xFFE2ECFF",
        "secondaryDark": "0xFF68DCD1",
        "onSecondaryDark": "0xFF062D29",
        "secondaryContainerDark": "0xFF0D4845",
        "onSecondaryContainerDark": "0xFFD2FAF5",
        "tertiaryDark": "0xFFC8A8FF",
        "onTertiaryDark": "0xFF32165E",
        "tertiaryContainerDark": "0xFF492B74",
        "onTertiaryContainerDark": "0xFFF2E7FF",
        "backgroundDark": "0xFF070E1A",
        "onBackgroundDark": "0xFFF4F7FF",
        "surfaceDark": "0xFF0D1728",
        "onSurfaceDark": "0xFFF4F7FF",
        "surfaceVariantDark": "0xFF202E44",
        "onSurfaceVariantDark": "0xFFB7C4D8",
        "surfaceContainerLowestDark": "0xFF080F1D",
        "surfaceContainerLowDark": "0xFF111F33",
        "surfaceContainerDark": "0xFF17263B",
        "surfaceContainerHighDark": "0xFF1E304A",
        "surfaceContainerHighestDark": "0xFF293D5A",
        "outlineDark": "0xFF8FA2BE",
        "outlineVariantDark": "0xFF344963",
        "inversePrimaryDark": "0xFF245BDD",
        "surfaceDimDark": "0xFF060B14",
        "surfaceBrightDark": "0xFF2A3F5F",
    }

    for name, value in values.items():
        pattern = re.compile(r"(val\s+" + re.escape(name) + r"\s*=\s*Color\()0x[0-9A-Fa-f]{8}(\))")
        color, count = pattern.subn(lambda match: match.group(1) + value + match.group(2), color, count=1)
        if count != 1:
            raise RuntimeError(f"Could not update the brand color: {name}")
    write(color_path, color)

    theme_path = APP / "src/main/java/com/mouhamed/localai/ui/theme/Theme.kt"
    theme = read(theme_path)
    light_start = theme.find("val lightCustomColors =")
    dark_start = theme.find("val darkCustomColors =", light_start)
    custom_end = theme.find("val MaterialTheme.customColors", dark_start)
    if light_start < 0 or dark_start < 0 or custom_end < 0:
        raise RuntimeError("Custom theme palette sections were not found.")
    light = """val lightCustomColors =
  CustomColors(
    appTitleGradientColors = listOf(primaryLight, primaryLight),
    tabHeaderBgColor = primaryLight,
    taskCardBgColor = surfaceContainerLowestLight,
    taskBgColors = List(4) { surfaceContainerLowLight },
    taskBgGradientColors = List(4) { listOf(primaryLight, primaryLight) },
    taskIconColors = List(4) { Color(0xFF4D807A) },
    taskIconShapeBgColor = Color.White,
    homeBottomGradient = listOf(Color.Transparent, Color.Transparent),
    userBubbleBgColor = primaryContainerLight,
    agentBubbleBgColor = surfaceContainerLight,
    linkColor = primaryLight,
    successColor = Color(0xFF3D860B),
    positiveStrokeColor = Color(0xFF3D860B),
    negativeStrokeColor = errorLight,
    lassoStrokeColor = primaryLight,
    recordButtonBgColor = Color(0xFFB94A48),
    waveFormBgColor = Color(0xFF9AA4B2),
    modelInfoIconColor = outlineLight,
    warningContainerColor = Color(0xFFFFF4DE),
    warningTextColor = Color(0xFF8A5A00),
    errorContainerColor = errorContainerLight,
    errorTextColor = errorLight,
    newFeatureContainerColor = primaryContainerLight,
    newFeatureTextColor = onPrimaryContainerLight,
    bgStarColor = Color.Transparent,
    promoBannerBgBrush = Brush.verticalGradient(listOf(Color.Transparent, Color.Transparent)),
    promoBannerIconBgBrush = Brush.verticalGradient(listOf(primaryLight.copy(alpha = 0.08f), primaryLight.copy(alpha = 0.08f))),
    cameraHudGlowColor = primaryLight,
    onCameraHudGlowColor = onPrimaryLight,
    vocabGamePalette = lightVocabGamePalette,
  )

"""
    dark = """val darkCustomColors =
  CustomColors(
    appTitleGradientColors = listOf(primaryDark, primaryDark),
    tabHeaderBgColor = primaryDark,
    taskCardBgColor = surfaceContainerHighDark,
    taskBgColors = List(4) { surfaceContainerDark },
    taskBgGradientColors = List(4) { listOf(primaryDark, primaryDark) },
    taskIconColors = List(4) { Color(0xFF7FB9B0) },
    taskIconShapeBgColor = Color(0xFF1B2B42),
    homeBottomGradient = listOf(Color.Transparent, Color.Transparent),
    userBubbleBgColor = primaryContainerDark,
    agentBubbleBgColor = surfaceContainerHighDark,
    linkColor = primaryDark,
    successColor = Color(0xFFA1CE83),
    positiveStrokeColor = Color(0xFFA1CE83),
    negativeStrokeColor = errorDark,
    lassoStrokeColor = primaryDark,
    recordButtonBgColor = Color(0xFFB94A48),
    waveFormBgColor = Color(0xFF78869A),
    modelInfoIconColor = outlineDark,
    warningContainerColor = Color(0xFF47391F),
    warningTextColor = Color(0xFFFFD18A),
    errorContainerColor = errorContainerDark,
    errorTextColor = errorDark,
    newFeatureContainerColor = primaryContainerDark,
    newFeatureTextColor = onPrimaryContainerDark,
    bgStarColor = Color.Transparent,
    promoBannerBgBrush = Brush.verticalGradient(listOf(Color.Transparent, Color.Transparent)),
    promoBannerIconBgBrush = Brush.verticalGradient(listOf(primaryDark.copy(alpha = 0.08f), primaryDark.copy(alpha = 0.08f))),
    cameraHudGlowColor = primaryDark,
    onCameraHudGlowColor = onPrimaryDark,
    vocabGamePalette = darkVocabGamePalette,
  )

"""
    theme = theme[:light_start] + light + dark + theme[custom_end:]
    write(theme_path, theme)


def update_chat_quality_prompt() -> None:
    path = APP / "src/main/java/com/mouhamed/localai/common/SystemPromptHelper.kt"
    text = read(path)
    text = text.replace(
        "import com.mouhamed.localai.data.SystemPromptRepository\n",
        "import com.mouhamed.localai.data.BuiltInTaskId\nimport com.mouhamed.localai.data.SystemPromptRepository\n",
        1,
    )
    old = """  suspend fun getEffectiveSystemPrompt(repo: SystemPromptRepository?, task: Task): String {
    if (repo == null) return task.defaultSystemPrompt
    val customPrompt = repo.getCustomSystemPrompt(task.id).firstOrNull()
    return customPrompt ?: task.defaultSystemPrompt
  }"""
    new = """  suspend fun getEffectiveSystemPrompt(repo: SystemPromptRepository?, task: Task): String {
    val customPrompt = repo?.getCustomSystemPrompt(task.id)?.firstOrNull()
    val basePrompt = customPrompt ?: task.defaultSystemPrompt
    if (task.id != BuiltInTaskId.LLM_CHAT && task.id != BuiltInTaskId.LLM_TEST) {
      return basePrompt
    }
    val responseQualityInstructions = \"""
      You are Local AI, a careful on-device assistant.
      Respond in the same language as the user's latest message. If the user writes in Arabic, use clear, natural Arabic with correct spelling and punctuation; if the user writes in French, use correct French; otherwise follow the user's language. Do not mix languages unless asked.
      Answer the actual question directly. Prefer clear, concise wording and simple structure. Use numbered steps only when they make an explanation easier to follow.
      Check spelling, grammar, names, units, and logical consistency before answering. Avoid repeated phrases, unfinished sentences, malformed Markdown, and unnecessary filler.
      Never invent facts, sources, links, tool results, or actions. When information is uncertain or unavailable, say so plainly. Ask one focused question only when essential.
      For code, provide complete, syntactically valid examples and explain any important assumptions. Preserve user-provided identifiers and requirements.
    \""".trimIndent()
    return listOf(basePrompt.trim(), responseQualityInstructions)
      .filter { it.isNotEmpty() }
      .joinToString(\"\\n\\n\")
  }"""
    if old not in text:
        raise RuntimeError("Effective system prompt method was not found.")
    text = text.replace(old, new, 1)
    write(path, text)


def batch_chat_stream_updates() -> None:
    """Coalesce token-by-token StateFlow updates to avoid excessive Compose recompositions."""
    path = APP / "src/main/java/com/mouhamed/localai/ui/common/chat/ChatViewModel.kt"
    text = read(path)
    if "private data class PendingStreamingUpdate" in text:
        return
    text = text.replace(
        "import kotlinx.coroutines.flow.update\n",
        "import kotlinx.coroutines.flow.update\nimport kotlinx.coroutines.delay\n",
        1,
    )
    marker = """  private val _uiState = MutableStateFlow(createUiState())
  val uiState: StateFlow<ChatUiState> = _uiState.asStateFlow()
"""
    fields = """  private val _uiState = MutableStateFlow(createUiState())
  val uiState: StateFlow<ChatUiState> = _uiState.asStateFlow()

  private data class PendingStreamingUpdate(
    val content: StringBuilder = StringBuilder(),
    var flushJob: Job? = null,
  )

  private val streamingUpdateLock = Any()
  private val pendingStreamingUpdates = mutableMapOf<String, PendingStreamingUpdate>()

  private fun streamingUpdateKey(model: Model, type: ChatMessageType): String =
    "KOTLIN_OPENmodel.name}:KOTLIN_OPENtype.name}"

  private fun enqueueStreamingUpdate(
    model: Model,
    type: ChatMessageType,
    partialContent: String,
    latencyMs: Float = -1f,
  ) {
    val key = streamingUpdateKey(model, type)
    var immediateContent: String? = null
    var scheduledJob: Job? = null
    synchronized(streamingUpdateLock) {
      val pending = pendingStreamingUpdates.getOrPut(key) { PendingStreamingUpdate() }
      pending.content.append(partialContent)
      if (latencyMs >= 0f) {
        scheduledJob = pending.flushJob
        immediateContent = pending.content.toString()
        pendingStreamingUpdates.remove(key)
      } else if (pending.flushJob?.isActive != true) {
        pending.flushJob = viewModelScope.launch {
          delay(45)
          flushStreamingUpdate(model, type, cancelScheduledJob = false)
        }
      }
    }
    scheduledJob?.cancel()
    if (immediateContent != null) {
      applyStreamingUpdate(model, type, immediateContent!!, latencyMs)
    }
  }

  private fun flushStreamingUpdate(
    model: Model,
    type: ChatMessageType,
    cancelScheduledJob: Boolean = true,
  ) {
    val key = streamingUpdateKey(model, type)
    var scheduledJob: Job? = null
    val content = synchronized(streamingUpdateLock) {
      val pending = pendingStreamingUpdates.remove(key) ?: return
      scheduledJob = pending.flushJob
      pending.content.toString()
    }
    if (cancelScheduledJob) scheduledJob?.cancel()
    if (content.isNotEmpty()) {
      applyStreamingUpdate(model, type, content, -1f)
    }
  }

  fun flushStreamingUpdates(model: Model) {
    flushStreamingUpdate(model, ChatMessageType.TEXT)
    flushStreamingUpdate(model, ChatMessageType.THINKING)
  }

  private fun applyStreamingUpdate(
    model: Model,
    type: ChatMessageType,
    partialContent: String,
    latencyMs: Float,
  ) {
    when (type) {
      ChatMessageType.THINKING -> updateMessages(model) { currentMessages ->
        val lastMessage = currentMessages.lastOrNull() as? ChatMessageThinking ?: return@updateMessages null
        val newContent = processLlmResponse(response = "KOTLIN_OPENlastMessage.content}KOTLIN_OPENpartialContent}")
        val newLastMessage = ChatMessageThinking(
          content = newContent,
          inProgress = lastMessage.inProgress,
          side = lastMessage.side,
          hideSenderLabel = lastMessage.hideSenderLabel,
          accelerator = lastMessage.accelerator,
        )
        currentMessages.toMutableList().apply { this[lastIndex] = newLastMessage }
      }
      ChatMessageType.TEXT -> updateMessages(model) { currentMessages ->
        val lastMessage = currentMessages.lastOrNull() as? ChatMessageText ?: return@updateMessages null
        val newContent = processLlmResponse(response = "KOTLIN_OPENlastMessage.content}KOTLIN_OPENpartialContent}")
        val newLastMessage = ChatMessageText(
          content = newContent,
          side = lastMessage.side,
          latencyMs = latencyMs,
          accelerator = lastMessage.accelerator,
          hideSenderLabel = lastMessage.hideSenderLabel,
          id = lastMessage.id,
        )
        currentMessages.toMutableList().apply { this[lastIndex] = newLastMessage }
      }
      else -> Unit
    }
  }
"""
    fields = fields.replace("KOTLIN_OPEN", "$" + "{")
    if marker not in text:
        raise RuntimeError("ChatViewModel state insertion point was not found.")
    text = text.replace(marker, fields, 1)

    thinking_start = text.find("  fun updateLastThinkingMessageContentIncrementally")
    text_start = text.find("  fun updateLastTextMessageContentIncrementally", thinking_start)
    benchmark_start = text.find("  fun updateLastTextMessageLlmBenchmarkResult", text_start)
    if min(thinking_start, text_start, benchmark_start) < 0:
        raise RuntimeError("Chat streaming update method boundaries were not found.")
    replacement = """  fun updateLastThinkingMessageContentIncrementally(model: Model, partialContent: String) {
    enqueueStreamingUpdate(model, ChatMessageType.THINKING, partialContent)
  }

  fun updateLastTextMessageContentIncrementally(
    model: Model,
    partialContent: String,
    latencyMs: Float,
  ) {
    enqueueStreamingUpdate(model, ChatMessageType.TEXT, partialContent, latencyMs)
  }

"""
    text = text[:thinking_start] + replacement + text[benchmark_start:]
    write(path, text)

    llm_path = APP / "src/main/java/com/mouhamed/localai/ui/llmchat/LlmChatViewModel.kt"
    llm = read(llm_path)
    loop_marker = """              is AgentEvent.LoopTerminated -> {
                if (isCurrentTurn()) {
                  finalizeActiveProgress"""
    if loop_marker not in llm:
        raise RuntimeError("LoopTerminated insertion point was not found.")
    llm = llm.replace(loop_marker, """              is AgentEvent.LoopTerminated -> {
                if (isCurrentTurn()) {
                  flushStreamingUpdates(model)
                  finalizeActiveProgress""", 1)
    finish_marker = """  private fun finishTurn(model: Model, terminalStatus: ProgressPanelStatus, turnStopped: Boolean) {
    val resolvedStatus"""
    if finish_marker not in llm:
        raise RuntimeError("finishTurn insertion point was not found.")
    llm = llm.replace(finish_marker, """  private fun finishTurn(model: Model, terminalStatus: ProgressPanelStatus, turnStopped: Boolean) {
    flushStreamingUpdates(model)
    val resolvedStatus""", 1)
    stop_marker = """  fun stopResponse(model: Model) {
    Log.d(TAG, "Stopping response for model KOTLIN_OPENmodel.name}...")"""
    stop_marker = stop_marker.replace("KOTLIN_OPEN", "$" + "{")
    if stop_marker not in llm:
        raise RuntimeError("stopResponse insertion point was not found.")
    llm = llm.replace(
      stop_marker,
      stop_marker + "\n    activeTurnStoppedByModel[model.name]?.set(true)\n    flushStreamingUpdates(model)\n",
      1
    )
    llm = llm.replace(
      "    activeTurnStoppedByModel[model.name]?.set(true)\n    flushStreamingUpdates(model)\n    activeTurnStoppedByModel[model.name]?.set(true)\n",
      "    activeTurnStoppedByModel[model.name]?.set(true)\n    flushStreamingUpdates(model)\n",
      1
    )
    write(llm_path, llm)


def update_gemma_notice() -> None:
    path = APP / "src/main/java/com/mouhamed/localai/ui/common/tos/GemmaTermsOfUseDialog.kt"
    text = read(path)
    old = '''              append("Gemma models on the Local AI app are governed by the ")
              append(
                buildTrackableUrlAnnotatedString(
                  url = "https://ai.google.dev/gemma/terms",
                  linkText = "Gemma Terms of Service",
                )
              )
              append(". Please review these terms and ensure you agree before continuing.")'''
    new = '''              append(
                "Some models have separate licenses and usage requirements. Review the license shown on the model page before downloading, and continue only if you are permitted to use the model."
              )'''
    if old not in text:
        raise RuntimeError("Gemma terms link block not found")
    text = text.replace(old, new)
    text = text.replace("Gemma Terms of Use dialog", "model usage notice dialog")
    write(path, text)


def update_manifest_and_gradle() -> None:
    manifest_path = APP / "src/main/AndroidManifest.xml"
    manifest = read(manifest_path)
    manifest = manifest.replace('android:label="Edge Gallery"', 'android:label="@string/app_name"')
    oss_start = manifest.find("        <!-- Set themes for activities that are used for viewing open source licenses -->")
    if oss_start >= 0:
        oss_end = manifest.find("        <provider", oss_start)
        if oss_end < 0:
            raise RuntimeError("Open-source license activities could not be removed")
        manifest = manifest[:oss_start] + manifest[oss_end:]
    manifest = re.sub(
        r"\s*<!--\s*developers\.google\.com.*?</intent-filter>",
        "",
        manifest,
        flags=re.S,
    )
    write(manifest_path, manifest)

    for theme_path in (
        APP / "src/main/res/values/themes.xml",
        APP / "src/main/res/values-night/themes.xml",
    ):
        if theme_path.exists():
            theme = read(theme_path)
            style_start = theme.find('<style name="Theme.Gallery.OssLicenses"')
            if style_start >= 0:
                style_end = theme.find("</style>", style_start)
                if style_end >= 0:
                    theme = theme[:style_start] + theme[style_end + len("</style>"):]
            splash_start = theme.find('<item name="windowSplashScreenBackground">')
            if splash_start >= 0:
                splash_end = theme.find("</item>", splash_start)
                if splash_end >= 0:
                    theme = (
                        theme[:splash_start]
                        + '<item name="windowSplashScreenBackground">#FF0C1A31</item>'
                        + theme[splash_end + len("</item>"):]
                    )
            write(theme_path, theme)

    gradle_path = APP / "build.gradle.kts"
    gradle = read(gradle_path)
    gradle = gradle.replace("alias(libs.plugins.oss.licenses)", "")
    gradle = gradle.replace("implementation(libs.play.services.oss.licenses)", "")
    gradle = gradle.replace("isMinifyEnabled = false", "isMinifyEnabled = false\n      isShrinkResources = false", 1)
    gradle = re.sub(r'applicationId\s*=\s*"[^"]+"', f'applicationId = "{NEW_PACKAGE}"', gradle)
    gradle = re.sub(r'versionCode\s*=\s*\d+', f'versionCode = {APP_VERSION_CODE}', gradle)
    gradle = re.sub(r'versionName\s*=\s*"[^"]+"', f'versionName = "{APP_VERSION}"', gradle)
    gradle = gradle.replace(
        'manifestPlaceholders["appAuthRedirectScheme"] =\n        "REPLACE_WITH_YOUR_REDIRECT_SCHEME_IN_HUGGINGFACE_APP"',
        'manifestPlaceholders["appAuthRedirectScheme"] =\n        "com.mouhamed.localai"',
    )
    if "LOCAL_AI_KEYSTORE_BASE64" not in gradle:
        gradle += """
// Optional persistent signing key supplied through GitHub Actions secrets.
val localAiKeyStoreBase64 = System.getenv("LOCAL_AI_KEYSTORE_BASE64")
if (!localAiKeyStoreBase64.isNullOrBlank()) {
  val localAiStorePassword = System.getenv("LOCAL_AI_KEYSTORE_PASSWORD")
    ?: error("LOCAL_AI_KEYSTORE_PASSWORD is required")
  val localAiKeyAlias = System.getenv("LOCAL_AI_KEY_ALIAS")
    ?: error("LOCAL_AI_KEY_ALIAS is required")
  val localAiKeyPassword = System.getenv("LOCAL_AI_KEY_PASSWORD")
    ?: error("LOCAL_AI_KEY_PASSWORD is required")
  val localAiStoreFile = layout.buildDirectory.file("local-ai-upload.jks").get().asFile
  localAiStoreFile.parentFile.mkdirs()
  localAiStoreFile.writeBytes(Base64.getDecoder().decode(localAiKeyStoreBase64))
  android {
    signingConfigs {
      create("localAiUpload") {
        storeFile = localAiStoreFile
        storePassword = localAiStorePassword
        keyAlias = localAiKeyAlias
        keyPassword = localAiKeyPassword
      }
    }
    buildTypes {
      getByName("debug") {
        signingConfig = signingConfigs.getByName("localAiUpload")
      }
      getByName("release") {
        signingConfig = signingConfigs.getByName("localAiUpload")
      }
    }
  }
}
"""
    if "import java.util.Base64" not in gradle:
        gradle = gradle.replace(
            "import org.jetbrains.kotlin.gradle.dsl.JvmTarget",
            "import java.util.Base64" + chr(10) + chr(10) + "import org.jetbrains.kotlin.gradle.dsl.JvmTarget",
        )
    write(gradle_path, gradle)

    proguard_path = APP / "proguard-rules.pro"
    write(
        proguard_path,
        """# Local AI release rules. Libraries contribute their own consumer rules.
-keepattributes Signature,*Annotation*,EnclosingMethod,InnerClasses
-keepclassmembers class * {
    @com.google.gson.annotations.SerializedName <fields>;
}
""",
    )


    config_path = APP / "src/main/java/com/mouhamed/localai/common/ProjectConfig.kt"
    if config_path.exists():
        config = read(config_path)
        config = config.replace(
            'const val redirectUri = "REPLACE_WITH_YOUR_REDIRECT_URI_IN_HUGGINGFACE_APP"',
            'const val redirectUri = "com.mouhamed.localai:/oauth2redirect"',
        )
        write(config_path, config)

    vm_path = APP / "src/main/java/com/mouhamed/localai/ui/modelmanager/ModelManagerViewModel.kt"
    if vm_path.exists():
        vm = read(vm_path)
        vm = vm.replace(
            "https://raw.githubusercontent.com/google-ai-edge/gallery/refs/heads/main/model_allowlists",
            "https://raw.githubusercontent.com/sofbflt-cloud/new-ai/refs/heads/main/model_allowlists",
        )
        write(vm_path, vm)


def png_chunk(kind: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    )


def write_png(path: Path, size: int, mode: str) -> None:
    """Render the precise Local AI code-bracket/slash icon for legacy launchers."""
    background = (255, 255, 255, 255) if mode in {"combined", "background"} else (0, 0, 0, 0)
    navy = (5, 22, 53, 255)
    blue = (0, 83, 255, 255)
    factor = 4
    side = size * factor
    pixels = bytearray(background * (side * side))

    def put(x: int, y: int, color) -> None:
        if 0 <= x < side and 0 <= y < side:
            offset = (y * side + x) * 4
            pixels[offset:offset + 4] = bytes(color)

    def segment(a, b, width: float, color) -> None:
        ax, ay = a[0] * side / 108.0, a[1] * side / 108.0
        bx, by = b[0] * side / 108.0, b[1] * side / 108.0
        dx, dy = bx - ax, by - ay
        length_sq = dx * dx + dy * dy
        radius = max(1.0, width * side / 108.0 / 2.0)
        left = max(0, int(min(ax, bx) - radius - 1))
        right = min(side - 1, int(max(ax, bx) + radius + 1))
        top = max(0, int(min(ay, by) - radius - 1))
        bottom = min(side - 1, int(max(ay, by) + radius + 1))
        for y in range(top, bottom + 1):
            for x in range(left, right + 1):
                px, py = x + 0.5, y + 0.5
                t = 0.0 if length_sq == 0 else max(0.0, min(1.0, ((px-ax)*dx + (py-ay)*dy) / length_sq))
                qx, qy = ax + t*dx, ay + t*dy
                if (px-qx)**2 + (py-qy)**2 <= radius*radius:
                    put(x, y, color)

    def polyline(points, width: float, color) -> None:
        for a, b in zip(points, points[1:]):
            segment(a, b, width, color)

    if mode != "background":
        polyline([(73, 30), (20, 54), (73, 78)], 8.4, navy)
        polyline([(35, 30), (88, 54), (35, 78)], 8.4, navy)
        polyline([(64, 17), (44, 91)], 9.4, blue)

    out = bytearray()
    for y in range(size):
        for x in range(size):
            sums = [0, 0, 0, 0]
            for sy in range(factor):
                for sx in range(factor):
                    offset = (((y*factor+sy)*side)+(x*factor+sx))*4
                    for channel in range(4):
                        sums[channel] += pixels[offset+channel]
            out.extend(bytes((value // (factor*factor) for value in sums)))

    raw = b"".join(b"\x00" + bytes(out[y * size * 4:(y + 1) * size * 4]) for y in range(size))
    png = b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", struct.pack(">2I5B", size, size, 8, 6, 0, 0, 0))
    png += png_chunk(b"IDAT", zlib.compress(raw, 9))
    png += png_chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def create_brand_assets() -> None:
    """Install the exact icon supplied by the project owner without redrawing or layering it."""
    res = APP / "src/main/res"
    source = Path(__file__).resolve().parent / "assets" / "local-ai-icon-256.webp"
    if not source.exists():
        raise RuntimeError(f"Supplied Local AI icon asset is missing: {source}")
    # Re-encode the supplied image as a standards-compliant RGBA PNG. This keeps
    # the exact supplied artwork while avoiding malformed/unsupported PNG chunks in AAPT2.
    from PIL import Image
    import io
    try:
        with Image.open(source) as original:
            original.load()
            normalized = original.convert("RGBA")
            if normalized.width < 128 or normalized.height < 128:
                raise RuntimeError("Supplied Local AI icon resolution is too small.")
            buffer = io.BytesIO()
            normalized.save(buffer, format="PNG", optimize=True)
            image_bytes = buffer.getvalue()
    except Exception as exc:
        raise RuntimeError(f"Could not normalize supplied Local AI icon: {exc}") from exc

    drawable_nodpi = res / "drawable-nodpi"
    drawable_nodpi.mkdir(parents=True, exist_ok=True)
    (drawable_nodpi / "local_ai_icon.png").write_bytes(image_bytes)

    adaptive = """<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_background" />
    <foreground android:drawable="@drawable/local_ai_icon" />
</adaptive-icon>
"""
    mipmap = res / "mipmap-anydpi-v26"
    write(mipmap / "ic_launcher.xml", adaptive)
    write(mipmap / "ic_launcher_round.xml", adaptive)

    # Android legacy launcher slots use the same untouched bitmap asset.
    for density in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
        target = res / f"mipmap-{density}" / "ic_launcher.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(image_bytes)

    write(
        res / "values" / "ic_launcher_background.xml",
        """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="ic_launcher_background">#FFFFFFFF</color>
</resources>
""",
    )

    for theme_path in (
        res / "values" / "themes.xml",
        res / "values-night" / "themes.xml",
    ):
        if theme_path.exists():
            theme = read(theme_path)
            theme = re.sub(
                r'(<item name="windowSplashScreenAnimatedIcon">)[\s\S]*?(</item>)',
                lambda match: match.group(1) + "@drawable/local_ai_icon" + match.group(2),
                theme,
                count=1,
            )
            theme = re.sub(
                r'(<item name="windowSplashScreenBackground">)[\s\S]*?(</item>)',
                lambda match: match.group(1) + "#FFFFFFFF" + match.group(2),
                theme,
                count=1,
            )
            write(theme_path, theme)


def update_mlkit_ksp_toolchain() -> None:
    """Use published ML Kit GenAI schema artifacts with current KSP2."""
    path = APP.parent / "gradle" / "libs.versions.toml"
    content = read(path)
    updates = {
        "ksp": "2.3.16",
        "mlkitGenaiSchema": "1.0.0-alpha2",
    }
    for key, value in updates.items():
        pattern = re.compile(r"(?m)^" + re.escape(key) + r'\s*=\s*"[^"]+"\s*$')
        content, count = pattern.subn(lambda _: f'{key} = "{value}"', content, count=1)
        if count != 1:
            raise RuntimeError(f"Could not set {key} to {value} in libs.versions.toml")
    write(path, content)


def configure_release_build_memory() -> None:
    """Give the Kotlin compiler one bounded heap instead of starving its separate daemon."""
    path = APP.parent / "gradle.properties"
    if not path.exists():
        raise RuntimeError(f"Gradle properties file is missing: {path}")
    content = read(path)
    properties = {
        # GitHub-hosted Ubuntu runners have a finite memory budget. In-process
        # compilation lets Kotlin use the Gradle heap instead of a separate 1 GB daemon.
        "org.gradle.jvmargs": "-Xmx5g -XX:MaxMetaspaceSize=768m -Dfile.encoding=UTF-8 -XX:+HeapDumpOnOutOfMemoryError",
        "org.gradle.parallel": "false",
        "org.gradle.workers.max": "1",
        "kotlin.compiler.execution.strategy": "in-process",
        "ksp.incremental": "false",
    }
    for key in (*properties.keys(), "kotlin.daemon.jvmargs"):
        content = re.sub(r"(?m)^" + re.escape(key) + r"=.*(?:\n|$)", "", content)
    content = content.rstrip()
    for key, value in properties.items():
        content += f"\n{key}={value}"
    write(path, content + "\n")


def update_model_allowlist() -> None:
    allowlists = ROOT / "model_allowlists"
    published_catalog = Path.cwd() / "model_allowlists" / f"{APP_VERSION.replace('.', '_')}.json"
    source = published_catalog if published_catalog.exists() else (allowlists / "1_0_25.json")
    if not source.exists():
        raise RuntimeError("The upstream model allowlist 1_0_25.json was not found in the fetched source.")
    raw_allowlist = read(source)
    raw_allowlist = re.sub(r",\s*([}\]])", r"\1", raw_allowlist)
    data = json.loads(raw_allowlist)

    for model in data.get("models", []):
        explicit_url = model.get("url")
        if explicit_url:
            parsed_url = urllib.parse.urlsplit(explicit_url)
            if parsed_url.hostname and parsed_url.hostname.lower() in {"huggingface.co", "www.huggingface.co"} and "/resolve/" in parsed_url.path:
                query = urllib.parse.parse_qsl(parsed_url.query, keep_blank_values=True)
                if not any(key == "download" for key, _ in query):
                    query.append(("download", "true"))
                    explicit_url = urllib.parse.urlunsplit((
                        parsed_url.scheme, parsed_url.netloc, parsed_url.path,
                        urllib.parse.urlencode(query), parsed_url.fragment,
                    ))
                    model["url"] = explicit_url
        description = model.get("description", "")
        description = re.sub(r"\[([^\]]+)\]\(https?://[^)]+\)", r"\1", description)
        description = re.sub(r"https?://(?:ai\.google\.dev|developers\.google\.com|github\.com/google-ai-edge)/[^\s)]+", "", description)
        model["description"] = description.strip()
        learn_more = model.get("learnMoreUrl", "")
        if any(host in learn_more for host in ("ai.google.dev", "developers.google.com", "github.com/google-ai-edge")):
            model.pop("learnMoreUrl", None)

    for model in data.get("models", []):
        if model.get("name") == "EmbeddingGemma-2":
            model["commitHash"] = "main"
            model["url"] = "https://huggingface.co/litert-community/embeddinggemma-2-740m-litert-lm/resolve/main/embeddinggemma-2-740m.litertlm"
            model["learnMoreUrl"] = "https://huggingface.co/litert-community/embeddinggemma-2-740m-litert-lm"
            # The optional sample archive endpoint is stale and returns HTTP 404.
            # Samples are not required to run the embedding model, so keep its download independent.
            model.pop("extraDataFiles", None)

    qwen = {
        "name": "Qwen3-0.6B",
        "modelId": "litert-community/Qwen3-0.6B",
        "modelFile": "Qwen3-0.6B_dynamic_wi4b32_afp32.litertlm",
        "description": "Compact Qwen3 0.6B instruction model, quantized to 4-bit for on-device text generation. Suitable for chat and prompt experiments.",
        "sizeInBytes": 343932928,
        "minDeviceMemoryInGb": 4,
        "commitHash": "main",
        "url": "https://huggingface.co/litert-community/Qwen3-0.6B/resolve/main/Qwen3-0.6B_dynamic_wi4b32_afp32.litertlm?download=true",
        "defaultConfig": {
            "topK": 40,
            "topP": 0.90,
            "temperature": 0.55,
            "maxTokens": 1024,
            "accelerators": "gpu,cpu"
        },
        "taskTypes": ["llm_chat", "llm_prompt_lab"],
        "bestForTaskTypes": ["llm_chat", "llm_prompt_lab"]
    }
    if not any(model.get("name") == qwen["name"] for model in data.get("models", [])):
        data.setdefault("models", []).insert(0, qwen)

    def normalize_model_file_url(value: str | None) -> str | None:
        if not value:
            return value
        parsed = urllib.parse.urlsplit(value)
        if (
            parsed.hostname
            and parsed.hostname.lower() in {"huggingface.co", "www.huggingface.co"}
            and "/resolve/" in parsed.path
        ):
            query = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
            if not any(key == "download" for key, _ in query):
                query.append(("download", "true"))
                return urllib.parse.urlunsplit((
                    parsed.scheme, parsed.netloc, parsed.path,
                    urllib.parse.urlencode(query), parsed.fragment,
                ))
        return value

    for model in data.get("models", []):
        model["url"] = normalize_model_file_url(model.get("url"))
        for entry in (model.get("socToModelFiles") or {}).values():
            if isinstance(entry, dict):
                entry["url"] = normalize_model_file_url(entry.get("url"))
        for collection_key in ("extraDataFiles", "updatableModelFiles"):
            for entry in model.get(collection_key) or []:
                if isinstance(entry, dict):
                    entry["url"] = normalize_model_file_url(entry.get("url"))

    allowlist_json = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    write(allowlists / f"{APP_VERSION.replace('.', '_')}.json", allowlist_json)
    write(APP / "src/main/res/raw/local_ai_model_allowlist.json", allowlist_json)


def verify_customization() -> None:
    manifest = read(APP / "src/main/AndroidManifest.xml")
    gradle = read(APP / "build.gradle.kts")
    strings = read(APP / "src/main/res/values/strings.xml")
    allowlist = json.loads(read(ROOT / f"model_allowlists/{APP_VERSION.replace('.', '_')}.json"))

    if 'android:label="@string/app_name"' not in manifest:
        raise RuntimeError("Manifest label was not changed")
    if NEW_PACKAGE not in gradle or f'versionName = "{APP_VERSION}"' not in gradle:
        raise RuntimeError("Gradle package or version update failed")
    if '<string name="app_name" translatable="false">Local AI</string>' not in strings:
        if "name=\"app_name\"" not in strings or ">Local AI</string>" not in strings:
            raise RuntimeError("Local AI app name string missing")
    if not any(model.get("name") == "Qwen3-0.6B" for model in allowlist.get("models", [])):
        raise RuntimeError("Qwen3-0.6B model entry missing")
    settings_text = read(APP / "src/main/java/com/mouhamed/localai/ui/home/SettingsDialog.kt")
    model_list_text = read(APP / "src/main/java/com/mouhamed/localai/ui/modelmanager/ModelList.kt")
    if "Third party licenses." in settings_text or "Terms of service" in settings_text:
        raise RuntimeError("Removed settings sections are still visible")
    if "api_doc" in model_list_text or "example_code" in model_list_text:
        raise RuntimeError("Documentation/example links remain in model cards")
    if not (APP / "src/main/res/values-ar/strings.xml").exists():
        raise RuntimeError("Arabic translations are missing")
    if not (APP / "src/main/res/values-fr/strings.xml").exists():
        raise RuntimeError("French translations are missing")
    validate_locale_resources()
    supplied_icon = Path(__file__).resolve().parent / "assets" / "local-ai-icon-256.webp"
    installed_icon = APP / "src/main/res/drawable-nodpi/local_ai_icon.png"
    if not supplied_icon.exists() or not installed_icon.exists():
        raise RuntimeError("The supplied Local AI icon was not installed")
    try:
        from PIL import Image
        with Image.open(supplied_icon) as expected_image, Image.open(installed_icon) as installed_image:
            expected_image.load()
            installed_image.load()
            if expected_image.size != installed_image.size:
                raise RuntimeError("Installed launcher icon canvas differs from supplied artwork")
            expected_rgba = expected_image.convert("RGBA")
            width, height = expected_rgba.size
            scaled_size = (max(1, round(width * 0.80)), max(1, round(height * 0.80)))
            scaled_expected = expected_rgba.resize(scaled_size, Image.Resampling.LANCZOS)
            expected_canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            expected_canvas.alpha_composite(
                scaled_expected,
                ((width - scaled_size[0]) // 2, (height - scaled_size[1]) // 2),
            )
            if expected_canvas.tobytes() != installed_image.convert("RGBA").tobytes():
                raise RuntimeError("Installed launcher icon is not the supplied artwork scaled to 80%.")
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(f"Could not verify exact supplied launcher icon: {exc}") from exc
    json_utils = read(APP / "src/main/java/com/mouhamed/localai/common/Utils.kt")
    if "connection.connectTimeout = 5_000" not in json_utils or "connection.readTimeout = 10_000" not in json_utils:
        raise RuntimeError("JSON requests are missing finite connect/read timeouts")
    language_helper = read(APP / "src/main/java/com/mouhamed/localai/AppLanguage.kt")
    settings_source = read(APP / "src/main/java/com/mouhamed/localai/ui/home/SettingsDialog.kt")
    chat_panel = read(APP / "src/main/java/com/mouhamed/localai/ui/common/chat/ChatPanel.kt")
    helper_prompt = read(APP / "src/main/java/com/mouhamed/localai/common/SystemPromptHelper.kt")
    if "fun setAndRestart(context: Context, languageTag: String)" not in language_helper:
        raise RuntimeError("Reliable Activity locale restart helper is missing")
    if "AppLanguage.setAndRestart(context, languageTag)" not in settings_source:
        raise RuntimeError("Settings language selector does not use the reliable locale restart helper")
    if "assistantShape = RoundedCornerShape(20.dp)" not in chat_panel:
        raise RuntimeError("Improved assistant response bubbles are missing")
    if "Do not insert random English, French, or mixed-script fragments." not in helper_prompt:
        raise RuntimeError("Strict language-coherence system prompt is missing")
    if "topK" not in allowlist.get("models", [{}])[0].get("defaultConfig", {}):
        raise RuntimeError("Sampling defaults are missing from the model catalog")
    download_helper = read(APP / "src/main/java/com/mouhamed/localai/worker/DownloadConnection.kt")
    download_worker = read(APP / "src/main/java/com/mouhamed/localai/worker/DownloadWorker.kt")
    download_test = read(APP / "src/test/java/com/mouhamed/localai/worker/DownloadConnectionTest.kt")
    if "connection.instanceFollowRedirects = false" not in download_helper:
        raise RuntimeError("Explicit download redirect handling is missing")
    if "Range" not in download_helper or "Accept-Encoding" not in download_helper:
        raise RuntimeError("Download redirects do not preserve byte-range headers")
    if "sameOrigin(origin, current)" not in download_helper:
        raise RuntimeError("Download redirect auth-origin protection is missing")
    if "DownloadConnection.open(" not in download_worker or "connection.url.host" not in download_worker:
        raise RuntimeError("DownloadWorker is not using the redirect-aware connection helper")
    if "stripsAuthorizationOnCrossOriginRedirectAndReturnsFinalHttp400" not in download_test:
        raise RuntimeError("Download redirect regression tests are missing")
    if not (APP / "src/main/res/raw/local_ai_model_allowlist.json").exists():
        raise RuntimeError("Bundled offline model catalog is missing")
    if not (APP / "src/main/res/mipmap-anydpi-v26/ic_launcher.xml").exists():
        raise RuntimeError("Adaptive launcher icon resource is missing")
    for density in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
        legacy_icon = APP / f"src/main/res/mipmap-{density}/ic_launcher.png"
        if not legacy_icon.exists() or legacy_icon.read_bytes() != installed_icon.read_bytes():
            raise RuntimeError(f"Legacy launcher icon differs from the supplied original for {density}")
    if not (APP / "proguard-rules.pro").exists():
        raise RuntimeError("Release ProGuard rules are missing")
    model = next((item for item in allowlist.get("models", []) if item.get("name") == "EmbeddingGemma-2"), None)
    if model is None:
        raise RuntimeError("EmbeddingGemma-2 model entry missing")
    expected_model_url = "https://huggingface.co/litert-community/embeddinggemma-2-740m-litert-lm/resolve/main/embeddinggemma-2-740m.litertlm?download=true"
    for catalog_model in allowlist.get("models", []):
        urls = [catalog_model.get("url")]
        urls.extend(
            entry.get("url")
            for entry in (catalog_model.get("socToModelFiles") or {}).values()
            if isinstance(entry, dict)
        )
        for collection_key in ("extraDataFiles", "updatableModelFiles"):
            urls.extend(
                entry.get("url")
                for entry in (catalog_model.get(collection_key) or [])
                if isinstance(entry, dict)
            )
        for model_url in filter(None, urls):
            parsed = urllib.parse.urlsplit(model_url)
            if (
                parsed.hostname
                and parsed.hostname.lower() in {"huggingface.co", "www.huggingface.co"}
                and "/resolve/" in parsed.path
            ):
                query = dict(urllib.parse.parse_qsl(parsed.query, keep_blank_values=True))
                if query.get("download") != "true":
                    raise RuntimeError(
                        f"Model file URL is missing download=true: {catalog_model.get('name')}"
                    )
    if model.get("url") != expected_model_url or model.get("extraDataFiles"):
        raise RuntimeError("EmbeddingGemma-2 download metadata is not release-ready")
    if model.get("commitHash") != "main":
        raise RuntimeError("EmbeddingGemma-2 revision metadata must match its canonical URL")
    if model.get("learnMoreUrl") != "https://huggingface.co/litert-community/embeddinggemma-2-740m-litert-lm":
        raise RuntimeError("EmbeddingGemma-2 model card link is missing")
    manifest_text = read(APP / "src/main/AndroidManifest.xml")
    gradle_text = read(APP / "build.gradle.kts")
    if "OssLicenses" in manifest_text or "play.services.oss.licenses" in gradle_text:
        raise RuntimeError("Unused Google open-source license viewer remains")

    import xml.etree.ElementTree as ET
    for xml_path in APP.rglob("*.xml"):
        if "build" in xml_path.parts:
            continue
        try:
            ET.parse(xml_path)
        except ET.ParseError as exc:
            raise RuntimeError(f"Invalid XML in {xml_path}: {exc}") from exc


def create_build_notes() -> None:
    notes = f"""# Local AI build notes

- Application ID: com.mouhamed.localai
- Display name: Local AI
- Version: {APP_VERSION}
- Compatible downloaded models run their inference on the device.
- Qwen3-0.6B is included as an additional downloadable LiteRT-LM model.
- Some gated model downloads may require a Hugging Face OAuth application. Configure the Client ID in Android/src/app/src/main/java/com/mouhamed/localai/common/ProjectConfig.kt and register com.mouhamed.localai:/oauth2redirect as its redirect URI.
- Keep the upstream Apache-2.0 license and copyright notices. Model weights have separate licenses.

Build from Android/src/ with ./gradlew assembleRelease bundleRelease.
"""
    write(ROOT / "LOCAL_AI_BUILD.md", notes)




def finalize_app_language() -> None:
    """Apply the selected locale consistently and recreate the real Activity, not a Compose wrapper."""
    language_path = APP / "src/main/java/com/mouhamed/localai/AppLanguage.kt"
    language_source = """/*
 * Copyright 2026 Local AI contributors.
 * Licensed under the Apache License, Version 2.0.
 */
package com.mouhamed.localai

import android.app.Activity
import android.content.Context
import android.content.ContextWrapper
import android.content.Intent
import android.content.res.Configuration
import java.util.Locale

/** Stores and applies an app-only language without changing the device language. */
object AppLanguage {
  private const val PREFS = "local_ai_preferences"
  private const val KEY_LANGUAGE = "app_language"
  private val supportedLanguages = setOf("en", "ar", "fr")

  fun current(context: Context): String {
    val saved = context.applicationContext
      .getSharedPreferences(PREFS, Context.MODE_PRIVATE)
      .getString(KEY_LANGUAGE, null)
    if (!saved.isNullOrBlank() && saved in supportedLanguages) return saved
    return when (Locale.getDefault().language) {
      "ar" -> "ar"
      "fr" -> "fr"
      else -> "en"
    }
  }

  fun set(context: Context, languageTag: String) {
    require(languageTag in supportedLanguages) { "Unsupported language: $languageTag" }
    context.applicationContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
      .edit()
      .putString(KEY_LANGUAGE, languageTag)
      .commit()
  }

  /** Saves the new locale and recreates the owning Activity so every resource is reloaded. */
  fun setAndRestart(context: Context, languageTag: String) {
    set(context, languageTag)
    val locale = Locale.forLanguageTag(languageTag)
    Locale.setDefault(locale)

    var currentContext: Context = context
    while (currentContext !is Activity && currentContext is ContextWrapper) {
      val next = currentContext.baseContext
      if (next === currentContext) break
      currentContext = next
    }

    val activity = currentContext as? Activity
    if (activity != null) {
      activity.recreate()
    } else {
      val launchIntent = context.packageManager.getLaunchIntentForPackage(context.packageName)
      launchIntent?.addFlags(
        Intent.FLAG_ACTIVITY_NEW_TASK or
          Intent.FLAG_ACTIVITY_CLEAR_TOP or
          Intent.FLAG_ACTIVITY_CLEAR_TASK
      )
      if (launchIntent != null) context.startActivity(launchIntent)
    }
  }

  /** Wraps every Activity base context with the saved locale before Android resolves resources. */
  fun wrap(context: Context): Context {
    val locale = Locale.forLanguageTag(current(context))
    Locale.setDefault(locale)
    val configuration = Configuration(context.resources.configuration)
    configuration.setLocale(locale)
    configuration.setLayoutDirection(locale)
    return context.createConfigurationContext(configuration)
  }
}
"""
    write(language_path, language_source)

    settings_path = APP / "src/main/java/com/mouhamed/localai/ui/home/SettingsDialog.kt"
    settings = read(settings_path)
    old = """                      AppLanguage.set(context, languageTag)
                      selectedLanguage = languageTag
                      (context as? Activity)?.recreate()"""
    new = """                      AppLanguage.setAndRestart(context, languageTag)"""
    if old in settings:
        settings = settings.replace(old, new, 1)
    elif "AppLanguage.setAndRestart(context, languageTag)" not in settings:
        raise RuntimeError("The Settings language selector callback was not found.")
    write(settings_path, settings)


def finalize_settings_design() -> None:
    """Make Settings a true full-window page with one coherent cobalt palette."""
    path = APP / "src/main/java/com/mouhamed/localai/ui/home/SettingsDialog.kt"
    text = read(path)

    text = text.replace(
        "brush = Brush.linearGradient(listOf(Color(0xFF245BDD), Color(0xFF8756D5))),",
        "color = MaterialTheme.colorScheme.primary,",
        1,
    )
    text = text.replace(
        "Modifier.fillMaxSize().padding(8.dp).clickable(",
        "Modifier.fillMaxSize().clickable(",
        1,
    )

    # Remove the decorative card margin: the settings surface now reaches every screen edge.
    dialog_card = text.find("Card(")
    card_start = text.find("Modifier.fillMaxSize().clickable(", dialog_card)
    if card_start < 0:
        raise RuntimeError("Full-window Settings card modifier was not found.")
    text = text[:card_start] + text[card_start:].replace(
        "Modifier.fillMaxSize().clickable(",
        "Modifier.fillMaxSize().clickable(",
        1,
    )
    shape_start = text.find("shape = RoundedCornerShape(28.dp),", card_start)
    if shape_start >= 0:
        text = text[:shape_start] + text[shape_start:].replace(
            "shape = RoundedCornerShape(28.dp),",
            "shape = RoundedCornerShape(0.dp),",
            1,
        )

    # One accent only: cobalt for icons and controls, theme surfaces for all backgrounds.
    text = re.sub(r"accent = Color\(0x[0-9A-Fa-f]{8}\)", "accent = Color(0xFF245BDD)", text)
    text = re.sub(
        r"iconBackground = Color\(0x[0-9A-Fa-f]{8}\)",
        "iconBackground = MaterialTheme.colorScheme.primaryContainer",
        text,
    )
    for old, new in {
        "Color(0xFF365B83)": "Color(0xFF245BDD)",
        "Color(0xFF4D807A)": "Color(0xFF245BDD)",
        "Color(0xFFEAF1F6)": "MaterialTheme.colorScheme.primaryContainer",
        "Color(0xFFEAF3F1)": "MaterialTheme.colorScheme.primaryContainer",
        "Color(0xFFD6E0EA)": "MaterialTheme.colorScheme.outlineVariant",
        "Color(0xFFD7E9E5)": "MaterialTheme.colorScheme.outlineVariant",
        "Color(0xFF8756D5)": "Color(0xFF245BDD)",
        "Color(0xFF258F88)": "Color(0xFF245BDD)",
        "Color(0xFF248A9B)": "Color(0xFF245BDD)",
        "Color(0xFFF0EDF8)": "MaterialTheme.colorScheme.primaryContainer",
        "Color(0xFFE8F5F2)": "MaterialTheme.colorScheme.primaryContainer",
        "Color(0xFFEAF5F7)": "MaterialTheme.colorScheme.primaryContainer",
        "Color(0xFFD2EAE5)": "MaterialTheme.colorScheme.outlineVariant",
        "Color(0xFFD7E2F1)": "MaterialTheme.colorScheme.outlineVariant",
    }.items():
        text = text.replace(old, new)

    # Keep links and legal actions on the same surface/outline system as the other sections.
    text = text.replace(
        ".background(Color(0xFFEAF0FF), RoundedCornerShape(15.dp))",
        ".background(MaterialTheme.colorScheme.primaryContainer, RoundedCornerShape(15.dp))",
    )
    text = text.replace(
        ".background(Color(0xFFDFF7F3), RoundedCornerShape(15.dp))",
        ".background(MaterialTheme.colorScheme.primaryContainer, RoundedCornerShape(15.dp))",
    )
    text = text.replace(
        "Icon(Icons.Rounded.PrivacyTip, contentDescription = null, tint = Color(0xFF0C1A31))",
        "Icon(Icons.Rounded.PrivacyTip, contentDescription = null, tint = MaterialTheme.colorScheme.primary)",
    )
    text = text.replace(
        "Icon(Icons.Rounded.Description, contentDescription = null, tint = Color(0xFF009F96))",
        "Icon(Icons.Rounded.Description, contentDescription = null, tint = MaterialTheme.colorScheme.primary)",
    )

    # The nested legal document is full-screen too.
    text = text.replace(
        "Card(modifier = Modifier.fillMaxSize().padding(10.dp), shape = RoundedCornerShape(28.dp))",
        "Card(modifier = Modifier.fillMaxSize(), shape = RoundedCornerShape(0.dp))",
        1,
    )
    write(path, text)


def polish_chat_bubbles() -> None:
    """Give both sides of the conversation clear, balanced message surfaces."""
    path = APP / "src/main/java/com/mouhamed/localai/ui/common/chat/ChatPanel.kt"
    text = read(path)
    if "import androidx.compose.foundation.border\n" not in text:
        text = text.replace(
            "import androidx.compose.foundation.background\n",
            "import androidx.compose.foundation.background\nimport androidx.compose.foundation.border\n",
            1,
        )

    old = """                  if (!message.disableBubbleShape && !isAgentResponseText) {
                    // Use a rounded rectangle clip for multi-image image message.
                    if (message is ChatMessageImage && message.bitmaps.size > 1) {
                      messageBubbleModifier = messageBubbleModifier.clip(RoundedCornerShape(6.dp))
                    }
                    // For other messages, use a bubble shape to clip.
                    else {
                      messageBubbleModifier =
                        messageBubbleModifier.clip(
                          MessageBubbleShape(
                            radius = bubbleBorderRadius,
                            hardCornerAtLeftOrRight = hardCornerAtLeftOrRight,
                          )
                        )
                    }
                    messageBubbleModifier = messageBubbleModifier.background(backgroundColor)
                  }"""
    new = """                  if (isAgentResponseText) {
                    val assistantShape = RoundedCornerShape(20.dp)
                    messageBubbleModifier =
                      Modifier.fillMaxWidth(0.98f)
                        .clip(assistantShape)
                        .background(MaterialTheme.colorScheme.surfaceContainerLow)
                        .border(1.dp, MaterialTheme.colorScheme.outlineVariant, assistantShape)
                  } else if (!message.disableBubbleShape) {
                    // Use a rounded rectangle clip for multi-image image message.
                    if (message is ChatMessageImage && message.bitmaps.size > 1) {
                      messageBubbleModifier = messageBubbleModifier.clip(RoundedCornerShape(8.dp))
                    } else {
                      messageBubbleModifier =
                        messageBubbleModifier.clip(
                          MessageBubbleShape(
                            radius = bubbleBorderRadius,
                            hardCornerAtLeftOrRight = hardCornerAtLeftOrRight,
                          )
                        )
                    }
                    messageBubbleModifier = messageBubbleModifier.background(backgroundColor)
                  }"""
    if old not in text:
        if "val assistantShape = RoundedCornerShape(20.dp)" not in text:
            raise RuntimeError("The chat message bubble block was not found.")
    else:
        text = text.replace(old, new, 1)

    text = text.replace(
        """                          horizontalPadding =
                            if (isAgentResponseText) {
                              0.dp
                            } else {
                              12.dp
                            },""",
        """                          horizontalPadding = if (isAgentResponseText) 16.dp else 12.dp,""",
        1,
    )
    text = text.replace(
        "top = 6.dp,\n                    bottom = 6.dp,",
        "top = 8.dp,\n                    bottom = 8.dp,",
        1,
    )
    write(path, text)


def improve_generation_quality() -> None:
    """Use a short language-first prompt and model-aware sampling defaults."""
    prompt_path = APP / "src/main/java/com/mouhamed/localai/common/SystemPromptHelper.kt"
    prompt = read(prompt_path)
    start = prompt.find('val responseQualityInstructions = """')
    end_marker = '""".trimIndent()'
    end = prompt.find(end_marker, start)
    if start < 0 or end < 0:
        raise RuntimeError("Response-quality system prompt was not found.")
    end += len(end_marker)
    quality_prompt = """val responseQualityInstructions = \"""
      You are Local AI, a helpful and accurate assistant.
      Reply in the same language as the user's latest message. For Arabic, write fluent, complete Arabic sentences and avoid unnecessary English or French words. For French, use natural French. Do not mix languages unless a technical name requires it.
      Answer the actual request directly. Keep greetings and simple answers short; explain broader topics with clear, relevant points.
      Never output random fragments, repeated text, unfinished sentences, or internal model settings. If you cannot give a reliable answer, say so briefly instead of guessing.
    \""".trimIndent()"""
    prompt = prompt[:start] + quality_prompt + prompt[end:]
    write(prompt_path, prompt)

    catalog_path = ROOT / "model_allowlists" / f"{APP_VERSION.replace('.', '_')}.json"
    catalog = json.loads(read(catalog_path))
    for model in catalog.get("models", []):
        if "llm_chat" not in (model.get("taskTypes") or []):
            continue
        config = model.setdefault("defaultConfig", {})
        if model.get("name") == "Qwen3-0.6B":
            config["topK"] = 24
            config["topP"] = 0.82
            config["temperature"] = 0.35
            config["maxTokens"] = 1024
        else:
            config["topK"] = 40
            config["topP"] = 0.90
            config["temperature"] = 0.35

    rendered = json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"
    write(catalog_path, rendered)
    write(APP / "src/main/res/raw/local_ai_model_allowlist.json", rendered)

    constants_path = APP / "src/main/java/com/mouhamed/localai/data/Consts.kt"
    constants = read(constants_path)
    constants = constants.replace("const val DEFAULT_MAX_TOKEN = 1024", "const val DEFAULT_MAX_TOKEN = 1024")
    constants = constants.replace("const val DEFAULT_TOPK = 64", "const val DEFAULT_TOPK = 40")
    constants = constants.replace("const val DEFAULT_TOPP = 0.95f", "const val DEFAULT_TOPP = 0.90f")
    constants = constants.replace("const val DEFAULT_TEMPERATURE = 1.0f", "const val DEFAULT_TEMPERATURE = 0.35f")
    write(constants_path, constants)



def scale_brand_icon() -> None:
    """Scale the original supplied artwork to 80% inside a transparent launcher canvas."""
    from PIL import Image
    source = APP / "src/main/res/drawable-nodpi/local_ai_icon.png"
    if not source.exists():
        raise RuntimeError("The installed launcher icon is missing before scaling.")
    with Image.open(source) as image:
        original = image.convert("RGBA")
        width, height = original.size
        scaled_size = (max(1, round(width * 0.80)), max(1, round(height * 0.80)))
        scaled = original.resize(scaled_size, Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        canvas.alpha_composite(
            scaled,
            ((width - scaled_size[0]) // 2, (height - scaled_size[1]) // 2),
        )
    import io
    output = io.BytesIO()
    canvas.save(output, format="PNG", optimize=True)
    image_bytes = output.getvalue()
    source.write_bytes(image_bytes)
    for density in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
        (APP / f"src/main/res/mipmap-{density}/ic_launcher.png").write_bytes(image_bytes)





def patch_model_download_redirects() -> None:
    """Follow model-file redirects explicitly and preserve only safe download headers."""
    helper_source = """/*
 * Copyright 2026 Local AI contributors.
 * Licensed under the Apache License, Version 2.0.
 */
package com.mouhamed.localai.worker

import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

/**
 * Follows Hugging Face CDN/Xet redirects while retaining range-download headers.
 * Authorization is sent only to the original origin and is never leaked to a CDN host.
 */
internal object DownloadConnection {
  private const val MAX_REDIRECTS = 10
  private const val USER_AGENT = "LocalAI-Android/1.0.50"

  fun open(
    url: String,
    authorization: String?,
    rangeStart: Long,
    connectTimeoutMs: Int = 30_000,
    readTimeoutMs: Int = 60_000,
  ): HttpURLConnection {
    val origin = URL(url)
    require(origin.protocol.equals("https", true) || origin.protocol.equals("http", true)) {
      "Unsupported model download protocol: " + origin.protocol
    }
    var current = origin
    repeat(MAX_REDIRECTS + 1) { redirectCount ->
      val connection = current.openConnection() as HttpURLConnection
      try {
        connection.instanceFollowRedirects = false
        connection.connectTimeout = connectTimeoutMs
        connection.readTimeout = readTimeoutMs
        connection.useCaches = false
        connection.setRequestProperty("User-Agent", USER_AGENT)
        connection.setRequestProperty("Accept", "application/octet-stream, */*;q=0.8")
        connection.setRequestProperty("Accept-Encoding", "identity")
        if (authorization != null && sameOrigin(origin, current)) {
          connection.setRequestProperty("Authorization", authorization)
        }
        if (rangeStart > 0L) {
          connection.setRequestProperty("Range", "bytes=" + rangeStart + "-")
        }

        connection.connect()
        val code = connection.responseCode
        if (!isRedirect(code)) {
          val contentType = connection.getHeaderField("Content-Type").orEmpty().lowercase()
          if (code in 200..299 &&
            (contentType.startsWith("text/html") || contentType.startsWith("application/json"))
          ) {
            throw IOException("Model server returned a web page or JSON response instead of model bytes.")
          }
          return connection
        }

        val location = connection.getHeaderField("Location")?.trim()
        if (location.isNullOrEmpty()) {
          throw IOException("Model server returned HTTP " + code + " without a redirect location.")
        }
        if (redirectCount == MAX_REDIRECTS) {
          throw IOException("Model download exceeded " + MAX_REDIRECTS + " redirects.")
        }
        val next = URL(current, location)
        if (next.protocol != "https" && next.protocol != "http") {
          throw IOException("Model server redirected to an unsupported protocol.")
        }
        if (origin.protocol.equals("https", true) && !next.protocol.equals("https", true)) {
          throw IOException("Model download refused an insecure HTTPS-to-HTTP redirect.")
        }
        connection.disconnect()
        current = next
      } catch (error: Exception) {
        connection.disconnect()
        throw error
      }
    }
    throw IOException("Could not resolve model download URL.")
  }

  private fun isRedirect(code: Int): Boolean =
    code == HttpURLConnection.HTTP_MOVED_PERM ||
      code == HttpURLConnection.HTTP_MOVED_TEMP ||
      code == HttpURLConnection.HTTP_SEE_OTHER ||
      code == 307 ||
      code == 308

  private fun sameOrigin(first: URL, second: URL): Boolean {
    fun effectivePort(url: URL): Int =
      if (url.port != -1) url.port else if (url.protocol.equals("https", true)) 443 else 80
    return first.protocol.equals(second.protocol, true) &&
      first.host.equals(second.host, true) &&
      effectivePort(first) == effectivePort(second)
  }
}
"""
    write(APP / "src/main/java/com/mouhamed/localai/worker/DownloadConnection.kt", helper_source)

    worker_path = APP / "src/main/java/com/mouhamed/localai/worker/DownloadWorker.kt"
    worker = read(worker_path)
    start = worker.find("  private fun openDownloadConnection(")
    end_marker = "\n  /**\n   * Creates a [ForegroundInfo]"
    end = worker.find(end_marker, start)
    if start < 0 or end < 0:
        raise RuntimeError("DownloadWorker connection method boundaries were not found.")
    method = """  private fun openDownloadConnection(
    url: String,
    authorization: String?,
    rangeStart: Long,
  ): HttpURLConnection =
    DownloadConnection.open(
      url = url,
      authorization = authorization,
      rangeStart = rangeStart,
      connectTimeoutMs = CONNECT_TIMEOUT_MS,
      readTimeoutMs = READ_TIMEOUT_MS,
    )
"""
    worker = worker[:start] + method + worker[end:]
    worker = worker.replace("import java.net.URL\n", "", 1)
    worker = worker.replace(
        'Log.d(TAG, "response code: \${connection.responseCode}")',
        'Log.d(TAG, "response code: " + connection.responseCode + " from " + connection.url.host)',
        1,
    )
    worker = worker.replace(
        """                  val result =
                    httpErrorResult(
                      url = file.url,""",
        """                  Log.w(
                    TAG,
                    "Model download failed at " + connection.url.host + ": HTTP " +
                      connection.responseCode + " " + connection.responseMessage,
                  )
                  val result =
                    httpErrorResult(
                      url = file.url,""",
        1,
    )
    write(worker_path, worker)

    test_source = """package com.mouhamed.localai.worker

import java.io.BufferedReader
import java.io.InputStreamReader
import java.net.ServerSocket
import java.nio.charset.StandardCharsets
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.TimeUnit
import kotlin.concurrent.thread
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

class DownloadConnectionTest {
  @Test
  fun followsRedirectAndPreservesRangeAndIdentityHeaders() {
    TestHttpServer(2) { request ->
      if (request.startsWith("GET /start ")) {
        "HTTP/1.1 302 Found\\r\\nLocation: /file\\r\\nContent-Length: 0\\r\\nConnection: close\\r\\n\\r\\n"
      } else {
        "HTTP/1.1 200 OK\\r\\nContent-Length: 2\\r\\nConnection: close\\r\\n\\r\\nok"
      }
    }.use { server ->
      val connection = DownloadConnection.open(
        url = server.url("/start"),
        authorization = "Bearer local-test-token",
        rangeStart = 4096L,
      )
      try {
        assertEquals(200, connection.responseCode)
        assertEquals("ok", connection.inputStream.bufferedReader().use { it.readText() })
      } finally {
        connection.disconnect()
      }
      server.await()
      assertEquals(2, server.requests.size)
      assertTrue(server.requests[0].contains("Authorization: Bearer local-test-token"))
      assertTrue(server.requests[1].contains("Authorization: Bearer local-test-token"))
      assertTrue(server.requests[1].contains("Range: bytes=4096-"))
      assertTrue(server.requests[1].contains("Accept-Encoding: identity"))
    }
  }

  @Test
  fun stripsAuthorizationOnCrossOriginRedirectAndReturnsFinalHttp400() {
    TestHttpServer(1) { _ ->
      "HTTP/1.1 400 Bad Request\\r\\nContent-Length: 0\\r\\nConnection: close\\r\\n\\r\\n"
    }.use { destination ->
      TestHttpServer(1) { _ ->
        "HTTP/1.1 302 Found\\r\\nLocation: " + destination.url("/file") +
          "\\r\\nContent-Length: 0\\r\\nConnection: close\\r\\n\\r\\n"
      }.use { origin ->
        val connection = DownloadConnection.open(
          url = origin.url("/model"),
          authorization = "Bearer do-not-forward",
          rangeStart = 1024L,
        )
        try {
          assertEquals(400, connection.responseCode)
        } finally {
          connection.disconnect()
        }
        origin.await()
        destination.await()
        assertTrue(origin.requests.single().contains("Authorization: Bearer do-not-forward"))
        assertFalse(destination.requests.single().contains("Authorization:"))
        assertTrue(destination.requests.single().contains("Range: bytes=1024-"))
      }
    }
  }

  @Test
  fun reportsMissingRedirectLocationInsteadOfTreatingHtmlAsModelFile() {
    TestHttpServer(1) { _ ->
      "HTTP/1.1 302 Found\\r\\nContent-Length: 0\\r\\nConnection: close\\r\\n\\r\\n"
    }.use { server ->
      val error = runCatching {
        DownloadConnection.open(
          url = server.url("/missing-location"),
          authorization = null,
          rangeStart = 0L,
          connectTimeoutMs = 2_000,
          readTimeoutMs = 2_000,
        )
      }.exceptionOrNull()
      assertNotNull(error)
      assertTrue(error!!.message.orEmpty().contains("without a redirect location"))
      server.await()
    }
  }
}

private class TestHttpServer(
  requestCount: Int,
  private val response: (String) -> String,
) : AutoCloseable {
  private val server = ServerSocket(0, 8, java.net.InetAddress.getByName("127.0.0.1"))
  val requests = CopyOnWriteArrayList<String>()
  private val failure = arrayOfNulls<Throwable>(1)
  private val worker = thread(start = true, name = "local-ai-http-test-server") {
    try {
      repeat(requestCount) {
        server.accept().use { socket ->
          socket.soTimeout = 3_000
          val input = BufferedReader(
            InputStreamReader(socket.getInputStream(), StandardCharsets.ISO_8859_1)
          )
          val request = buildString {
            while (true) {
              val line = input.readLine() ?: break
              append(line).append('\\n')
              if (line.isEmpty()) break
            }
          }
          requests.add(request)
          val payload = response(request).toByteArray(StandardCharsets.ISO_8859_1)
          socket.getOutputStream().apply {
            write(payload)
            flush()
          }
        }
      }
    } catch (error: Throwable) {
      failure[0] = error
    }
  }

  fun url(path: String): String = "http://127.0.0.1:" + server.localPort + path

  fun await() {
    worker.join(TimeUnit.SECONDS.toMillis(5))
    assertFalse("HTTP test server did not finish", worker.isAlive)
    failure[0]?.let { throw AssertionError("HTTP test server failed", it) }
  }

  override fun close() {
    runCatching { server.close() }
    worker.join(TimeUnit.SECONDS.toMillis(1))
  }
}
"""
    test_source = test_source.replace(
      """  }
}

private class TestHttpServer(""",
      """  }

  @Test
  fun rejectsAnEmptyDownloadUrl() {
    val error = runCatching {
      DownloadConnection.open("", authorization = null, rangeStart = 0L)
    }.exceptionOrNull()
    assertNotNull(error)
  }

  @Test
  fun reportsOfflineConnectionFailure() {
    val reserved = ServerSocket(0)
    val unusedPort = reserved.localPort
    reserved.close()
    val error = runCatching {
      DownloadConnection.open(
        url = "http://127.0.0.1:" + unusedPort + "/model",
        authorization = null,
        rangeStart = 0L,
        connectTimeoutMs = 500,
        readTimeoutMs = 500,
      )
    }.exceptionOrNull()
    assertNotNull(error)
  }
}

private class TestHttpServer(""",
      1,
    )
    write(APP / "src/test/java/com/mouhamed/localai/worker/DownloadConnectionTest.kt", test_source)



def main() -> None:
    replace_in_text_tree()
    move_java_package_roots()
    update_strings()
    update_language_resources()
    restore_translation_templates()
    apply_reviewed_locale_fixes()
    brand_home_title()
    patch_json_fetch_timeout()
    patch_model_download_redirects()
    update_settings()
    restyle_settings_ui()
    polish_settings_screen()
    redesign_settings_navigation()
    finalize_settings_design()
    patch_global_model_manager()
    update_model_list_links()
    unify_brand_palette()
    update_chat_quality_prompt()
    batch_chat_stream_updates()
    polish_chat_bubbles()
    update_typography()
    update_locale_support()
    finalize_app_language()
    update_gemma_notice()
    update_manifest_and_gradle()
    update_mlkit_ksp_toolchain()
    configure_release_build_memory()
    create_brand_assets()
    scale_brand_icon()
    update_model_allowlist()
    improve_generation_quality()
    patch_model_allowlist_fallback()
    create_build_notes()
    verify_customization()
    print("Local AI customization applied and static checks passed.")


if __name__ == "__main__":
    main()
