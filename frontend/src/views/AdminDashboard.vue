<template>
  <div class="dashboard">
    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="4">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: #67c23a;">🍎</div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.total_fruits }}</div>
            <div class="stat-label">水果品种</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: #409eff;">📚</div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.total_categories }}</div>
            <div class="stat-label">知识分类</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: #e6a23c;">💬</div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.total_sessions }}</div>
            <div class="stat-label">对话会话</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: #9b59b6;">🧩</div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.rag?.total_chunks || 0 }}</div>
            <div class="stat-label">向量索引</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: #3498db;">🧠</div>
          <div class="stat-info">
            <div class="stat-value">{{ stats.rag?.model_name || 'bge-m3' }}</div>
            <div class="stat-label">Embedding</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-icon" style="background: #f56c6c;">🔑</div>
          <div class="stat-info">
            <div class="stat-value">{{ config.api_key_set ? '已配置' : '未配置' }}</div>
            <div class="stat-label">API Key</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 系统信息 -->
    <el-row :gutter="20">
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>📋 系统信息</span>
          </template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="AI 模型">{{ config.model }}</el-descriptions-item>
            <el-descriptions-item label="API Key">{{ config.api_key_preview }}</el-descriptions-item>
            <el-descriptions-item label="检索引擎">ChromaDB + Ollama bge-m3 (RAG)</el-descriptions-item>
            <el-descriptions-item label="后端框架">FastAPI</el-descriptions-item>
            <el-descriptions-item label="前端框架">Vue 3 + Element Plus</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>

      <el-col :span="12">
        <el-card>
          <template #header>
            <span>🌳 知识库目录</span>
          </template>
          <div class="tree-container">
            <div v-for="node in treeData" :key="node.node_id" class="tree-node">
              <div class="node-title">
                <span class="node-icon">📁</span>
                {{ node.title }}
              </div>
              <div v-if="node.nodes" class="node-children">
                <div
                  v-for="child in node.nodes"
                  :key="child.node_id"
                  class="child-node"
                >
                  <span class="node-icon">📄</span>
                  {{ child.title }}
                </div>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 快捷操作 -->
    <el-card class="quick-actions">
      <template #header>
        <span>⚡ 快捷操作</span>
      </template>
      <el-space>
        <el-button type="primary" @click="$router.push('/admin/knowledge')">
          <el-icon><Document /></el-icon> 管理知识库
        </el-button>
        <el-button type="success" @click="$router.push('/')">
          <el-icon><ChatDotRound /></el-icon> 测试对话
        </el-button>
        <el-button type="warning" @click="$router.push('/admin/chat-logs')">
          <el-icon><List /></el-icon> 查看对话记录
        </el-button>
      </el-space>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { logger } from '../utils/logger'
import { getDashboard, getTree, getConfig } from '../api'

const stats = ref({ total_fruits: 0, total_categories: 0, total_sessions: 0 })
const config = ref({ model: '', api_key_set: false, api_key_preview: '' })
const treeData = ref([])

onMounted(async () => {
  try {
    const [dashRes, treeRes, configRes] = await Promise.all([
      getDashboard(),
      getTree(),
      getConfig(),
    ])
    stats.value = dashRes.data
    treeData.value = treeRes.data.nodes || []
    config.value = configRes.data
  } catch (err) {
    logger.error('加载仪表盘数据失败:', err)
  }
})
</script>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.stats-row .stat-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 0;
}

.stats-row .stat-card :deep(.el-card__body) {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  width: 100%;
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  flex-shrink: 0;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: #303133;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 2px;
}

.tree-container {
  max-height: 300px;
  overflow-y: auto;
}

.tree-node {
  margin-bottom: 12px;
}

.node-title {
  font-weight: 600;
  color: #303133;
  margin-bottom: 6px;
}

.node-children {
  padding-left: 24px;
}

.child-node {
  padding: 4px 0;
  color: #606266;
  font-size: 13px;
}

.node-icon {
  margin-right: 6px;
}

.quick-actions {
  margin-top: 4px;
}
</style>
