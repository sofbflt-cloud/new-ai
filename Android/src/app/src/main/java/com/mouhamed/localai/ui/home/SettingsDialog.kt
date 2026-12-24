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

package com.mouhamed.localai.ui.home

import android.app.Activity
import android.app.UiModeManager
import android.content.Context
import androidx.annotation.StringRes
import androidx.compose.foundation.border
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.CheckCircle
import androidx.compose.material.icons.rounded.Tune
import androidx.compose.material.icons.rounded.Palette
import androidx.compose.material.icons.rounded.Language
import androidx.compose.material.icons.rounded.Info
import androidx.compose.material.icons.rounded.GraphicEq
import androidx.compose.material.icons.rounded.Analytics
import androidx.compose.material.icons.rounded.PrivacyTip
import androidx.compose.material.icons.rounded.Description
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material.icons.outlined.Send
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.MultiChoiceSegmentedButtonRow
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.RadioButton
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.mouhamed.localai.AppLanguage
import com.mouhamed.localai.BuildConfig
import com.mouhamed.localai.R
import com.mouhamed.localai.proto.Theme
import com.mouhamed.localai.services.asr.AsrEngineType
import com.mouhamed.localai.ui.common.ClickableLink
import com.mouhamed.localai.ui.modelmanager.ModelManagerViewModel
import com.mouhamed.localai.ui.modelmanager.checkAsrEngineSupport
import com.mouhamed.localai.ui.modelmanager.saveAsrEngineType
import com.mouhamed.localai.ui.theme.ThemeSettings
import com.mouhamed.localai.ui.theme.labelSmallNarrow
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale
import kotlin.math.min

private val THEME_OPTIONS = listOf(Theme.THEME_AUTO, Theme.THEME_LIGHT, Theme.THEME_DARK)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SettingsDialog(
  curThemeOverride: Theme,
  curFirebaseAnalytics: Boolean,
  modelManagerViewModel: ModelManagerViewModel,
  onDismissed: () -> Unit,
) {
  val context = LocalContext.current
  var selectedLanguage by remember { mutableStateOf(AppLanguage.current(context)) }
  var legalPage by remember { mutableStateOf<String?>(null) }
  var selectedTheme by remember { mutableStateOf(curThemeOverride) }
  var selectedFirebaseAnalytics by remember { mutableStateOf(curFirebaseAnalytics) }
  val interactionSource = remember { MutableInteractionSource() }

  LaunchedEffect(Unit) { modelManagerViewModel.checkAsrEngineSupport() }

  Dialog(
    onDismissRequest = onDismissed,
    properties = DialogProperties(usePlatformDefaultWidth = false),
  ) {
    val focusManager = LocalFocusManager.current
    Card(
      modifier =
        Modifier.fillMaxSize().clickable(
          interactionSource = interactionSource,
          indication = null, // Disable the ripple effect
        ) {
          focusManager.clearFocus()
        },
      shape = RoundedCornerShape(0.dp),
    ) {
      Column(
        modifier = Modifier.fillMaxSize().padding(horizontal = 16.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
      ) {

        Box(
          modifier = Modifier.fillMaxWidth().background(
            brush = Brush.linearGradient(listOf(MaterialTheme.colorScheme.primary, MaterialTheme.colorScheme.tertiary)),
            shape = RoundedCornerShape(26.dp),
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
        Column(
          modifier = Modifier.verticalScroll(rememberScrollState()).weight(1f, fill = true),
          verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
          // Theme switcher.
          Column(
            modifier = Modifier.fillMaxWidth()
              .background(MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.35f), RoundedCornerShape(22.dp))
              .border(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.22f), RoundedCornerShape(22.dp))
              .padding(16.dp)
              .semantics(mergeDescendants = true) {},
            verticalArrangement = Arrangement.spacedBy(12.dp),
          ) {
            SettingsSectionHeading(
              title = stringResource(R.string.theme_title),
              icon = Icons.Rounded.Palette,
              accent = MaterialTheme.colorScheme.primary,
              iconBackground = MaterialTheme.colorScheme.primaryContainer,
            )
            MultiChoiceSegmentedButtonRow {
              THEME_OPTIONS.forEachIndexed { index, theme ->
                SegmentedButton(
                  shape =
                    SegmentedButtonDefaults.itemShape(index = index, count = THEME_OPTIONS.size),
                  onCheckedChange = {
                    selectedTheme = theme

                    // Update theme settings.
                    // This will update app's theme.
                    ThemeSettings.themeOverride.value = theme

                    // Save to data store.
                    modelManagerViewModel.saveThemeOverride(theme)

                    // Update ui mode.
                    //
                    // This is necessary to make other Activities launched from MainActivity to have
                    // the correct theme.
                    val uiModeManager =
                      context.applicationContext.getSystemService(Context.UI_MODE_SERVICE)
                        as UiModeManager
                    when (theme) {
                      Theme.THEME_LIGHT ->
                        uiModeManager.setApplicationNightMode(UiModeManager.MODE_NIGHT_NO)
                      Theme.THEME_DARK ->
                        uiModeManager.setApplicationNightMode(UiModeManager.MODE_NIGHT_YES)
                      Theme.THEME_AUTO,
                      Theme.THEME_UNSPECIFIED,
                      Theme.UNRECOGNIZED ->
                        uiModeManager.setApplicationNightMode(UiModeManager.MODE_NIGHT_AUTO)
                    }
                  },
                  checked = theme == selectedTheme,
                  label = {
                    Text(
                      stringResource(themeLabelRes(theme)),
                      maxLines = 1,
                      overflow = TextOverflow.Ellipsis,
                      softWrap = false,
                    )
                  },
                )
              }
            }
          }

          val selectedAsrEngine by
            modelManagerViewModel.selectedAsrEngineType.collectAsStateWithLifecycle()
          val supportedAsrEngines by
            modelManagerViewModel.supportedAsrEngines.collectAsStateWithLifecycle()


          // App language selector.
          Card(
            modifier = Modifier.fillMaxWidth().border(1.dp, MaterialTheme.colorScheme.secondary.copy(alpha = 0.20f), RoundedCornerShape(22.dp)),
            shape = RoundedCornerShape(22.dp),
          ) {
            Column(
              modifier = Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.secondaryContainer.copy(alpha = 0.26f), RoundedCornerShape(22.dp)).padding(16.dp),
              verticalArrangement = Arrangement.spacedBy(14.dp),
            ) {
              SettingsSectionHeading(
                title = stringResource(R.string.app_language_title),
                icon = Icons.Rounded.Language,
                accent = MaterialTheme.colorScheme.secondary,
                iconBackground = MaterialTheme.colorScheme.secondaryContainer,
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


          // Local AI identity and developer information.
          Card(
            modifier = Modifier.fillMaxWidth().border(1.dp, MaterialTheme.colorScheme.tertiary.copy(alpha = 0.24f), RoundedCornerShape(24.dp)),
            shape = RoundedCornerShape(24.dp),
          ) {
            Column(
              modifier = Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.tertiaryContainer.copy(alpha = 0.22f), RoundedCornerShape(24.dp)).padding(18.dp),
              verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
              SettingsSectionHeading(
                title = stringResource(R.string.about_local_ai_title),
                icon = Icons.Rounded.Info,
                accent = MaterialTheme.colorScheme.tertiary,
                iconBackground = MaterialTheme.colorScheme.tertiaryContainer,
              )
              Text(stringResource(R.string.about_local_ai_description), style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
              Text(stringResource(R.string.developer_label), style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Bold))
              ClickableLink(
                url = "https://t.me/mouhamed_ma",
                linkText = stringResource(R.string.telegram_contact),
                icon = Icons.Outlined.Send,
                textAlign = TextAlign.Start,
                modifier = Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.secondaryContainer.copy(alpha = 0.34f), RoundedCornerShape(15.dp)).border(1.dp, MaterialTheme.colorScheme.secondary.copy(alpha = 0.20f), RoundedCornerShape(15.dp)).padding(12.dp),
              )
              ClickableLink(
                url = "https://t.me/illctil",
                linkText = stringResource(R.string.telegram_channel),
                icon = Icons.Outlined.Send,
                textAlign = TextAlign.Start,
                modifier = Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.secondaryContainer.copy(alpha = 0.34f), RoundedCornerShape(15.dp)).border(1.dp, MaterialTheme.colorScheme.secondary.copy(alpha = 0.20f), RoundedCornerShape(15.dp)).padding(12.dp),
              )
              OutlinedButton(
                onClick = { legalPage = "privacy" },
                modifier = Modifier.fillMaxWidth(),
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.45f)),
                shape = RoundedCornerShape(14.dp),
              ) {
                Icon(Icons.Rounded.PrivacyTip, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
                Text(stringResource(R.string.privacy_policy_title), fontWeight = FontWeight.SemiBold)
              }
              OutlinedButton(
                onClick = { legalPage = "terms" },
                modifier = Modifier.fillMaxWidth(),
                border = BorderStroke(1.dp, MaterialTheme.colorScheme.tertiary.copy(alpha = 0.45f)),
                shape = RoundedCornerShape(14.dp),
              ) {
                Icon(Icons.Rounded.Description, contentDescription = null, tint = MaterialTheme.colorScheme.tertiary)
                Text(stringResource(R.string.terms_of_use_title), fontWeight = FontWeight.SemiBold)
              }
            }
          }

          // Speech Recognition Engine switcher.
          Column(
            modifier = Modifier.fillMaxWidth()
              .background(MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.22f), RoundedCornerShape(22.dp))
              .border(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.18f), RoundedCornerShape(22.dp))
              .padding(16.dp)
              .semantics(mergeDescendants = true) {},
            verticalArrangement = Arrangement.spacedBy(12.dp),
          ) {
            SettingsSectionHeading(
              title = stringResource(R.string.asr_engine_title),
              icon = Icons.Rounded.GraphicEq,
              accent = MaterialTheme.colorScheme.primary,
              iconBackground = MaterialTheme.colorScheme.primaryContainer,
            )
            Column(
              modifier = Modifier.selectableGroup(),
              verticalArrangement = Arrangement.spacedBy(2.dp),
            ) {
              for (engineType in AsrEngineType.entries) {
                // Only engines whose model is ready can be selected.
                val isSupported = engineType in supportedAsrEngines
                AsrEngineOptionRow(
                  title = stringResource(asrEngineLabelResId(engineType)),
                  subtitle =
                    if (!isSupported) {
                      stringResource(R.string.model_unavailable_status)
                    } else {
                      null
                    },
                  selected = selectedAsrEngine == engineType,
                  enabled = isSupported,
                  onClick = {
                    if (isSupported) {
                      modelManagerViewModel.saveAsrEngineType(engineType)
                    }
                  },
                )
              }
            }
          }

            Row(
              modifier = Modifier.fillMaxWidth()
                .background(MaterialTheme.colorScheme.tertiaryContainer.copy(alpha = 0.25f), RoundedCornerShape(20.dp))
                .border(1.dp, MaterialTheme.colorScheme.tertiary.copy(alpha = 0.20f), RoundedCornerShape(20.dp))
                .padding(16.dp)
                .semantics(mergeDescendants = true) {},
              verticalAlignment = Alignment.CenterVertically,
              horizontalArrangement = Arrangement.spacedBy(12.dp),
            ) {
              Box(modifier = Modifier.background(MaterialTheme.colorScheme.tertiaryContainer, CircleShape).padding(10.dp)) {
                Icon(Icons.Rounded.Analytics, contentDescription = null, tint = MaterialTheme.colorScheme.tertiary)
              }
              Column(
                modifier = Modifier.weight(1f).padding(end = 16.dp),
                verticalArrangement = Arrangement.spacedBy(2.dp),
              ) {
                Text(
                  stringResource(R.string.settings_dialog_firebase_analytics_title),
                  style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Medium),
                )
                Text(
                  stringResource(R.string.settings_dialog_firebase_analytics_description),
                  style = MaterialTheme.typography.bodySmall,
                  color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
              }
              Switch(
                checked = selectedFirebaseAnalytics,
                onCheckedChange = { checked ->
                  selectedFirebaseAnalytics = checked
                  modelManagerViewModel.saveFirebaseAnalytics(checked)
                },
              )
            }


        }

        // Button row.
        Button(
          onClick = onDismissed,
          modifier = Modifier.fillMaxWidth().height(52.dp),
          shape = RoundedCornerShape(16.dp),
        ) {
          Icon(Icons.Rounded.Close, contentDescription = null)
          Text(stringResource(R.string.close), fontWeight = FontWeight.Bold)
        }
      }
    }
  }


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
(theme: Theme): Int =
  when (theme) {
    Theme.THEME_AUTO -> R.string.theme_auto
    Theme.THEME_LIGHT -> R.string.theme_light
    Theme.THEME_DARK -> R.string.theme_dark
    else -> R.string.unknown
  }

@StringRes
private fun asrEngineLabelResId(engineType: AsrEngineType): Int =
  when (engineType) {
    AsrEngineType.SYSTEM_DEFAULT -> R.string.asr_engine_system_default
    AsrEngineType.MLKIT_BASIC -> R.string.asr_engine_mlkit_basic
    AsrEngineType.MLKIT_ADVANCED -> R.string.asr_engine_mlkit_advanced
    AsrEngineType.SPEECH_PROCESSOR -> R.string.asr_engine_speech_processor
  }

@Composable
private fun AsrEngineOptionRow(
  title: String,
  subtitle: String?,
  selected: Boolean,
  enabled: Boolean,
  onClick: () -> Unit,
) {
  Row(
    modifier =
      Modifier.fillMaxWidth()
        .selectable(
          selected = selected,
          enabled = enabled,
          role = Role.RadioButton,
          onClick = onClick,
        )
        .padding(vertical = 4.dp),
    verticalAlignment = Alignment.CenterVertically,
    horizontalArrangement = Arrangement.SpaceBetween,
  ) {
    Column(modifier = Modifier.weight(1f)) {
      Text(
        text = title,
        style = MaterialTheme.typography.bodyMedium,
        color =
          if (enabled) MaterialTheme.colorScheme.onSurface
          else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.38f),
      )
      if (subtitle != null) {
        Text(
          text = subtitle,
          style = MaterialTheme.typography.bodySmall,
          color = MaterialTheme.colorScheme.error,
        )
      }
    }
    RadioButton(selected = selected, onClick = null, enabled = enabled)
  }
}
