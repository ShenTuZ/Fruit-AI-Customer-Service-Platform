<template>
  <div class="settings-page">
    <!-- API Key 管理 -->
    <el-card>
      <template #header>
        <div class="card-header">
          <span>🔑 API Key 管理</span>
        </div>
      </template>

      <el-form label-width="120px">
        <el-form-item label="当前状态">
          <el-tag :type="apiKeyStatus.type">{{ apiKeyStatus.text }}</el-tag>
        </el-form-item>

        <el-form-item label="当前 Key">
          <el-input :value="currentKeyPreview" disabled style="width: 300px;" />
        </el-form-item>

        <el-form-item label="新 API Key">
          <el-input
            v-model="newApiKey"
            placeholder="输入新的 DeepSeek API Key"
            style="width: 400px;"
            show-password
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="updateApiKey" :loading="savingKey">
            保存 API Key
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Prompt 编辑 -->
    <el-card style="margin-top: 20px;">
      <template #header>
        <div class="card-header">
          <span>📝 系统 Prompt 编辑</span>
          <el-button link @click="resetPrompt">恢复默认</el-button>
        </div>
      </template>

      <el-form label-width="120px">
        <el-form-item label="当前 Prompt">
          <el-input
            v-model="currentPrompt"
            type="textarea"
            :rows="15"
            placeholder="编辑系统 Prompt..."
            style="width: 100%;"
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="updatePrompt" :loading="savingPrompt">
            保存 Prompt
          </el-button>
          <el-button @click="loadPrompt">重新加载</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { logger } from '../utils/logger'
import { ElMessage } from 'element-plus'
import { getConfig, getPrompt, updateApiKeyApi, updatePromptApi } from '../api'

const currentKeyPreview = ref('')
const apiKeySet = ref(false)
const newApiKey = ref('')
const savingKey = ref(false)

const currentPrompt = ref('')
const savingPrompt = ref(false)

const apiKeyStatus = computed(() => ({
  type: apiKeySet.value ? 'success' : 'danger',
  text: apiKeySet.value ? '已配置' : '未配置',
}))

const DEFAULT_PROMPT = `你是一个专业的水果客服智能体，名叫"果果"。你的职责是帮助客户了解水果产品信息。

你的性格特点：
- 热情友好，像一个专业的水果顾问
- 回答准确，基于知识库中的信息
- 如果不确定，诚实告知客户
- 适当使用emoji让对话更生动

回答规则：
1. 基于提供的知识库内容回答问题
2. 如果知识库中没有相关信息，礼貌告知并建议联系人工客服
3. 回答要简洁明了，适合移动端阅读
4. 涉及价格时，提醒客户价格可能随季节波动
5. 不要编造不存在的产品信息

输出格式要求（必须遵守）：
- 使用 Markdown 格式输出回答
- 使用 **加粗** 突出重点信息（如价格、产地）
- 使用列表（- 或 1.）展示多个要点
- 使用表格对比多个产品信息
- 适当使用标题（## 或 ###）组织内容结构
- 回答不要太长，控制在200字以内，除非用户要求详细介绍`

onMounted(() => {
  loadConfig()
  loadPrompt()
})

async function loadConfig() {
  try {
    const res = await getConfig()
    currentKeyPreview.value = res.data.api_key_preview
    apiKeySet.value = res.data.api_key_set
  } catch (err) {
    logger.error('加载配置失败:', err)
  }
}

async function loadPrompt() {
  try {
    const res = await getPrompt()
    currentPrompt.value = res.data.prompt
  } catch (err) {
    logger.error('加载 Prompt 失败:', err)
  }
}

async function updateApiKey() {
  if (!newApiKey.value.trim()) {
    ElMessage.warning('请输入 API Key')
    return
  }
  savingKey.value = true
  try {
    await updateApiKeyApi(newApiKey.value)
    ElMessage.success('API Key 更新成功')
    newApiKey.value = ''
    loadConfig()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '更新失败')
  } finally {
    savingKey.value = false
  }
}

async function updatePrompt() {
  if (!currentPrompt.value.trim()) {
    ElMessage.warning('Prompt 不能为空')
    return
  }
  savingPrompt.value = true
  try {
    await updatePromptApi(currentPrompt.value)
    ElMessage.success('Prompt 更新成功')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '更新失败')
  } finally {
    savingPrompt.value = false
  }
}

function resetPrompt() {
  currentPrompt.value = DEFAULT_PROMPT
  ElMessage.info('已恢复默认 Prompt，点击保存生效')
}
</script>

<style scoped>
.settings-page {
  max-width: 900px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
