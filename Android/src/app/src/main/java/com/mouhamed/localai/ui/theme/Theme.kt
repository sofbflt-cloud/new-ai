/*
 * Copyright 2025 Google LLC
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package com.mouhamed.localai.ui.theme

import android.app.Activity
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.ProvidableCompositionLocal
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalView
import androidx.core.view.WindowCompat
import com.mouhamed.localai.proto.Theme

private val lightScheme =
  lightColorScheme(
    primary = primaryLight,
    onPrimary = onPrimaryLight,
    primaryContainer = primaryContainerLight,
    onPrimaryContainer = onPrimaryContainerLight,
    secondary = secondaryLight,
    onSecondary = onSecondaryLight,
    secondaryContainer = secondaryContainerLight,
    onSecondaryContainer = onSecondaryContainerLight,
    tertiary = tertiaryLight,
    onTertiary = onTertiaryLight,
    tertiaryContainer = tertiaryContainerLight,
    onTertiaryContainer = onTertiaryContainerLight,
    error = errorLight,
    onError = onErrorLight,
    errorContainer = errorContainerLight,
    onErrorContainer = onErrorContainerLight,
    background = backgroundLight,
    onBackground = onBackgroundLight,
    surface = surfaceLight,
    onSurface = onSurfaceLight,
    surfaceVariant = surfaceVariantLight,
    onSurfaceVariant = onSurfaceVariantLight,
    outline = outlineLight,
    outlineVariant = outlineVariantLight,
    scrim = scrimLight,
    inverseSurface = inverseSurfaceLight,
    inverseOnSurface = inverseOnSurfaceLight,
    inversePrimary = inversePrimaryLight,
    surfaceDim = surfaceDimLight,
    surfaceBright = surfaceBrightLight,
    surfaceContainerLowest = surfaceContainerLowestLight,
    surfaceContainerLow = surfaceContainerLowLight,
    surfaceContainer = surfaceContainerLight,
    surfaceContainerHigh = surfaceContainerHighLight,
    surfaceContainerHighest = surfaceContainerHighestLight,
  )

private val darkScheme =
  darkColorScheme(
    primary = primaryDark,
    onPrimary = onPrimaryDark,
    primaryContainer = primaryContainerDark,
    onPrimaryContainer = onPrimaryContainerDark,
    secondary = secondaryDark,
    onSecondary = onSecondaryDark,
    secondaryContainer = secondaryContainerDark,
    onSecondaryContainer = onSecondaryContainerDark,
    tertiary = tertiaryDark,
    onTertiary = onTertiaryDark,
    tertiaryContainer = tertiaryContainerDark,
    onTertiaryContainer = onTertiaryContainerDark,
    error = errorDark,
    onError = onErrorDark,
    errorContainer = errorContainerDark,
    onErrorContainer = onErrorContainerDark,
    background = backgroundDark,
    onBackground = onBackgroundDark,
    surface = surfaceDark,
    onSurface = onSurfaceDark,
    surfaceVariant = surfaceVariantDark,
    onSurfaceVariant = onSurfaceVariantDark,
    outline = outlineDark,
    outlineVariant = outlineVariantDark,
    scrim = scrimDark,
    inverseSurface = inverseSurfaceDark,
    inverseOnSurface = inverseOnSurfaceDark,
    inversePrimary = inversePrimaryDark,
    surfaceDim = surfaceDimDark,
    surfaceBright = surfaceBrightDark,
    surfaceContainerLowest = surfaceContainerLowestDark,
    surfaceContainerLow = surfaceContainerLowDark,
    surfaceContainer = surfaceContainerDark,
    surfaceContainerHigh = surfaceContainerHighDark,
    surfaceContainerHighest = surfaceContainerHighestDark,
  )

@Immutable
data class CustomColors(
  val appTitleGradientColors: List<Color> = listOf(),
  val tabHeaderBgColor: Color = Color.Transparent,
  val taskCardBgColor: Color = Color.Transparent,
  val taskBgColors: List<Color> = listOf(),
  val taskBgGradientColors: List<List<Color>> = listOf(),
  val taskIconColors: List<Color> = listOf(),
  val taskIconShapeBgColor: Color = Color.Transparent,
  val homeBottomGradient: List<Color> = listOf(),
  val userBubbleBgColor: Color = Color.Transparent,
  val agentBubbleBgColor: Color = Color.Transparent,
  val linkColor: Color = Color.Transparent,
  val successColor: Color = Color.Transparent,
  val positiveStrokeColor: Color = Color.Transparent,
  val negativeStrokeColor: Color = Color.Transparent,
  val lassoStrokeColor: Color = Color.Transparent,
  val recordButtonBgColor: Color = Color.Transparent,
  val waveFormBgColor: Color = Color.Transparent,
  val modelInfoIconColor: Color = Color.Transparent,
  val warningContainerColor: Color = Color.Transparent,
  val warningTextColor: Color = Color.Transparent,
  val errorContainerColor: Color = Color.Transparent,
  val errorTextColor: Color = Color.Transparent,
  val newFeatureContainerColor: Color = Color.Transparent,
  val newFeatureTextColor: Color = Color.Transparent,
  val bgStarColor: Color = Color.Transparent,
  val promoBannerBgBrush: Brush = Brush.verticalGradient(listOf(Color.Transparent)),
  val promoBannerIconBgBrush: Brush = Brush.verticalGradient(listOf(Color.Transparent)),
  /**
   * Glow drawn over the live camera feed (for example the AR Language Teacher's thinking state). It
   * sits on camera pixels rather than a themed surface, so it uses the same colors in light and
   * dark themes.
   */
  val cameraHudGlowColor: Color = Color.Transparent,
  /** Text and icon color drawn on [cameraHudGlowColor]. */
  val onCameraHudGlowColor: Color = Color.Transparent,
  /** The colors of the XR Language Teacher `Vocab Popper` and `Buddy Runner` game screens. */
  val vocabGamePalette: VocabGamePalette = lightVocabGamePalette,
)

val LocalCustomColors: ProvidableCompositionLocal<CustomColors> = staticCompositionLocalOf {
  CustomColors()
}

val lightCustomColors =
  CustomColors(
    appTitleGradientColors = listOf(primaryLight, primaryLight),
    tabHeaderBgColor = primaryLight,
    taskCardBgColor = surfaceContainerLowestLight,
    taskBgColors = listOf(Color(0xFFEAF1FA), Color(0xFFE8F5F2), Color(0xFFFFF4E2), Color(0xFFF0EDF8)),
    taskBgGradientColors = listOf(
      listOf(Color(0xFF527CB8), Color(0xFF3D6FA8)),
      listOf(Color(0xFF258F88), Color(0xFF207D78)),
      listOf(Color(0xFFB77B2C), Color(0xFF99631F)),
      listOf(Color(0xFF7664A8), Color(0xFF62528F)),
    ),
    taskIconColors = listOf(Color(0xFF527CB8), Color(0xFF258F88), Color(0xFFB77B2C), Color(0xFF7664A8)),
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

val darkCustomColors =
  CustomColors(
    appTitleGradientColors = listOf(primaryDark, primaryDark),
    tabHeaderBgColor = primaryDark,
    taskCardBgColor = surfaceContainerHighDark,
    taskBgColors = listOf(Color(0xFF1A2A41), Color(0xFF142D2D), Color(0xFF302719), Color(0xFF29233A)),
    taskBgGradientColors = listOf(
      listOf(Color(0xFF7097C7), Color(0xFF527CB8)),
      listOf(Color(0xFF5AB8B0), Color(0xFF258F88)),
      listOf(Color(0xFFD6AE6C), Color(0xFFB77B2C)),
      listOf(Color(0xFFAA9ACF), Color(0xFF7664A8)),
    ),
    taskIconColors = listOf(Color(0xFF8AB0DF), Color(0xFF6DC8BF), Color(0xFFE5C18C), Color(0xFFB4A5D8)),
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

val MaterialTheme.customColors: CustomColors
  @Composable @ReadOnlyComposable get() = LocalCustomColors.current

/**
 * Controls the color of the phone's status bar icons based on whether the app is using a dark
 * theme.
 */
@Composable
fun StatusBarColorController(useDarkTheme: Boolean) {
  val view = LocalView.current
  val currentWindow = (view.context as? Activity)?.window

  if (currentWindow != null) {
    SideEffect {
      WindowCompat.setDecorFitsSystemWindows(currentWindow, false)
      SystemBars.applySystemBarsAppearance(window = currentWindow, useDarkTheme = useDarkTheme)
    }
  }
}

@Composable
fun GalleryTheme(content: @Composable () -> Unit) {
  val themeOverride = ThemeSettings.themeOverride
  val darkTheme: Boolean =
    (isSystemInDarkTheme() || themeOverride.value == Theme.THEME_DARK) &&
      themeOverride.value != Theme.THEME_LIGHT
  val view = LocalView.current

  StatusBarColorController(useDarkTheme = darkTheme)

  val colorScheme =
    when {
      darkTheme -> darkScheme
      else -> lightScheme
    }

  val customColorsPalette = if (darkTheme) darkCustomColors else lightCustomColors

  CompositionLocalProvider(LocalCustomColors provides customColorsPalette) {
    MaterialTheme(colorScheme = colorScheme, typography = AppTypography, content = content)
  }

  // Make sure the navigation bar stays transparent on manual theme changes.
  LaunchedEffect(darkTheme) {
    (view.context as? Activity)?.window?.let { window ->
      window.isNavigationBarContrastEnforced = false
    }
  }
}
