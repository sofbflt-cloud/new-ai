/*
 * Copyright 2026 Google LLC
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

package com.mouhamed.localai.customtasks.agentchat

import android.content.Context
import com.mouhamed.localai.data.DataStoreRepository
import com.mouhamed.localai.proto.Skill
import com.mouhamed.localai.skills.SkillsProvider
import com.mouhamed.localai.tools.CallJsSkillResultImage
import com.mouhamed.localai.tools.CallJsSkillResultWebview
import com.mouhamed.localai.tools.LoadSkillTool
import com.mouhamed.localai.tools.RunIntentTool
import com.mouhamed.localai.tools.RunJsTool
import com.mouhamed.localai.tools.RunMcpTool
import com.mouhamed.localai.tools.ToolAction
import com.mouhamed.localai.tools.ToolDefinition
import com.mouhamed.localai.tools.ToolsProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.channels.ReceiveChannel
import kotlinx.coroutines.channels.SendChannel
import kotlinx.coroutines.runBlocking

interface AgentTools : ToolsProvider {
  var context: Context
  var skillsProvider: SkillsProvider
  var dataStoreRepository: DataStoreRepository
  var mcpManagerViewModel: McpManagerViewModel
  var taskId: String
  val receiveActionChannel: ReceiveChannel<ToolAction>
  val sendActionChannel: SendChannel<ToolAction>
  var resultImageToShow: CallJsSkillResultImage?
  var resultWebviewToShow: CallJsSkillResultWebview?

  fun sendToolAction(action: ToolAction)
}

open class AgentToolsImpl : AgentTools {
  override lateinit var context: Context
  override lateinit var skillsProvider: SkillsProvider
  override lateinit var dataStoreRepository: DataStoreRepository
  override lateinit var mcpManagerViewModel: McpManagerViewModel
  override lateinit var taskId: String

  private val _actionChannel = Channel<ToolAction>(Channel.UNLIMITED)
  override val receiveActionChannel: ReceiveChannel<ToolAction> = _actionChannel
  override val sendActionChannel: SendChannel<ToolAction> = _actionChannel

  private val activeTools = mutableListOf<ToolDefinition>()

  private val delegatingSkillsProvider =
    object : SkillsProvider {
      override suspend fun loadSkills(defaultDisabledSkills: Set<String>) {
        skillsProvider.loadSkills(defaultDisabledSkills)
      }

      override suspend fun getAvailableSkills(): List<Skill> = skillsProvider.getAvailableSkills()

      override suspend fun getAllSkills(): List<Skill> = skillsProvider.getAllSkills()

      override suspend fun loadSkill(skillName: String): Skill? =
        skillsProvider.loadSkill(skillName)

      override suspend fun loadSkillIncludingDisabled(skillName: String): Skill? =
        skillsProvider.loadSkillIncludingDisabled(skillName)
    }

  val loadSkillTool: LoadSkillTool by lazy {
    LoadSkillTool(skillsProvider = delegatingSkillsProvider)
  }

  val runMcpTool: RunMcpTool by lazy {
    RunMcpTool(
      mcpServersProvider = mcpManagerViewModel,
      skillsProvider = delegatingSkillsProvider,
      taskId = taskId,
    )
  }

  val runJsTool: RunJsTool by lazy {
    RunJsTool(skillsProvider = delegatingSkillsProvider, dataStoreRepository = dataStoreRepository)
  }

  val runIntentTool: RunIntentTool by lazy {
    RunIntentTool(context = context, skillsProvider = delegatingSkillsProvider)
  }

  override fun getAvailableTools(): List<ToolDefinition> {
    return listOf(loadSkillTool, runMcpTool, runJsTool, runIntentTool) + activeTools
  }

  override fun registerTool(tool: ToolDefinition) {
    if (!activeTools.contains(tool)) {
      activeTools.add(tool)
    }
  }

  override fun unregisterTool(tool: ToolDefinition) {
    activeTools.remove(tool)
  }

  override var resultImageToShow: CallJsSkillResultImage?
    get() = runJsTool.resultImageToShow
    set(value) {
      runJsTool.resultImageToShow = value
    }

  override var resultWebviewToShow: CallJsSkillResultWebview?
    get() = runJsTool.resultWebviewToShow
    set(value) {
      runJsTool.resultWebviewToShow = value
    }

  override fun sendToolAction(action: ToolAction) {
    runBlocking(Dispatchers.Default) { _actionChannel.send(action) }
  }
}
