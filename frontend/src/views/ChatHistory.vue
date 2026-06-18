<template>
  <div class="chat-history">
    <el-card>
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <div>
            <h3 style="margin:0;">💬 对话记录</h3>
            <p style="margin:4px 0 0;color:#909399;font-size:13px;">
              查看所有客户与AI客服的对话记录
            </p>
          </div>
          <el-button @click="loadLogs">
            <el-icon><Refresh /></el-icon> 刷新
          </el-button>
        </div>
      </template>

      <el-empty v-if="logs.length === 0" description="暂无对话记录">
        <el-button type="primary" @click="$router.push('/')">
          去测试对话
        </el-button>
      </el-empty>

      <el-collapse v-else>
        <el-collapse-item
          v-for="(log, i) in logs"
          :key="i"
          :name="i"
        >
          <template #title>
            <div style="display:flex;gap:12px;align-items:center;">
              <el-tag size="small">{{ log.session_id }}</el-tag>
              <span style="color:#909399;font-size:13px;">
                {{ log.message_count }} 条消息
              </span>
            </div>
          </template>

          <div class="log-messages">
            <div
              v-for="(msg, j) in log.messages"
              :key="j"
              class="log-message"
              :class="msg.role"
            >
              <span class="role-tag">{{ msg.role === 'user' ? '用户' : 'AI' }}</span>
              <span class="msg-content">{{ msg.content }}</span>
            </div>
          </div>
        </el-collapse-item>
      </el-collapse>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { logger } from '../utils/logger'
import { getChatLogs } from '../api'

const logs = ref([])

onMounted(loadLogs)

async function loadLogs() {
  try {
    const res = await getChatLogs()
    logs.value = res.data.logs
  } catch (err) {
    logger.error('加载对话记录失败:', err)
  }
}
</script>

<style scoped>
.log-messages {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 8px 0;
}

.log-message {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 13px;
}

.log-message.user {
  background: #ecf5ff;
}

.log-message.assistant {
  background: #f0f9eb;
}

.role-tag {
  flex-shrink: 0;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 600;
}

.log-message.user .role-tag {
  background: #409eff;
  color: white;
}

.log-message.assistant .role-tag {
  background: #67c23a;
  color: white;
}

.msg-content {
  line-height: 1.6;
  white-space: pre-wrap;
}
</style>
