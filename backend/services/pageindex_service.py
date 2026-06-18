"""
知识库检索服务

支持两种检索模式：
1. RAG 向量检索（优先）：通过 Ollama bge-m3 + ChromaDB 进行语义检索
2. 关键词匹配（降级）：当向量检索不可用时，回退到关键词映射

工作流程：
- 用户提问 → 尝试 RAG 检索 → 成功则返回带来源标注的上下文
- RAG 不可用 → 降级到关键词匹配 → 返回匹配的知识库内容
"""

import os
import logging
from config import PAGEINDEX_WORKSPACE, KNOWLEDGE_BASE_DIR, RAG_TOP_K, RAG_SIMILARITY_THRESHOLD

logger = logging.getLogger(__name__)


# 模拟 PageIndex 树结构（演示用，实际部署时使用真实 PageIndex SDK）
# 这里手动构建树结构来演示 PageIndex 的工作原理

def _build_demo_tree_index():
    """为演示环境构建树结构索引（模拟 PageIndex 的树构建过程）"""
    tree = {
        "title": "水果知识库",
        "node_id": "0001",
        "summary": "包含所有水果产品信息、保鲜指南和常见问题",
        "nodes": [
            {
                "title": "苹果类",
                "node_id": "0002",
                "summary": "苹果产品信息，包括烟台苹果、陕西苹果、新疆阿克苏苹果等",
                "nodes": [
                    {"title": "烟台红富士苹果", "node_id": "0003", "summary": "山东烟台产红富士，口感脆甜多汁，适合鲜食"},
                    {"title": "陕西洛川苹果", "node_id": "0004", "summary": "陕西洛川产苹果，果肉细腻，酸甜适中"},
                    {"title": "新疆阿克苏苹果", "node_id": "0005", "summary": "新疆阿克苏冰糖心苹果，甜度极高"},
                ]
            },
            {
                "title": "柑橘类",
                "node_id": "0006",
                "summary": "柑橘类产品，包括脐橙、砂糖橘、沃柑等",
                "nodes": [
                    {"title": "赣南脐橙", "node_id": "0007", "summary": "江西赣州产脐橙，汁多味甜，维C丰富"},
                    {"title": "广西砂糖橘", "node_id": "0008", "summary": "广西产砂糖橘，皮薄易剥，甜如砂糖"},
                    {"title": "广西沃柑", "node_id": "0009", "summary": "晚熟杂柑品种，肉质细嫩，风味浓郁"},
                ]
            },
            {
                "title": "热带水果",
                "node_id": "0010",
                "summary": "热带水果产品，包括榴莲、芒果、山竹等",
                "nodes": [
                    {"title": "泰国金枕榴莲", "node_id": "0011", "summary": "泰国进口金枕榴莲，果肉金黄，香甜绵密"},
                    {"title": "海南芒果", "node_id": "0012", "summary": "海南产芒果，品种多样，香甜可口"},
                    {"title": "泰国山竹", "node_id": "0013", "summary": "泰国进口山竹，果肉洁白，清甜多汁"},
                ]
            },
            {
                "title": "浆果类",
                "node_id": "0014",
                "summary": "浆果类产品，包括草莓、蓝莓、车厘子等",
                "nodes": [
                    {"title": "丹东草莓", "node_id": "0015", "summary": "辽宁丹东产草莓，个大味甜，香气浓郁"},
                    {"title": "云南蓝莓", "node_id": "0016", "summary": "云南高原产蓝莓，花青素含量高"},
                    {"title": "智利车厘子", "node_id": "0017", "summary": "智利进口车厘子，个大核小，甜度高"},
                ]
            },
            {
                "title": "瓜类水果",
                "node_id": "0018",
                "summary": "瓜类产品，包括西瓜、哈密瓜等",
                "nodes": [
                    {"title": "宁夏硒砂瓜", "node_id": "0019", "summary": "宁夏中卫产硒砂瓜，沙甜多汁，富含硒元素"},
                    {"title": "新疆哈密瓜", "node_id": "0020", "summary": "新疆产哈密瓜，香甜脆爽，口感极佳"},
                ]
            },
            {
                "title": "水果保鲜指南",
                "node_id": "0021",
                "summary": "各类水果的保鲜方法和储存建议",
                "nodes": [
                    {"title": "常温保鲜水果", "node_id": "0022", "summary": "适合常温保存的水果及方法"},
                    {"title": "冷藏保鲜水果", "node_id": "0023", "summary": "适合冷藏保存的水果及方法"},
                ]
            },
            {
                "title": "常见问题FAQ",
                "node_id": "0024",
                "summary": "客户常见问题解答",
                "nodes": [
                    {"title": "配送相关", "node_id": "0025", "summary": "配送范围、时效、费用等问题"},
                    {"title": "售后相关", "node_id": "0026", "summary": "退换货、理赔等售后问题"},
                    {"title": "挑选技巧", "node_id": "0027", "summary": "如何挑选新鲜优质水果"},
                ]
            }
        ]
    }
    return tree


# 知识库内容映射（模拟 PageIndex 的页面内容检索）
# 初始值为硬编码的演示数据，启动时会从 knowledge_base/*.md 文件加载/合并
_HARDCODED_CONTENT = {
    "苹果类": """## 苹果类产品

### 烟台红富士苹果
- 产地：山东烟台
- 价格：12.8元/斤
- 口感：脆甜多汁，果香浓郁
- 特点：果皮薄，果肉细腻，甜度14-16度
- 上市季节：9月-次年3月
- 适合人群：老少皆宜，特别适合儿童和老人

### 陕西洛川苹果
- 产地：陕西延安洛川
- 价格：9.8元/斤
- 口感：酸甜适中，果肉细腻
- 特点：色泽鲜艳，果形端正，含糖量高
- 上市季节：10月-次年4月
- 适合人群：喜欢酸甜口感的消费者

### 新疆阿克苏苹果
- 产地：新疆阿克苏
- 价格：15.8元/斤
- 口感：甜度极高，有明显冰糖心
- 特点：果核透明，甜度18-20度，被称为"冰糖心苹果"
- 上市季节：10月-次年2月
- 适合人群：喜欢吃甜苹果的消费者""",

    "柑橘类": """## 柑橘类产品

### 赣南脐橙
- 产地：江西赣州
- 价格：8.8元/斤
- 口感：汁多味甜，果肉饱满
- 特点：维C含量高，果皮易剥，无核
- 上市季节：11月-次年3月
- 营养价值：富含维生素C，每100g含维C约50mg

### 广西砂糖橘
- 产地：广西桂林、南宁
- 价格：6.8元/斤
- 口感：甜如砂糖，皮薄易剥
- 特点：果形小巧，果皮橙红，果肉化渣
- 上市季节：12月-次年2月
- 适合人群：儿童特别喜爱，老人也方便食用

### 广西沃柑
- 产地：广西南宁
- 价格：10.8元/斤
- 口感：肉质细嫩，风味浓郁，高糖低酸
- 特点：晚熟杂柑，果实饱满，汁水丰富
- 上市季节：1月-5月
- 优势：填补春季柑橘市场空白""",

    "热带水果": """## 热带水果产品

### 泰国金枕榴莲
- 产地：泰国
- 价格：39.8元/斤（整果约120-180元/个）
- 口感：果肉金黄，香甜绵密
- 特点：果肉厚实，核小肉多，气味浓郁
- 挑选方法：按压有弹性，闻底部有香味，摇晃有轻微晃动
- 保鲜方法：未开可常温放置3-5天，开后冷藏保存2天内食用
- 最佳食用期：5月-8月

### 海南芒果
- 产地：海南三亚、乐东
- 价格：12.8元/斤
- 品种：贵妃芒、金煌芒、台农芒
- 口感：香甜多汁，纤维少
- 挑选方法：果皮金黄有光泽，轻微软弹，果香浓郁
- 上市季节：3月-9月

### 泰国山竹
- 产地：泰国
- 价格：25.8元/斤
- 口感：果肉洁白，清甜多汁
- 特点：被称为"水果皇后"，与榴莲是最佳搭配
- 挑选方法：果壳微软有弹性，底部蒂瓣数多（瓣数=果肉瓣数）
- 保鲜方法：冷藏保存，5-7天内食用""",

    "浆果类": """## 浆果类产品

### 丹东草莓
- 产地：辽宁丹东
- 价格：28.8元/斤
- 品种：99草莓（红颜）
- 口感：个大味甜，香气浓郁，果肉多汁
- 特点：果实饱满，色泽鲜红，甜度12-15度
- 挑选方法：颜色均匀鲜红，表面有光泽，无白尖
- 保鲜方法：冷藏保存，2-3天内食用最佳
- 上市季节：12月-次年5月

### 云南蓝莓
- 产地：云南曲靖、昆明
- 价格：35.8元/盒（125g）
- 口感：酸甜适口，果粉完整
- 特点：花青素含量高，护眼佳品
- 挑选方法：果粉完整（白色霜层），果实饱满紧实
- 保鲜方法：冷藏保存，不要清洗，食用前再洗
- 上市季节：4月-10月

### 智利车厘子
- 产地：智利
- 价格：59.8元/斤
- 品种：桑提娜、拉宾斯、宾库
- 口感：个大核小，甜度高，果肉紧实
- 规格：J(26mm)、JJ(28mm)、JJJ(30mm)、JJJJ(32mm+)
- 挑选方法：果梗翠绿，果实饱满有光泽，无凹陷
- 保鲜方法：冷藏保存，一周内食用
- 上市季节：11月-次年2月（智利夏季）""",

    "瓜类水果": """## 瓜类产品

### 宁夏硒砂瓜
- 产地：宁夏中卫
- 价格：2.8元/斤
- 口感：沙甜多汁，口感细腻
- 特点：个大（8-15斤），富含硒元素，皮厚耐运输
- 挑选方法：拍打听声音，清脆声为好瓜；看底部，黄色圆点为熟瓜
- 保鲜方法：未切常温保存，切开后冷藏保存
- 上市季节：7月-10月

### 新疆哈密瓜
- 产地：新疆吐鲁番、哈密
- 价格：6.8元/斤
- 口感：香甜脆爽，蜜香浓郁
- 特点：含糖量高（15-18度），果肉橙黄
- 挑选方法：闻底部有香味，按压微软，表面纹路清晰
- 保鲜方法：未切常温保存，切开后冷藏保存
- 上市季节：6月-10月""",

    "水果保鲜指南": """## 水果保鲜指南

### 常温保鲜水果
以下水果适合常温保存：
- 香蕉：悬挂保存，避免挤压，10°C以下会发黑
- 芒果：未熟常温催熟，熟后可冷藏
- 木瓜：未熟常温放置，熟后冷藏
- 牛油果：未熟常温催熟，熟后冷藏可延长3-5天
- 榴莲：未开常温3-5天，开后必须冷藏

### 冷藏保鲜水果
以下水果建议冷藏保存（2-8°C）：
- 苹果：保鲜袋装好冷藏，可保存1-2个月
- 葡萄：不要清洗，保鲜袋冷藏，1周内食用
- 草莓：不要去蒂，保鲜盒冷藏，2-3天内食用
- 蓝莓：不要清洗，原盒冷藏，1周内食用
- 车厘子：保鲜袋冷藏，1周内食用
- 柑橘类：保鲜袋冷藏，2-4周

### 保鲜小贴士
1. 香蕉会释放乙烯，加速其他水果成熟，建议单独存放
2. 水果不要与蔬菜混放
3. 冷藏前不要清洗，食用前再洗
4. 保鲜袋留少量透气孔
5. 定期检查，及时取出变质水果""",

    "常见问题FAQ": """## 常见问题

### 配送相关
**Q: 你们配送范围是哪里？**
A: 目前支持同城配送，覆盖主城区及周边30公里范围。

**Q: 配送时效是多久？**
A: 下单后2小时内送达（9:00-21:00），可预约配送时间。

**Q: 配送费用是多少？**
A: 满59元免配送费，不满59元收取6元配送费。

**Q: 可以指定配送时间吗？**
A: 可以下单时选择期望配送时段（上午/下午/晚上）。

### 售后相关
**Q: 收到坏果怎么办？**
A: 收到后2小时内拍照联系客服，核实后全额退款或补发。

**Q: 可以退换货吗？**
A: 生鲜水果一经签收不支持无理由退货。质量问题请在签收后2小时内联系客服处理。

**Q: 缺斤少两怎么处理？**
A: 我们承诺误差不超过5%，如超出范围请联系客服补偿差价。

### 挑选技巧
**Q: 怎么挑选新鲜水果？**
A: 通用技巧——看色泽（鲜艳有光泽）、闻香气（自然果香）、摸手感（微软有弹性）、看果梗（翠绿新鲜）。

**Q: 怎么判断水果是否催熟？**
A: 自然成熟的水果色泽均匀，果香浓郁；催熟水果可能颜色不均，香味较淡。我们承诺所有水果均为自然成熟。

**Q: 买回来的水果怎么快速催熟？**
A: 将水果与香蕉或苹果放在同一个保鲜袋中，常温放置1-2天即可加速催熟。"""
}


def _load_knowledge_from_files() -> dict:
    """从 knowledge_base/*.md 文件加载知识库内容，与硬编码数据合并"""
    content = dict(_HARDCODED_CONTENT)
    if os.path.isdir(KNOWLEDGE_BASE_DIR):
        for filename in os.listdir(KNOWLEDGE_BASE_DIR):
            if filename.endswith(".md"):
                section = filename[:-3]  # 去掉 .md 后缀
                filepath = os.path.join(KNOWLEDGE_BASE_DIR, filename)
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        file_content = f.read().strip()
                    if file_content:
                        content[section] = file_content
                except Exception:
                    pass  # 读取失败则跳过
    return content


# 启动时从文件加载知识库
KNOWLEDGE_CONTENT = _load_knowledge_from_files()


# 初始化树结构索引
_tree_index = None

def get_tree_index() -> dict:
    """获取树结构索引（懒加载）"""
    global _tree_index
    if _tree_index is None:
        _tree_index = _build_demo_tree_index()
    return _tree_index


def retrieve_knowledge(query: str) -> str:
    """
    检索知识库（模拟 PageIndex 的推理检索过程）

    工作原理：
    1. PageIndex 构建了文档的树结构索引（类似目录）
    2. 用户提问时，LLM 推理遍历树结构
    3. 找到最相关的节点，返回该节点的内容

    在演示版本中，我们用关键词匹配来模拟这个过程。
    实际部署时，这里会调用 PageIndex SDK 进行真正的推理检索。
    """
    query_lower = query.lower()
    results = []

    # 关键词到知识库章节的映射（模拟 PageIndex 的树搜索）
    keyword_mapping = {
        "苹果": ["苹果类"],
        "烟台": ["苹果类"],
        "红富士": ["苹果类"],
        "阿克苏": ["苹果类"],
        "洛川": ["苹果类"],
        "柑橘": ["柑橘类"],
        "橘": ["柑橘类"],
        "橙": ["柑橘类"],
        "脐橙": ["柑橘类"],
        "砂糖橘": ["柑橘类"],
        "沃柑": ["柑橘类"],
        "榴莲": ["热带水果"],
        "芒果": ["热带水果"],
        "山竹": ["热带水果"],
        "热带": ["热带水果"],
        "草莓": ["浆果类"],
        "蓝莓": ["浆果类"],
        "车厘子": ["浆果类"],
        "樱桃": ["浆果类"],
        "西瓜": ["瓜类水果"],
        "哈密瓜": ["瓜类水果"],
        "瓜": ["瓜类水果"],
        "保鲜": ["水果保鲜指南"],
        "储存": ["水果保鲜指南"],
        "存放": ["水果保鲜指南"],
        "保存": ["水果保鲜指南"],
        "配送": ["常见问题FAQ"],
        "送货": ["常见问题FAQ"],
        "退换": ["常见问题FAQ"],
        "退款": ["常见问题FAQ"],
        "坏果": ["常见问题FAQ"],
        "售后": ["常见问题FAQ"],
        "挑选": ["常见问题FAQ"],
        "怎么选": ["常见问题FAQ"],
        "价格": ["苹果类", "柑橘类", "热带水果", "浆果类", "瓜类水果"],
        "多少钱": ["苹果类", "柑橘类", "热带水果", "浆果类", "瓜类水果"],
        "水果": ["苹果类", "柑橘类", "热带水果", "浆果类", "瓜类水果"],
    }

    matched_sections = set()
    for keyword, sections in keyword_mapping.items():
        if keyword in query_lower:
            matched_sections.update(sections)

    # 动态匹配：遍历所有知识库章节，检查章节名或内容是否包含查询关键词
    if not matched_sections:
        for section_name, content in KNOWLEDGE_CONTENT.items():
            # 匹配章节名
            if section_name.lower() in query_lower or query_lower in section_name.lower():
                matched_sections.add(section_name)
                continue
            # 匹配内容中的关键名词（取章节内 ### 标题作为关键词）
            if "### " in content:
                for line in content.split("\n"):
                    if line.startswith("### "):
                        fruit_name = line[4:].strip()
                        if fruit_name.lower() in query_lower or query_lower in fruit_name.lower():
                            matched_sections.add(section_name)
                            break

    # 如果没有匹配到特定关键词，返回概览信息
    if not matched_sections:
        overview_lines = []
        for i, (section_name, content) in enumerate(KNOWLEDGE_CONTENT.items(), 1):
            fruit_count = content.count("### ")
            overview_lines.append(f"{i}. {section_name}（{fruit_count} 个品种）" if fruit_count else f"{i}. {section_name}")
        return "我们提供以下产品和服务：\n" + "\n".join(overview_lines) + "\n\n您可以问我具体水果的价格、口感、产地等信息，也可以咨询保鲜方法和配送问题。"

    # 拼接匹配到的知识库内容
    for section in matched_sections:
        if section in KNOWLEDGE_CONTENT:
            results.append(KNOWLEDGE_CONTENT[section])

    return "\n\n---\n\n".join(results)


async def retrieve_knowledge_rag(query: str, top_k: int = None) -> tuple[str, list[dict]]:
    """
    RAG 向量检索（优先模式）

    Args:
        query: 用户查询
        top_k: 返回结果数量，默认使用配置值

    Returns:
        (context_str, sources_list)
        - context_str: 带来源标注的知识库上下文
        - sources_list: [{"source_file": str, "section_title": str, "score": float}]
    """
    if top_k is None:
        top_k = RAG_TOP_K

    try:
        from services.vector_store import search
        from services.embedding_service import check_ollama_health

        # 检查 Ollama 是否可用
        if not await check_ollama_health():
            logger.info("Ollama 不可用, 降级到关键词检索")
            context = retrieve_knowledge(query)
            return context, []

        # 向量检索
        results = await search(query, top_k)

        if not results:
            logger.info("向量检索无结果, 降级到关键词检索")
            context = retrieve_knowledge(query)
            return context, []

        # 过滤低分结果
        filtered = [r for r in results if r["score"] >= RAG_SIMILARITY_THRESHOLD]
        if not filtered:
            logger.info("向量检索结果均低于阈值 %.2f, 降级到关键词检索", RAG_SIMILARITY_THRESHOLD)
            context = retrieve_knowledge(query)
            return context, []

        # 构建带来源标注的上下文
        context_parts = []
        sources = []
        for r in filtered:
            meta = r.get("metadata", {})
            source_file = meta.get("source_file", "未知")
            section_title = meta.get("section_title", "未知")
            score = r["score"]

            context_parts.append(f"[来源: {source_file} - {section_title}]\n{r['text']}")
            sources.append({
                "source_file": source_file,
                "section_title": section_title,
                "score": round(score, 3),
            })

        context = "\n\n---\n\n".join(context_parts)
        logger.info("RAG 检索成功: %d 个结果, 最高分 %.3f", len(filtered), filtered[0]["score"])
        return context, sources

    except Exception as e:
        logger.warning("RAG 检索异常, 降级到关键词检索: %s", e)
        context = retrieve_knowledge(query)
        return context, []
