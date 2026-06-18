<template>
  <div class="rag-settings">
    <!-- 健康状态卡片 -->
    <el-row :gutter="20" class="status-row">
      <el-col :span="8">
        <el-card shadow="hover" class="status-card">
          <div class="status-item">
            <el-icon :size="32" :color="health.ollama === 'ok' ? '#67c23a' : '#f56c6c'">
              <Connection />
            </el-icon>
            <div class="status-info">
              <div class="status-label">Ollama 服务</div>
              <div class="status-value" :class="health.ollama === 'ok' ? 'text-success' : 'text-danger'">
                {{ health.ollama === 'ok' ? '已连接' : '未连接' }}
              </div>
              <div class="status-model">bge-m3 (1024维)</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="status-card">
          <div class="status-item">
            <el-icon :size="32" :color="health.chromadb === 'ok' ? '#67c23a' : '#f56c6c'">
              <Coin />
            </el-icon>
            <div class="status-info">
              <div class="status-label">ChromaDB 向量库</div>
              <div class="status-value" :class="health.chromadb === 'ok' ? 'text-success' : 'text-danger'">
                {{ health.chromadb === 'ok' ? '正常' : '异常' }}
              </div>
              <div class="status-model">{{ indexStatus.total_chunks || 0 }} 个文档块</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="status-card">
          <div class="status-item">
            <el-icon :size="32" :color="indexStatus.is_indexing ? '#e6a23c' : '#67c23a'">
              <Loading v-if="indexStatus.is_indexing" />
              <CircleCheck v-else />
            </el-icon>
            <div class="status-info">
              <div class="status-label">索引状态</div>
              <div class="status-value">
                {{ indexStatus.is_indexing ? '构建中...' : '就绪' }}
              </div>
              <div class="status-model">
                {{ indexStatus.file_count || 0 }} 个知识文件
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- RAG 参数配置 -->
    <el-card class="section-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span>RAG 参数配置</span>
          <el-button type="primary" size="small" @click="saveSettings" :loading="saving">
            保存配置
          </el-button>
        </div>
      </template>

      <el-form :model="settings" label-width="160px" class="settings-form">
        <el-form-item label="检索结果数量 (Top K)">
          <el-slider
            v-model="settings.top_k"
            :min="1"
            :max="10"
            :step="1"
            show-stops
            show-input
            :input-size="'small'"
          />
          <div class="form-tip">返回最相似的 K 个文档块，越大越全面但可能引入噪音</div>
        </el-form-item>

        <el-form-item label="分块大小 (字符)">
          <el-input-number
            v-model="settings.chunk_size"
            :min="200"
            :max="2000"
            :step="100"
          />
          <div class="form-tip">每个文档块的目标大小，建议 300-800</div>
        </el-form-item>

        <el-form-item label="相似度阈值">
          <el-slider
            v-model="settings.similarity_threshold"
            :min="0"
            :max="1"
            :step="0.05"
            show-input
            :format-tooltip="v => v.toFixed(2)"
          />
          <div class="form-tip">低于此分数的结果将被过滤，越大越严格</div>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 索引管理 -->
    <el-card class="section-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span>索引管理</span>
          <el-button type="warning" size="small" @click="reindexAll" :loading="reindexing">
            <el-icon><Refresh /></el-icon>
            全量重建索引
          </el-button>
        </div>
      </template>

      <el-descriptions :column="2" border>
        <el-descriptions-item label="总文档块数">{{ indexStatus.total_chunks || 0 }}</el-descriptions-item>
        <el-descriptions-item label="知识文件数">{{ indexStatus.file_count || 0 }}</el-descriptions-item>
        <el-descriptions-item label="Embedding 模型">{{ indexStatus.model_name || 'bge-m3' }}</el-descriptions-item>
        <el-descriptions-item label="上次构建时间">
          {{ indexStatus.last_build_time ? new Date(Number(indexStatus.last_build_time) * 1000).toLocaleString() : '未构建' }}
        </el-descriptions-item>
      </el-descriptions>

      <!-- 已索引文件列表 -->
      <div v-if="indexStatus.source_files && indexStatus.source_files.length" class="indexed-files">
        <h4>已索引文件</h4>
        <el-tag
          v-for="file in indexStatus.source_files"
          :key="file"
          class="file-tag"
          type="success"
          effect="plain"
        >
          {{ file }}
        </el-tag>
      </div>
    </el-card>

    <!-- 检索测试 -->
    <el-card class="section-card" shadow="hover">
      <template #header>
        <span>检索测试</span>
      </template>

      <div class="search-test">
        <el-input
          v-model="testQuery"
          placeholder="输入测试查询，如：苹果多少钱"
          class="search-input"
          @keyup.enter="runSearchTest"
        >
          <template #append>
            <el-button @click="runSearchTest" :loading="searching">
              <el-icon><Search /></el-icon>
            </el-button>
          </template>
        </el-input>

        <div v-if="searchResults.length" class="search-results">
          <div
            v-for="(result, idx) in searchResults"
            :key="idx"
            class="result-item"
          >
            <div class="result-header">
              <el-tag size="small" type="info">
                {{ result.metadata?.source_file || '未知' }}
              </el-tag>
              <el-tag size="small" type="warning">
                {{ result.metadata?.section_title || '未知' }}
              </el-tag>
              <span class="result-score">
                相似度: {{ (result.score * 100).toFixed(1) }}%
              </span>
            </div>
            <div class="result-text">{{ result.text }}</div>
          </div>
        </div>

        <el-empty v-else-if="searched" description="未检索到相关内容" :image-size="80" />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { logger } from '../utils/logger'
import { ElMessage } from 'element-plus'
import {
  getRagStatus,
  getRagHealth,
  triggerReindex,
  testRagSearch,
  updateRagSettings,
} from '../api/index'

// 健康状态
const health = reactive({
  ollama: 'unknown',
  chromadb: 'unknown',
})

// 索引状态
const indexStatus = reactive({
  total_chunks: 0,
  file_count: 0,
  model_name: '',
  last_build_time: '',
  is_indexing: false,
  source_files: [],
})

// RAG 参数
const settings = reactive({
  top_k: 3,
  chunk_size: 500,
  similarity_threshold: 0.3,
})

// 检索测试
const testQuery = ref('')
const searchResults = ref([])
const searched = ref(false)
const searching = ref(false)
const saving = ref(false)
const reindexing = ref(false)

// 加载数据
async function loadStatus() {
  try {
    const [healthRes, statusRes] = await Promise.all([
      getRagHealth(),
      getRagStatus(),
    ])
    // API 返回 {ollama: {status:"ok"}, chromadb: {status:"ok"}}
    health.ollama = healthRes.data.ollama?.status || 'unknown'
    health.chromadb = healthRes.data.chromadb?.status || 'unknown'
    Object.assign(indexStatus, statusRes.data)
  } catch (e) {
    logger.error('加载 RAG 状态失败:', e)
  }
}

// 保存配置
async function saveSettings() {
  saving.value = true
  try {
    await updateRagSettings(settings)
    ElMessage.success('RAG 配置已保存')
  } catch (e) {
    ElMessage.error('保存失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    saving.value = false
  }
}

// 全量重建索引
async function reindexAll() {
  reindexing.value = true
  try {
    const res = await triggerReindex()
    ElMessage.success(res.data.message || '索引重建已启动')
    // 轮询状态
    setTimeout(loadStatus, 3000)
  } catch (e) {
    ElMessage.error('重建失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    reindexing.value = false
  }
}

// 检索测试
async function runSearchTest() {
  if (!testQuery.value.trim()) return
  searching.value = true
  searched.value = false
  try {
    const res = await testRagSearch(testQuery.value)
    searchResults.value = res.data.results || []
    searched.value = true
  } catch (e) {
    ElMessage.error('检索测试失败: ' + (e.response?.data?.detail || e.message))
    searchResults.value = []
    searched.value = true
  } finally {
    searching.value = false
  }
}

onMounted(loadStatus)
</script>

<style scoped>
.rag-settings {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.status-row {
  margin-bottom: 0;
}

.status-card {
  height: 100%;
}

.status-item {
  display: flex;
  align-items: center;
  gap: 16px;
}

.status-info {
  flex: 1;
}

.status-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 4px;
}

.status-value {
  font-size: 20px;
  font-weight: 600;
}

.status-model {
  font-size: 12px;
  color: #c0c4cc;
  margin-top: 2px;
}

.text-success {
  color: #67c23a;
}

.text-danger {
  color: #f56c6c;
}

.section-card {
  margin-bottom: 0;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.settings-form {
  max-width: 600px;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.indexed-files {
  margin-top: 16px;
}

.indexed-files h4 {
  font-size: 14px;
  color: #606266;
  margin-bottom: 8px;
}

.file-tag {
  margin-right: 8px;
  margin-bottom: 8px;
}

.search-test {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.search-input {
  max-width: 500px;
}

.search-results {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.result-item {
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 12px 16px;
  background: #fafafa;
}

.result-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.result-score {
  margin-left: auto;
  font-size: 13px;
  color: #e6a23c;
  font-weight: 500;
}

.result-text {
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
