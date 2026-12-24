/*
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
