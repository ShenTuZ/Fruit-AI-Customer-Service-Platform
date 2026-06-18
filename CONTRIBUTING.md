# 🤝 贡献指南

感谢你对 **果果 AI 水果客服智能体** 项目的关注！我们欢迎各种形式的贡献。

## 📋 目录

- [如何贡献](#如何贡献)
- [开发环境](#开发环境)
- [代码规范](#代码规范)
- [提交规范](#提交规范)
- [Pull Request 流程](#pull-request-流程)
- [报告 Bug](#报告-bug)
- [功能建议](#功能建议)

## 如何贡献

### 贡献方式

- 🐛 **报告 Bug** - 提交 Issue 描述问题
- ✨ **功能建议** - 提出新功能想法
- 📝 **完善文档** - 修正错误、补充说明
- 🛠️ **代码贡献** - 修复 Bug、实现新功能
- 🌐 **翻译** - 帮助翻译文档

### 行为准则

- 尊重每一位参与者
- 接受建设性批评
- 专注于对社区最有利的事情
- 对他人表示同理心

## 开发环境

### 前置条件

- Python 3.10+
- Node.js 18+
- Git
- Ollama (可选，用于 RAG)

### 搭建开发环境

```bash
# 1. Fork 并克隆仓库
git clone https://github.com/你的用户名/Fruit-AI-Customer-Service-Platform.git
cd Fruit-AI-Customer-Service-Platform

# 2. 后端设置
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env 填入配置

# 3. 前端设置
cd ../frontend
npm install

# 4. 启动开发服务器
# 终端 1: 后端
cd backend && python app.py

# 终端 2: 前端
cd frontend && npm run dev
```

## 代码规范

### Python (后端)

- 遵循 [PEP 8](https://peps.python.org/pep-0008/) 规范
- 使用类型注解
- 编写文档字符串
- 使用 `logging` 而非 `print`

```python
# ✅ 好的示例
async def get_user(user_id: str) -> dict | None:
    """
    获取用户信息

    Args:
        user_id: 用户 ID

    Returns:
        用户信息字典，不存在则返回 None
    """
    logger.info("获取用户: %s", user_id)
    # ...
```

### JavaScript/Vue (前端)

- 遵循 [Vue Style Guide](https://vuejs.org/style-guide/)
- 使用 Composition API
- 组件名使用 PascalCase
- 使用 ESLint 格式化

```vue
<!-- ✅ 好的示例 -->
<script setup>
import { ref, onMounted } from 'vue'
import { logger } from '../utils/logger'

const data = ref(null)

onMounted(async () => {
  try {
    const res = await fetchData()
    data.value = res.data
  } catch (err) {
    logger.error('加载数据失败:', err)
  }
})
</script>
```

### 命名规范

| 类型 | 规范 | 示例 |
|------|------|------|
| Python 函数 | snake_case | `get_user_info` |
| Python 类 | PascalCase | `UserService` |
| JS 函数 | camelCase | `getUserInfo` |
| Vue 组件 | PascalCase | `CustomerChat.vue` |
| 常量 | UPPER_SNAKE_CASE | `MAX_RETRY_COUNT` |
| 文件名 | kebab-case | `user-service.py` |

## 提交规范

使用 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

```
<type>(<scope>): <subject>

[optional body]

[optional footer]
```

### Type 类型

| Type | 说明 |
|------|------|
| `feat` | 新功能 |
| `fix` | Bug 修复 |
| `docs` | 文档更新 |
| `style` | 代码格式 (不影响逻辑) |
| `refactor` | 重构 (非新功能、非修复) |
| `perf` | 性能优化 |
| `test` | 测试相关 |
| `chore` | 构建、工具、依赖更新 |
| `ci` | CI/CD 相关 |
| `revert` | 回滚 |

### 示例

```bash
# 新功能
git commit -m "feat(rag): add ChromaDB vector store"

# Bug 修复
git commit -m "fix(auth): prevent JWT token expiration bypass"

# 文档
git commit -m "docs: update API documentation"

# 重构
git commit -m "refactor(chat): extract SSE logic to separate module"

# 带详细说明
git commit -m "feat(rag): add incremental indexing

- Implement file hash comparison
- Skip reindex if content unchanged
- Add database metadata tracking

Closes #123"
```

## Pull Request 流程

### 1. 准备工作

```bash
# 确保基于最新的 main 分支
git checkout main
git pull origin main

# 创建特性分支
git checkout -b feature/your-feature-name
```

### 2. 开发与测试

```bash
# 进行开发...

# 运行测试 (如果有)
python -m pytest

# 检查代码风格
flake8 backend/
```

### 3. 提交代码

```bash
git add .
git commit -m "feat: your feature description"

# 推送到远程
git push origin feature/your-feature-name
```

### 4. 创建 Pull Request

1. 访问 GitHub 仓库页面
2. 点击 "New Pull Request"
3. 填写 PR 模板：
   - **标题**: 简洁描述改动
   - **描述**: 详细说明改动内容和原因
   - **关联 Issue**: 使用 `Closes #123` 关联
4. 等待 Code Review
5. 根据反馈修改代码
6. 合并到 main 分支

### PR 检查清单

- [ ] 代码符合项目规范
- [ ] 已添加必要的注释
- [ ] 已更新相关文档
- [ ] 不会引入安全风险
- [ ] 不会破坏现有功能

## 报告 Bug

使用 [Issue Tracker](https://github.com/ShenTuZ/Fruit-AI-Customer-Service-Platform/issues) 报告 Bug。

### Bug 报告模板

```markdown
## Bug 描述

简洁清晰地描述 Bug。

## 复现步骤

1. 进入 '...'
2. 点击 '...'
3. 滚动到 '...'
4. 看到错误

## 期望行为

描述你期望发生的事情。

## 实际行为

描述实际发生的事情。

## 环境信息

- OS: [e.g., Windows 11]
- Browser: [e.g., Chrome 120]
- Python: [e.g., 3.11]
- Node: [e.g., 18.17]

## 日志/截图

如果适用，添加日志或截图帮助解释问题。
```

## 功能建议

### 建议模板

```markdown
## 功能描述

简洁清晰地描述你想要的功能。

## 使用场景

解释这个功能解决什么问题。

## 建议方案

描述你希望的实现方式。

## 替代方案

描述你考虑过的其他方案。

## 附录

任何其他信息、截图或参考。
```

## 📞 联系方式

- 提交 [Issue](https://github.com/ShenTuZ/Fruit-AI-Customer-Service-Platform/issues)
- 发起 [Discussion](https://github.com/ShenTuZ/Fruit-AI-Customer-Service-Platform/discussions)

---

感谢你的贡献！🎉
