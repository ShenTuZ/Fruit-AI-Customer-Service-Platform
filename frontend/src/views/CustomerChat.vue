<template>
  <div class="chat-container">
    <!-- 顶部栏 -->
    <div class="chat-header">
      <div class="avatar">🍎</div>
      <div class="info">
        <h2>果果 - 水果客服</h2>
        <p>在线 · 有什么可以帮您？</p>
      </div>
      <button v-if="isAdmin" class="back-btn" @click="router.push('/admin')">
        ← 返回后台
      </button>
      <button class="clear-btn" @click="clearChat" v-if="messages.length > 0">
        🗑️ 清空对话
      </button>
    </div>

    <!-- 消息列表 -->
    <div class="chat-messages" ref="messagesRef">
      <!-- 欢迎 -->
      <div class="welcome-section" v-if="messages.length === 0">
        <div class="emoji">🍇🍊🍓</div>
        <h3>欢迎光临水果小店！</h3>
        <p>我是果果，您的专属水果顾问，有什么可以帮您的吗？</p>
      </div>

      <!-- 消息 -->
      <div
        v-for="(msg, i) in messages"
        :key="i"
        class="message"
        :class="msg.role"
      >
        <div class="msg-avatar">
          {{ msg.role === 'assistant' ? '🍎' : '👤' }}
        </div>
        <div class="msg-body">
          <!-- 时间戳 -->
          <div class="msg-time" :class="msg.role">{{ msg.time }}</div>
          <!-- AI 消息：Markdown 渲染 -->
          <div
            v-if="msg.role === 'assistant'"
            class="bubble markdown-body"
            v-html="renderMarkdown(msg.content)"
          ></div>
          <!-- 参考来源 -->
          <div v-if="msg.role === 'assistant' && msg.sources && msg.sources.length" class="sources">
            <span class="sources-label">📖 参考来源：</span>
            <el-tag
              v-for="(s, si) in msg.sources"
              :key="si"
              size="small"
              type="info"
              effect="plain"
              class="source-tag"
            >
              {{ s.source_file }} › {{ s.section_title }}
            </el-tag>
          </div>
          <!-- 用户消息：纯文本 -->
          <div v-else class="bubble">{{ msg.content }}</div>
          <!-- 推荐追问 -->
          <div v-if="msg.role === 'assistant' && msg.suggestions && msg.suggestions.length" class="suggestions">
            <button
              v-for="(s, si) in msg.suggestions"
              :key="si"
              class="suggestion-btn"
              @click="sendQuickQuestion(s)"
              :disabled="loading"
            >
              💡 {{ s }}
            </button>
          </div>
        </div>
      </div>

      <!-- 加载中（流式输出时显示光标） -->
      <div v-if="loading" class="message assistant">
        <div class="msg-avatar">🍎</div>
        <div class="msg-body">
          <div class="msg-time assistant">{{ currentTime }}</div>
          <div class="bubble markdown-body streaming">
            <span v-html="renderMarkdown(streamingContent)"></span>
            <span class="cursor">▊</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 推荐问题 -->
    <div class="quick-questions" v-if="messages.length === 0">
      <span class="title">💡 试试问这些问题：</span>
      <button
        v-for="q in quickQuestions"
        :key="q"
        class="quick-btn"
        @click="sendQuickQuestion(q)"
      >
        {{ q }}
      </button>
    </div>

    <!-- 输入框 -->
    <div class="chat-input">
      <input
        v-model="inputMessage"
        placeholder="输入您想了解的水果信息..."
        @keyup.enter="sendMessage"
        :disabled="loading"
      />
      <button
        class="send-btn"
        @click="sendMessage"
        :disabled="loading || !inputMessage.trim()"
      >
        发送
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick, computed } from 'vue'
import { useRouter } from 'vue-router'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import { sendMessageStream, clearSession } from '../api'
import { useUserStore } from '../stores/user'

const router = useRouter()
const userStore = useUserStore()
const isAdmin = computed(() => !!userStore.token)

const messages = ref([])
const inputMessage = ref('')
const loading = ref(false)
const streamingContent = ref('')
const messagesRef = ref(null)
const sessionId = ref('session_' + crypto.randomUUID())

const quickQuestions = [
  '你们有什么水果？',
  '烟台苹果多少钱？',
  '榴莲怎么挑选？',
  '水果怎么保鲜？',
  '配送范围是哪里？',
]

const currentTime = computed(() => formatTime(new Date()))

function formatTime(date) {
  const h = String(date.getHours()).padStart(2, '0')
  const m = String(date.getMinutes()).padStart(2, '0')
  return `${h}:${m}`
}

// Markdown 渲染配置
marked.setOptions({
  breaks: true,
  gfm: true,
})

function renderMarkdown(text) {
  if (!text) return ''
  return DOMPurify.sanitize(marked(text))
}

function scrollToBottom() {
  nextTick(() => {
    if (messagesRef.value) {
      messagesRef.value.scrollTop = messagesRef.value.scrollHeight
    }
  })
}

// 清空对话
async function clearChat() {
  try {
    await clearSession(sessionId.value)
  } catch (e) {
    // 忽略错误
  }
  messages.value = []
  sessionId.value = 'session_' + crypto.randomUUID()
}

// 生成推荐追问（基于对话上下文）
function generateSuggestions(userMessage, aiReply) {
  const suggestions = []
  const lowerMsg = userMessage.toLowerCase()
  const lowerReply = aiReply.toLowerCase()

  // 根据对话内容生成相关追问
  if (lowerReply.includes('苹果') || lowerMsg.includes('苹果')) {
    suggestions.push('苹果怎么保鲜？')
    suggestions.push('其他品种的苹果推荐？')
  }
  if (lowerReply.includes('榴莲') || lowerMsg.includes('榴莲')) {
    suggestions.push('榴莲怎么开？')
    suggestions.push('山竹和榴莲搭配怎么样？')
  }
  if (lowerReply.includes('价格') || lowerMsg.includes('多少钱')) {
    suggestions.push('有没有优惠活动？')
    suggestions.push('应季水果推荐？')
  }
  if (lowerReply.includes('保鲜') || lowerMsg.includes('保鲜') || lowerMsg.includes('保存')) {
    suggestions.push('哪些水果不能放冰箱？')
    suggestions.push('热带水果怎么保存？')
  }
  if (lowerReply.includes('配送') || lowerMsg.includes('配送') || lowerMsg.includes('送货')) {
    suggestions.push('可以预约配送时间吗？')
    suggestions.push('满多少免配送费？')
  }

  // 通用追问
  if (suggestions.length < 3) {
    suggestions.push('现在什么水果是应季的？')
  }
  if (suggestions.length < 3) {
    suggestions.push('送礼推荐什么水果？')
  }

  return suggestions.slice(0, 3)
}

async function sendMessage() {
  const text = inputMessage.value.trim()
  if (!text || loading.value) return

  messages.value.push({ role: 'user', content: text, time: formatTime(new Date()) })
  inputMessage.value = ''
  loading.value = true
  streamingContent.value = ''
  scrollToBottom()

  const userMsg = text
  let currentSources = []
  try {
    await sendMessageStream(
      text,
      sessionId.value,
      (chunk) => {
        streamingContent.value += chunk
        scrollToBottom()
      },
      (sources) => {
        currentSources = sources
      },
    )

    // 流式完成，将内容移到消息列表
    const suggestions = generateSuggestions(userMsg, streamingContent.value)
    messages.value.push({
      role: 'assistant',
      content: streamingContent.value,
      time: formatTime(new Date()),
      suggestions,
      sources: currentSources,
    })
  } catch (err) {
    messages.value.push({
      role: 'assistant',
      content: '抱歉，我暂时无法回答，请稍后再试 😅',
      time: formatTime(new Date()),
      suggestions: [],
    })
  } finally {
    loading.value = false
    streamingContent.value = ''
    scrollToBottom()
  }
}

function sendQuickQuestion(q) {
  inputMessage.value = q
  sendMessage()
}
</script>

<style scoped>
@import '../assets/css/chat.css';

/* 顶部栏返回按钮 */
.back-btn {
  background: rgba(255,255,255,0.2);
  border: 1px solid rgba(255,255,255,0.4);
  color: white;
  padding: 6px 14px;
  border-radius: 20px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
  margin-left: auto;
}

.back-btn:hover {
  background: rgba(255,255,255,0.35);
}

/* 顶部栏清空按钮 */
.clear-btn {
  margin-left: auto;
  background: rgba(255,255,255,0.2);
  border: 1px solid rgba(255,255,255,0.4);
  color: white;
  padding: 6px 14px;
  border-radius: 20px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
}

.clear-btn:hover {
  background: rgba(255,255,255,0.35);
}

/* 消息体布局 */
.msg-body {
  display: flex;
  flex-direction: column;
  max-width: 100%;
}

/* 时间戳 */
.msg-time {
  font-size: 11px;
  color: #c0c4cc;
  margin-bottom: 4px;
  padding: 0 4px;
}

.msg-time.user {
  text-align: right;
}

.msg-time.assistant {
  text-align: left;
}

/* 推荐追问 */
.suggestions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}

.suggestion-btn {
  padding: 6px 12px;
  border: 1px solid #e4e7ed;
  border-radius: 16px;
  background: #f9fafb;
  color: #606266;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.suggestion-btn:hover:not(:disabled) {
  border-color: #67c23a;
  color: #67c23a;
  background: #f0f9eb;
}

.suggestion-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Markdown 渲染样式 */
.bubble.markdown-body :deep(h1),
.bubble.markdown-body :deep(h2),
.bubble.markdown-body :deep(h3) {
  margin: 8px 0 4px;
  font-size: 15px;
  font-weight: 700;
  color: #303133;
}

.bubble.markdown-body :deep(p) {
  margin: 4px 0;
  line-height: 1.7;
}

.bubble.markdown-body :deep(ul),
.bubble.markdown-body :deep(ol) {
  margin: 4px 0;
  padding-left: 18px;
}

.bubble.markdown-body :deep(li) {
  margin: 2px 0;
  line-height: 1.6;
}

.bubble.markdown-body :deep(strong) {
  color: #409eff;
  font-weight: 600;
}

.bubble.markdown-body :deep(code) {
  background: #f0f2f5;
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 13px;
  color: #e6a23c;
}

.bubble.markdown-body :deep(pre) {
  background: #f0f2f5;
  padding: 10px;
  border-radius: 8px;
  overflow-x: auto;
  margin: 6px 0;
}

.bubble.markdown-body :deep(pre code) {
  background: none;
  padding: 0;
  color: #303133;
}

.bubble.markdown-body :deep(table) {
  border-collapse: collapse;
  margin: 8px 0;
  width: 100%;
  font-size: 13px;
}

.bubble.markdown-body :deep(th),
.bubble.markdown-body :deep(td) {
  border: 1px solid #ebeef5;
  padding: 6px 10px;
  text-align: left;
}

.bubble.markdown-body :deep(th) {
  background: #f5f7fa;
  font-weight: 600;
}

.bubble.markdown-body :deep(blockquote) {
  border-left: 3px solid #67c23a;
  padding-left: 12px;
  margin: 6px 0;
  color: #606266;
}

.bubble.markdown-body :deep(hr) {
  border: none;
  border-top: 1px solid #ebeef5;
  margin: 8px 0;
}

/* 参考来源 */
.sources {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 8px;
  padding: 0 4px;
}

.sources-label {
  font-size: 12px;
  color: #909399;
}

.source-tag {
  font-size: 11px;
}

/* 流式输出光标 */
.cursor {
  display: inline-block;
  animation: blink 0.8s infinite;
  color: #67c23a;
  font-weight: bold;
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0; }
}
</style>
