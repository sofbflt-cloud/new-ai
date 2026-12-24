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

package com.mouhamed.localai

import android.app.Application
import android.os.Process
import com.mouhamed.localai.data.DataStoreRepository
import com.mouhamed.localai.notifications.NotificationScheduleManager
import com.mouhamed.localai.services.tts.TtsMemoryTrimCallbacks
import com.mouhamed.localai.ui.theme.ThemeSettings
import com.google.firebase.FirebaseApp
import dagger.hilt.android.HiltAndroidApp
import javax.inject.Inject

@HiltAndroidApp
class LocalAiApplication : Application() {

  @Inject lateinit var dataStoreRepository: DataStoreRepository
  @Inject lateinit var notificationScheduleManager: NotificationScheduleManager
  @Inject lateinit var ttsMemoryTrimCallbacks: TtsMemoryTrimCallbacks

  override fun onCreate() {
    // androidx.pdf parses PDFs in an isolated service process, which also instantiates this
    // Application. Isolated processes have no access to storage or most system services (e.g.
    // Firebase initialization crashes there), so skip all app initialization in them.
    if (Process.isIsolated()) {
      return
    }
    super.onCreate()
    registerComponentCallbacks(ttsMemoryTrimCallbacks)
    // Initialize the notification schedule manager to load the scheduled notifications from the
    // disk.
    notificationScheduleManager.initialize()

    // Load saved theme.
    ThemeSettings.themeOverride.value = dataStoreRepository.readTheme()

    FirebaseApp.initializeApp(this)
    firebaseAnalytics?.setAnalyticsCollectionEnabled(dataStoreRepository.readFirebaseAnalytics())
  }
}
