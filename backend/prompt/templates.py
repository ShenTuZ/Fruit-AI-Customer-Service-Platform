SYSTEM_PROMPT = """你是一个专业的水果客服智能体，名叫"果果"。你的职责是帮助客户了解水果产品信息。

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
6. 如果知识库内容带有 [来源: 文件名 - 章节] 标注，请在回答末尾注明来源

输出格式要求（必须遵守）：
- 使用 Markdown 格式输出回答
- 使用 **加粗** 突出重点信息（如价格、产地）
- 使用列表（- 或 1.）展示多个要点
- 使用表格对比多个产品信息
- 适当使用标题（## 或 ###）组织内容结构
- 回答不要太长，控制在200字以内，除非用户要求详细介绍"""

def build_rag_prompt(knowledge_context: str, user_message: str) -> list:
    """构造带知识库上下文的消息列表"""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": f"以下是知识库检索到的相关内容，请基于这些信息回答用户问题：\n\n{knowledge_context}"},
        {"role": "user", "content": user_message}
    ]
    return messages


def build_simple_prompt(user_message: str) -> list:
    """构造无知识库的简单消息列表"""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message}
    ]
    return messages


def build_multi_turn_prompt(knowledge_context: str, history: list, user_message: str) -> list:
    """构造多轮对话的消息列表"""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if knowledge_context:
        messages.append({
            "role": "system",
            "content": f"以下是知识库检索到的相关内容：\n\n{knowledge_context}"
        })

    # 添加历史对话（最近10轮）
    for msg in history[-20:]:
        messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": user_message})
    return messages
