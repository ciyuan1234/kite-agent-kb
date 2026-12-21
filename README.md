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

**`minimal-agent-kb` 是我面向「单人长期维护」做的克制方案**：零自定义后端、零向量库、不绑定任何单一 Agent 或笔记软件，只用最朴素的纯 Markdown 目录约定 + 两份几十行的通用 Skill，把 99% 的精力还给**做作品、学真东西、攒硬核经验**。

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
| **单次上下文开销** | 极高（整库注入，噪音大） | 中（易召回语义沾边噪音） | **极低（`INDEX.md` + 最多 1~2 篇）** |
| **上下文完整性** | 完整但易稀释注意力 | 切块（Chunk）常丢前提与全貌 | **整篇精简笔记，完整无损** |
| **报错/代码精确匹配** | 依赖模型长窗检索 | 向量易飘，精确词常漏召回 | **`INDEX.md` 路由 + 原生关键词检索，精准** |
| **单人长期维护成本** | 随笔记增多迅速失控 | 高（Embedding / 同步 / 调参） | **近乎为零（纯文本 + Git）** |
| **防止 AI 替代思考** | 无 | 无 | **内置「2~3 问自测 + 基线实测表」** |

> **什么时候才值得加 RAG？**
> 个人笔记未超过 **200~300 篇** 前，完全不需要 RAG。因为底层 100% 是标准 Markdown，未来攒到数百篇需要跨领域模糊联想时，随时可以把任意本地检索工具无痛套在同一个文件夹上，一行旧笔记都不用改。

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
- [单人长期项目的防过度设计原则](experience/solo-anti-overengineering.md) | 架构取舍, 长期维护 | 先跑通内容闭环，再按瓶颈加工具 | 复用: 2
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

## 单人长期维护原则

这个项目首先服务我自己的日常工程与学习积累，因此会长期保持以下三条底线：

1. **数据私有，方法开源**：个人真实笔记、论文和未成熟想法永远留在本地私有仓库；本仓库只保留零隐私的通用结构、模板、脚本与演进经验。
2. **克制加功能**：只有当「纯 Markdown + `INDEX.md`」在真实使用中遇到明确瓶颈（例如笔记数突破 200+ 篇）时，才考虑引入可选增强脚本或检索层。
3. **以用促改**：所有模板字段与 Skill 规则均来自真实项目复盘中的打磨，不做纸上谈兵的功能堆砌。

---

## 演进路线

- [x] v0.1：确定四层目录、4 个反虚荣指标、`kb-use` / `kb-grow` 双 Skill 与一键软链安装脚本
- [ ] v0.2：在真实项目积累中持续精炼复盘提问话术与作品模板
- [ ] v0.3：沉淀从私有知识库「白名单精选 → 脱敏发布个人博客」的轻量工作流
- [ ] v1.0（按需）：当笔记量达到数百篇瓶颈时，补充零侵入的可选本地检索层

## License

[MIT](./LICENSE)
