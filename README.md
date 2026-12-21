<div align="center">

# minimal-agent-kb

**面向多 Agent 时代的极简个人本地知识库方案**

纯 Markdown · 单行总索引防爆上下文 · 跨 Agent 通用 Skill · 费曼复盘防空心化

[![License: MIT](https://img.shields.io/badge/License-MIT-356148.svg)](./LICENSE)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0%20Runtime-315d7b.svg)](#核心设计)
[![Agents](https://img.shields.io/badge/Agents-Antigravity%20%7C%20Claude%20Code%20%7C%20Codex%20%7C%20Muse%20%7C%20Agentero-625377.svg)](#多-agent-支持矩阵)

</div>

---

## 为什么做这个项目？

在频繁使用多个 AI Agent 写代码、做项目的日常里，我先后踩过两个最痛的坑：

1. **用 AI 做完项目，自己却什么都没学到（认知空心化）**
   需求扔给 AI，代码很快跑通，但过两周就忘了核心架构、为什么选 A 不选 B、踩过什么根因，简历写不出硬核内容，面试一追问就露怯。
2. **知识库越做越重，最后全在折腾工具而不是攒作品**
   把所有笔记塞进 `AGENTS.md` / `CLAUDE.md` 会撑爆上下文；起步阶段就上向量数据库和 RAG 又会带来切块丢失上下文、索引过期和额外维护负担。

**`minimal-agent-kb` 是一套面向长期维护、按规模分阶段演进的个人知识库起点**：v0.1 先用纯 Markdown + 单行总索引 + 跨 Agent Skill 跑通冷启动积累；同时明确**纯提示词约束存在规模上限**，依靠开放的底层数据格式，随数据量增长平滑引入确定性检索代码与硬 Token 预算，而不是为了省事永久停留在纯提示词。

---

## 核心闭环

```mermaid
flowchart LR
    Start["1. 开工前 · kb-use<br/>只读 INDEX.md → 挑 1~2 篇旧经验<br/>顺手定 1~2 个本地可测基线"]
    Build["2. 做作品 / 写代码<br/>Antigravity · Claude Code<br/>Codex · Muse · Agentero"]
    Reflect["3. 收工后 · kb-grow<br/>Agent 讲透关键点 → 2~3 问自测<br/>用自己的话答完才标「已掌握」"]
    Vault["4. 私有纯 Markdown 知识库<br/>works / experience / learning<br/>INDEX.md 追加 1 行 & 指标 +1"]
    Output["5. 按需单向输出（白名单）<br/>脱敏提炼进简历 / 精选润色发博客"]

    Start --> Build --> Reflect --> Vault
    Vault -. "下次开工自动反哺（复用 +1）" .-> Start
    Vault -. "仅限已掌握内容" .-> Output
```

---

## 方案对比：为什么克制反而更好用？

| 维度 | 全部塞进 `AGENTS.md` | 起步就上向量 RAG | `minimal-agent-kb`（本方案） |
| --- | --- | --- | --- |
| **单次上下文开销** | 极高（整库注入，噪音大） | 中（易召回语义沾边噪音） | **冷启动极低（≤ 3 文件）；大数据期由确定性检索代码硬控预算** |
| **上下文完整性** | 完整但易稀释注意力 | 切块（Chunk）常丢前提与全貌 | **按完整精简笔记 / 精准章节召回** |
| **报错/代码精确匹配** | 依赖模型长窗检索 | 向量易飘，精确词常漏召回 | **冷启动靠总表 + 原生检索；中后期靠 FTS/BM25 确定性检索** |
| **长期演进能力** | 随笔记增多迅速失控 | 冷启动重、维护摩擦大 | **底层纯 Markdown 稳定不变，检索层按规模无痛升级** |
| **防止 AI 替代思考** | 无 | 无 | **内置「2~3 问自测 + 基线实测表」** |

> **为什么不能永远只靠纯提示词？**
> 提示词本质是概率性的**软约束**。在笔记量较小时（0 → ~50 篇），单行 `INDEX.md` + Skill 足够轻快准确；但一旦积累到几百上千篇，仅靠提示词让 Agent 读总表会导致 **Token 消耗暴涨、长上下文注意力漂移和召回准确率下降**。
> 因此本方案的核心设计不是「排斥写代码」，而是**底层纯 Markdown 资产稳定 + 检索与预算层按规模演进**：小规模用纯文本快速攒内容 → 中大规模用确定性代码（本地索引 / BM25 / 硬截断 / MCP）接管软约束 → 超大规模叠加混合检索（BM25 + 向量/重排）。

---

## 核心设计

### 1. 四层极简目录（兼容 Agentero / Obsidian / VS Code）

```text
your-kb/notes/
├── INDEX.md                 # 唯一路由总表：每篇笔记严格只占 1 行 + 顶部 4 个成长指标
├── works/                   # 作品档案（可运行 + 基线→实测对比 + 核心取舍 + 面试自测）
├── experience/              # 跨项目避坑与实战经验（现象 → 根因 → 规则 + 复用计数）
├── learning/                # 边做边学原理笔记（大白话 + 机制 + 个人复述）
└── templates/               # 三份极简空白模板（work.md / experience.md / learning.md）
```

*(支持直接把子目录重命名为中文，例如 `作品/`、`经验/`、`学习/`、`模板/`，只需同步修改两个 Skill 中的目录名即可。)*

### 2. 长什么样？（真实效果预览）

<details>
<summary><strong>点击展开：<code>INDEX.md</code> 总索引示例（任何 Agent 先只读这一份）</strong></summary>

```markdown
# 我的作品与经验总索引

> Agent 规则：先读本文件，每次最多再打开 1~2 篇相关笔记，禁止全目录扫描。

## 成长指标
- 闭环作品数：`2`
- 已掌握笔记数：`5`
- 经验累计复用：`4`
- 最近更新：`2026-12-21`

## 作品 (`works/`)
- [minimal-agent-kb](works/minimal-agent-kb.md) | 多Agent, 知识库, Skill | 零依赖跨 5 个 Agent，单次召回 ≤ 3 文件 | 已掌握
- [脱敏连续长图版线上简历](works/online-resume.md) | HTML/CSS, A4打印, SSE | 零构建部署，保存自动刷新 | 已掌握

## 经验与避坑 (`experience/`)
- [长期维护知识库的演进原则](experience/long-term-kb-evolution.md) | 提示词软约束, 代码硬约束 | 小规模轻索引起步，大数据期用确定性代码控精度与 Token | 复用: 2
```

</details>

<details>
<summary><strong>点击展开：<code>work.md</code> 作品档案模板（专治「做完没数据、面试讲不清」）</strong></summary>

```markdown
# 作品名称

- 时间：YYYY-MM | 掌握度：草稿 / 已掌握 | 关键词：

## 1. 做了什么

## 2. 量化指标（基线 → 实测）
| 指标 | 优化前 | 优化后 | 测法 |
| --- | --- | --- | --- |
| 示例：核心接口 P95 耗时 | 4.8s | 0.6s | 本地 20 次请求脚本实测 |

## 3. 核心原理与取舍（用自己的话）
- 架构/流程：
- 关键取舍：
- 踩坑与根因：

## 4. 面试自测
- Q1：
  - 答：
- Q2：
  - 答：

## 5. 脱敏简历素材（选填）
- 
```

</details>

### 3. 反虚荣量化指标（不看字数，只盯 4 个真指标）

AI 十分钟就能水出 50 篇没人看的笔记，所以这套体系**拒绝统计字数和篇数**，只跟踪 4 个指标：

| 指标 | 衡量什么 | 口径 |
| --- | --- | --- |
| **闭环作品数** | 有没有真实产出 | 同时满足「可运行 + 有基线/实测数据 + 写完复盘」 |
| **已掌握笔记数** | 有没有真正学会 | 必须经过 2~3 问自测并写下自己的话（未自测一律标 `草稿`） |
| **经验累计复用** | 知识有没有反哺新项目 | 旧避坑规则在新项目真实命中一次即 `+1`；长期为 `0` 定期淘汰 |
| **单次召回上限** | 上下文有没有失控 | 每次查库严格 `≤ INDEX.md + 2 篇`（共 ≤ 3 个文件） |

---

## 多 Agent 支持矩阵

同一份 `skills/kb-use` 和 `skills/kb-grow` 放在 `~/.agents/skills/`，通过软链接一次维护、全局生效：

| Agent | 接入方式 | 默认目录 / 方式 |
| --- | --- | --- |
| **Antigravity** | `install.sh` 自动软链 | `~/.gemini/config/skills/` |
| **Claude Code** | `install.sh` 自动软链 | `~/.claude/skills/` |
| **Codex** | `install.sh` 自动软链 | `~/.codex/skills/` |
| **Agentero Desktop** | `install.sh` 自动软链 | `<your-kb>/.agents/skills/` |
| **Muse CLI** | `install.sh` 自动软链 | `~/.config/muse/skills/` |
| **Meta Muse 桌面版** | 一次性对话写入长期记忆 | 复制两份 Skill 规则发给 Muse 记住路径 |

---

## 30 秒快速上手

### 方式一：一键脚本（macOS / Linux）

```bash
git clone https://github.com/ciyuan1234/minimal-agent-kb.git
cd minimal-agent-kb

# 1. 初始化你的私有本地知识库，并自动软链给本机已安装的 Agent（绝不覆盖已有文件）
./install.sh --kb "$HOME/Documents/my-kb"

# 2.（可选）绑定你的本地简历数据文件，支持按需脱敏同步
./install.sh --kb "$HOME/Documents/my-kb" --resume "$HOME/resume/resume-data.js"
```

### 方式二：手动接入（或桌面端 Agent）

1. 将 `templates/INDEX.md` 与 `templates/*.md` 复制到你的本地知识库目录（如 Agentero 或 Obsidian Vault 的 `notes/` 下）。
2. 复制 `skills/kb-use/SKILL.md` 和 `skills/kb-grow/SKILL.md` 到你所用 Agent 的 skills 目录，替换其中的 `<YOUR_KB_NOTES_PATH>`。
3. 无本地 Skill 目录的桌面端 Agent（如 Meta Muse 桌面版）：直接把规则粘贴到对话框或长期记忆中让它记住你的本地路径。

---

## 长期维护与演进原则

这个项目首先服务我自己的长期工程与学习积累，「长期维护」的重点在于**可扩展、可演进、不腐烂**，而不是为了图省事永远停留在低代码或纯提示词：

1. **数据私有、格式开放，方法开源**：个人真实笔记永远留在本地私有仓库，且坚持标准 Markdown 资产层——无论未来工具链怎么迭代，历史内容零迁移成本。
2. **严格划分软约束与硬约束的边界**：语义理解、总结与自测追问交给 Agent；但当数据规模增长后，**索引维护、精准检索、Token 硬预算截断与隐私校验必须交由确定性代码强制执行**，避免纯提示词在大数据量下的准确率下滑和 Token 膨胀。
3. **以真实规模驱动演进**：v0.1 优先跑通内容积累与防空心化闭环，随着真实数据量增长，按需迭代出确定性检索 CLI、混合检索（BM25 + 向量/重排）与跨 Agent MCP 工具层。

---

## 演进路线

- [x] **v0.1（冷启动闭环）**：确立开放 Markdown 目录、4 个反虚荣指标、`kb-use` / `kb-grow` 跨 Agent 软链与私有/开源双仓隔离
- [ ] **v0.2（成长期 · 代码硬约束接管）**：当笔记增长至 50+ 篇时，引入确定性本地索引/检索 CLI（FTS5/BM25 + 硬 Token 截断 + 自动索引与链接校验），替代纯提示词读全表
- [ ] **v0.3（多端输出）**：沉淀从私有知识库「白名单精选 → 脱敏同步简历 / 个人博客」的轻量校验链路
- [ ] **v1.0（大规模长期期）**：面对数百上千篇文档与跨模态资料，引入混合检索（BM25 + 向量/重排）与标准 MCP 接口，在大数据量下同时保证高精度与低 Token 消耗

## License

[MIT](./LICENSE)
