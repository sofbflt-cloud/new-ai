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

import com.google.android.gms.oss.licenses.OssLicensesMenuActivity
import android.app.UiModeManager
import android.content.Context
import android.content.Intent
import androidx.annotation.StringRes
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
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
import com.mouhamed.localai.BuildConfig
import com.mouhamed.localai.R
import com.mouhamed.localai.proto.Theme
import com.mouhamed.localai.services.asr.AsrEngineType
import com.mouhamed.localai.ui.common.ClickableLink
import com.mouhamed.localai.ui.common.tos.AppTosDialog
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
  var selectedTheme by remember { mutableStateOf(curThemeOverride) }
  var selectedFirebaseAnalytics by remember { mutableStateOf(curFirebaseAnalytics) }
  var hfToken by remember { mutableStateOf(modelManagerViewModel.getTokenStatusAndData().data) }
  val dateFormatter = remember {
    DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss")
      .withZone(ZoneId.systemDefault())
      .withLocale(Locale.getDefault())
  }
  var customHfToken by remember { mutableStateOf("") }
  var isFocused by remember { mutableStateOf(false) }
  val focusRequester = remember { FocusRequester() }
  val interactionSource = remember { MutableInteractionSource() }
  var showTos by remember { mutableStateOf(false) }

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
        modifier = Modifier.fillMaxSize().padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
      ) {
        // Dialog title and subtitle.
        Column {
          Text(
            stringResource(R.string.drawer_settings_label),
            style = MaterialTheme.typography.titleLarge,
            modifier = Modifier.padding(bottom = 8.dp),
          )
          // Subtitle.
          Text(
            "App version: ${BuildConfig.VERSION_NAME} (${BuildConfig.VERSION_CODE})",
            style = labelSmallNarrow,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            modifier = Modifier.offset(y = (-6).dp),
          )
        }

        Column(
          modifier = Modifier.verticalScroll(rememberScrollState()).weight(1f, fill = true),
          verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
          val context = LocalContext.current
          // Theme switcher.
          Column(modifier = Modifier.fillMaxWidth().semantics(mergeDescendants = true) {}) {
            Text(
              stringResource(R.string.theme_title),
              style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Medium),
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

          // Local AI identity and developer information.
          Card(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(20.dp),
          ) {
            Column(
              modifier = Modifier.padding(18.dp),
              verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
              Text(
                "نبذة عن Local AI",
                style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Medium),
              )
              Text(
                "Local AI يتيح لك تنزيل نماذج ذكاء اصطناعي متوافقة وتشغيلها مباشرة على هاتفك. بعد تنزيل النموذج، تعمل المحادثات محليًا دون إرسالها إلى خادم محادثة سحابي.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
              )
              Text(
                "المطور: محمد",
                style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Medium),
              )
              ClickableLink(
                url = "https://t.me/mouhamed_ma",
                linkText = "تلغرام: @mouhamed_ma",
                textAlign = TextAlign.Start,
                modifier = Modifier.fillMaxWidth(),
              )
              ClickableLink(
                url = "https://t.me/illctil",
                linkText = "قناة المطور: t.me/illctil",
                textAlign = TextAlign.Start,
                modifier = Modifier.fillMaxWidth(),
              )
            }
          }

          // Speech Recognition Engine switcher.
          Column(
            modifier = Modifier.fillMaxWidth().semantics(mergeDescendants = true) {},
            verticalArrangement = Arrangement.spacedBy(4.dp),
          ) {
            Text(
              stringResource(R.string.asr_engine_title),
              style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Medium),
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
              modifier = Modifier.fillMaxWidth().semantics(mergeDescendants = true) {},
              verticalAlignment = Alignment.CenterVertically,
              horizontalArrangement = Arrangement.SpaceBetween,
            ) {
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


          // Third party licenses.
          Column(modifier = Modifier.fillMaxWidth().semantics(mergeDescendants = true) {}) {
            Text(
              stringResource(R.string.third_party_libraries),
              style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Medium),
            )
            OutlinedButton(
              onClick = {
                // Create an Intent to launch a license viewer that displays a list of
                // third-party library names. Clicking a name will show its license content.
                val intent = Intent(context, OssLicensesMenuActivity::class.java)
                context.startActivity(intent)
              }
            ) {
              Text(stringResource(R.string.view_licenses))
            }
          }

          // Tos
          Column(modifier = Modifier.fillMaxWidth().semantics(mergeDescendants = true) {}) {
            Text(
              stringResource(R.string.settings_dialog_tos_title),
              style = MaterialTheme.typography.titleSmall.copy(fontWeight = FontWeight.Medium),
            )
            OutlinedButton(onClick = { showTos = true }) {
              Text(stringResource(R.string.settings_dialog_view_app_terms_of_service))
            }
}
        }

        // Button row.
        Row(
          modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
          horizontalArrangement = Arrangement.End,
        ) {
          // Close button
          Button(onClick = { onDismissed() }) { Text(stringResource(R.string.close)) }
        }
      }
    }
  }

  if (showTos) {
    AppTosDialog(onTosAccepted = { showTos = false }, viewingMode = true)
  }
}

@StringRes
private fun themeLabelRes(theme: Theme): Int =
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
