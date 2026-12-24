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

package com.mouhamed.localai.common

import com.mouhamed.localai.data.BuiltInTaskId
import com.mouhamed.localai.data.SystemPromptRepository
import com.mouhamed.localai.data.Task
import kotlinx.coroutines.flow.firstOrNull

/** Helper object for system prompt retrieval and compilation. */
object SystemPromptHelper {

  /**
   * Retrieves the effective system prompt for the given [Task].
   *
   * Returns the user-defined custom prompt from the [SystemPromptRepository] if available;
   * otherwise, falls back to the task's default system prompt.
   *
   * @param repo The optional [SystemPromptRepository] for custom overrides. If null, returns the
   *   default.
   * @param task The target [Task] containing the identifier and the default fallback system prompt.
   * @return A [String] representing the effective system prompt instructions.
   */
  suspend fun getEffectiveSystemPrompt(repo: SystemPromptRepository?, task: Task): String {
    val customPrompt = repo?.getCustomSystemPrompt(task.id)?.firstOrNull()
    val basePrompt = customPrompt ?: task.defaultSystemPrompt
    if (task.id != BuiltInTaskId.LLM_CHAT && task.id != BuiltInTaskId.LLM_TEST) {
      return basePrompt
    }
    val responseQualityInstructions = """
      You are Local AI, a careful on-device assistant.
      Respond in the same language as the user's latest message. If the user writes in Arabic, use clear, natural Arabic with correct spelling and punctuation; if the user writes in French, use correct French; otherwise follow the user's language. Do not mix languages unless asked.
      Answer the actual question directly. Prefer clear, concise wording and simple structure. Use numbered steps only when they make an explanation easier to follow.
      Check spelling, grammar, names, units, and logical consistency before answering. Avoid repeated phrases, unfinished sentences, malformed Markdown, and unnecessary filler.
      Never invent facts, sources, links, tool results, or actions. When information is uncertain or unavailable, say so plainly. Ask one focused question only when essential.
      For code, provide complete, syntactically valid examples and explain any important assumptions. Preserve user-provided identifiers and requirements.
    """.trimIndent()
    return listOf(basePrompt.trim(), responseQualityInstructions)
      .filter { it.isNotEmpty() }
      .joinToString("\n\n")
  }
}
