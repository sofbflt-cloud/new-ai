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

package com.mouhamed.localai.di

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.core.DataStoreFactory
import androidx.datastore.core.Serializer
import androidx.datastore.core.handlers.ReplaceFileCorruptionHandler
import androidx.datastore.dataStoreFile
import com.mouhamed.localai.AppLifecycleProvider
import com.mouhamed.localai.BenchmarkResultsSerializer
import com.mouhamed.localai.BuildConfig
import com.mouhamed.localai.CutoutsSerializer
import com.mouhamed.localai.GalleryLifecycleProvider
import com.mouhamed.localai.SettingsSerializer
import com.mouhamed.localai.SkillsSerializer
import com.mouhamed.localai.UserDataSerializer
import com.mouhamed.localai.data.ChatSessionRepository
import com.mouhamed.localai.data.DataStoreRepository
import com.mouhamed.localai.data.DefaultChatSessionRepository
import com.mouhamed.localai.data.DefaultDataStoreRepository
import com.mouhamed.localai.data.DefaultDownloadRepository
import com.mouhamed.localai.data.DefaultNetworkStateProvider
import com.mouhamed.localai.data.DownloadRepository
import com.mouhamed.localai.data.LiteRtLmModelDownloader
import com.mouhamed.localai.data.ModelDownloader
import com.mouhamed.localai.data.NetworkStateProvider
import com.mouhamed.localai.data.RuntimeType
import com.mouhamed.localai.data.RuntimeTypeKey
import com.mouhamed.localai.proto.BenchmarkResults
import com.mouhamed.localai.proto.CutoutCollection
import com.mouhamed.localai.proto.Settings
import com.mouhamed.localai.proto.Skills
import com.mouhamed.localai.proto.UserData
import com.mouhamed.localai.runtime.aicore.AICoreModelDownloader
import com.squareup.moshi.Moshi
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import dagger.multibindings.IntoMap
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
internal object AppModule {

  // Provides the SettingsSerializer
  @Provides
  @Singleton
  fun provideSettingsSerializer(): Serializer<Settings> {
    return SettingsSerializer
  }

  // Provides the CutoutSerializer
  @Provides
  @Singleton
  fun provideCutoutSerializer(): Serializer<CutoutCollection> {
    return CutoutsSerializer
  }

  // Provides the UserDataSerializer
  @Provides
  @Singleton
  fun provideUserDataSerializer(): Serializer<UserData> {
    return UserDataSerializer
  }

  // Provides the BenchmarkResultsSerializer
  @Provides
  @Singleton
  fun provideBenchmarkResultsSerializer(): Serializer<BenchmarkResults> {
    return BenchmarkResultsSerializer
  }

  // Provides the SkillsSerializer
  @Provides
  @Singleton
  fun provideSkillsSerializer(): Serializer<Skills> {
    return SkillsSerializer
  }

  // Provides DataStore<Settings>
  @Provides
  @Singleton
  fun provideSettingsDataStore(
    @ApplicationContext context: Context,
    settingsSerializer: Serializer<Settings>,
  ): DataStore<Settings> {
    return DataStoreFactory.create(
      serializer = settingsSerializer,
      produceFile = { context.dataStoreFile("settings.pb") },
    )
  }

  // Provides DataStore<CutoutCollection>
  @Provides
  @Singleton
  fun provideCutoutsDataStore(
    @ApplicationContext context: Context,
    cutoutsSerializer: Serializer<CutoutCollection>,
  ): DataStore<CutoutCollection> {
    return DataStoreFactory.create(
      serializer = cutoutsSerializer,
      produceFile = { context.dataStoreFile("cutouts.pb") },
    )
  }

  // Provides DataStore<UserData>
  @Provides
  @Singleton
  fun provideUserDataDataStore(
    @ApplicationContext context: Context,
    userDataSerializer: Serializer<UserData>,
  ): DataStore<UserData> {
    return DataStoreFactory.create(
      serializer = userDataSerializer,
      corruptionHandler = ReplaceFileCorruptionHandler { UserData.getDefaultInstance() },
      produceFile = { context.dataStoreFile("user_data.pb") },
    )
  }

  // Provides DataStore<BenchmarkResults>
  @Provides
  @Singleton
  fun provideBenchmarkResultsDataStore(
    @ApplicationContext context: Context,
    benchmarkResultsSerializer: Serializer<BenchmarkResults>,
  ): DataStore<BenchmarkResults> {
    return DataStoreFactory.create(
      serializer = benchmarkResultsSerializer,
      produceFile = { context.dataStoreFile("benchmark_results.pb") },
    )
  }

  // Provides DataStore<Skills>
  @Provides
  @Singleton
  fun provideSkillsDataStore(
    @ApplicationContext context: Context,
    skillsSerializer: Serializer<Skills>,
  ): DataStore<Skills> {
    return DataStoreFactory.create(
      serializer = skillsSerializer,
      produceFile = { context.dataStoreFile("skills.pb") },
    )
  }

  // Provides AppLifecycleProvider
  @Provides
  @Singleton
  fun provideAppLifecycleProvider(): AppLifecycleProvider {
    return GalleryLifecycleProvider()
  }

  // Provides DataStoreRepository
  @Provides
  @Singleton
  fun provideDataStoreRepository(
    dataStore: DataStore<Settings>,
    userDataDataStore: DataStore<UserData>,
    cutoutsDataStore: DataStore<CutoutCollection>,
    benchmarkResultsStore: DataStore<BenchmarkResults>,
    skillsDataStore: DataStore<Skills>,
  ): DataStoreRepository {
    return DefaultDataStoreRepository(
      dataStore,
      userDataDataStore,
      cutoutsDataStore,
      benchmarkResultsStore,
      skillsDataStore,
    )
  }

  // Provides ChatSessionRepository
  @Provides
  @Singleton
  fun provideChatSessionRepository(userDataDataStore: DataStore<UserData>): ChatSessionRepository {
    return DefaultChatSessionRepository(userDataDataStore)
  }

  // Provides DownloadRepository
  @Provides
  @Singleton
  fun provideDownloadRepository(
    @ApplicationContext context: Context,
    lifecycleProvider: AppLifecycleProvider,
  ): DownloadRepository {
    return DefaultDownloadRepository(context, lifecycleProvider)
  }

  @Provides
  @Singleton
  fun provideNetworkStateProvider(@ApplicationContext context: Context): NetworkStateProvider {
    return DefaultNetworkStateProvider(context)
  }

  @Provides
  @Singleton
  @IntoMap
  @RuntimeTypeKey(RuntimeType.UNKNOWN)
  fun provideUnknownModelDownloader(
    @ApplicationContext context: Context,
    downloadRepository: DownloadRepository,
  ): ModelDownloader {
    return LiteRtLmModelDownloader(context, downloadRepository)
  }

  @Provides
  @Singleton
  @IntoMap
  @RuntimeTypeKey(RuntimeType.LITERT_LM)
  fun provideLiteRtLmModelDownloader(
    @ApplicationContext context: Context,
    downloadRepository: DownloadRepository,
  ): ModelDownloader {
    return LiteRtLmModelDownloader(context, downloadRepository)
  }

  @Provides
  @Singleton
  @IntoMap
  @RuntimeTypeKey(RuntimeType.AICORE)
  fun provideAICoreModelDownloader(@ApplicationContext context: Context): ModelDownloader {
    return AICoreModelDownloader(context)
  }

  @Provides
  @Singleton
  fun provideMoshi(): Moshi {
    return Moshi.Builder().build()
  }
}
