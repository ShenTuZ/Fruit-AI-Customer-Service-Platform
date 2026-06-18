<template>
  <div class="knowledge-manage">
    <!-- 顶部操作栏 -->
    <el-card class="action-bar">
      <el-row justify="space-between" align="middle">
        <el-col>
          <h3 style="margin:0;">📚 知识库管理</h3>
          <p style="margin:4px 0 0;color:#909399;font-size:13px;">
            管理水果产品知识库，支持增删改查
          </p>
        </el-col>
        <el-col :span="4" style="text-align:right;">
          <el-button type="primary" @click="showAddDialog">
            <el-icon><Plus /></el-icon> 新增章节
          </el-button>
        </el-col>
      </el-row>
    </el-card>

    <!-- 章节列表 -->
    <el-card v-for="item in sections" :key="item.section" class="section-card">
      <template #header>
        <div class="section-header">
          <div>
            <span class="section-icon">📁</span>
            <strong>{{ item.section }}</strong>
            <el-tag size="small" style="margin-left:8px;">
              {{ item.fruit_count }} 个品种
            </el-tag>
          </div>
          <div class="section-actions">
            <el-button size="small" type="success" @click="reindexSection(item.section)" :loading="reindexingSection === item.section">
              <el-icon><Refresh /></el-icon> 重建索引
            </el-button>
            <el-button size="small" type="primary" @click="editSection(item)">
              <el-icon><Edit /></el-icon> 编辑
            </el-button>
            <el-button size="small" type="danger" @click="deleteSection(item.section)">
              <el-icon><Delete /></el-icon> 删除
            </el-button>
          </div>
        </div>
      </template>
      <div class="section-preview">{{ item.preview }}</div>
    </el-card>

    <!-- 空状态 -->
    <el-empty v-if="sections.length === 0" description="暂无知识库数据" />

    <!-- 编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑章节' : '新增章节'"
      width="700px"
      :close-on-click-modal="false"
    >
      <el-form :model="editForm" label-width="80px">
        <el-form-item label="章节名称" v-if="!isEdit">
          <el-input v-model="editForm.section" placeholder="例如：苹果类" />
        </el-form-item>
        <el-form-item label="章节内容">
          <el-input
            v-model="editForm.content"
            type="textarea"
            :rows="15"
            placeholder="输入 Markdown 格式的知识库内容..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveSection">
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getKnowledgeList,
  getKnowledgeDetail,
  updateKnowledge,
  addKnowledge,
  deleteKnowledge,
  triggerReindexSection,
} from '../api'

const sections = ref([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const saving = ref(false)
const reindexingSection = ref(null)

const editForm = ref({
  section: '',
  content: '',
})

onMounted(loadSections)

async function loadSections() {
  try {
    const res = await getKnowledgeList()
    sections.value = res.data.sections
  } catch (err) {
    ElMessage.error('加载知识库失败')
  }
}

function showAddDialog() {
  isEdit.value = false
  editForm.value = { section: '', content: '' }
  dialogVisible.value = true
}

async function editSection(item) {
  isEdit.value = true
  try {
    const res = await getKnowledgeDetail(item.section)
    editForm.value = {
      section: item.section,
      content: res.data.content,
    }
    dialogVisible.value = true
  } catch (err) {
    ElMessage.error('获取详情失败')
  }
}

async function saveSection() {
  if (!editForm.value.content.trim()) {
    ElMessage.warning('请输入内容')
    return
  }
  saving.value = true
  try {
    if (isEdit.value) {
      await updateKnowledge(editForm.value.section, editForm.value.content)
      ElMessage.success('更新成功')
    } else {
      if (!editForm.value.section.trim()) {
        ElMessage.warning('请输入章节名称')
        return
      }
      await addKnowledge(editForm.value.section, editForm.value.content)
      ElMessage.success('添加成功')
    }
    dialogVisible.value = false
    loadSections()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

async function deleteSection(section) {
  try {
    await ElMessageBox.confirm(
      `确定删除章节「${section}」吗？此操作不可恢复。`,
      '确认删除',
      { type: 'warning' }
    )
    await deleteKnowledge(section)
    ElMessage.success('删除成功')
    loadSections()
  } catch (err) {
    if (err !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

async function reindexSection(section) {
  reindexingSection.value = section
  try {
    const res = await triggerReindexSection(section)
    ElMessage.success(`「${section}」索引重建完成`)
  } catch (err) {
    ElMessage.error('重建索引失败: ' + (err.response?.data?.detail || err.message))
  } finally {
    reindexingSection.value = null
  }
}
</script>

<style scoped>
.knowledge-manage {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.section-card .section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.section-icon {
  margin-right: 8px;
}

.section-actions {
  display: flex;
  gap: 8px;
}

.section-preview {
  color: #606266;
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
  max-height: 120px;
  overflow-y: auto;
}
</style>
