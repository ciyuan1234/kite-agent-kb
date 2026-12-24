<div align="center">

# kite-agent-kb

**面向多 Agent 时代的系统性个人本地知识库**

*简洁不是目的，复杂也不是，系统性才是。*

[![License: MIT](https://img.shields.io/badge/License-MIT-356148.svg)](./LICENSE)
[![Architecture](https://img.shields.io/badge/Architecture-Systematic%20%26%20Evolvable-315d7b.svg)](#系统架构四大支柱)
[![Agents](https://img.shields.io/badge/Agents-Antigravity%20%7C%20Claude%20Code%20%7C%20Codex%20%7C%20Muse%20%7C%20Agentero-625377.svg)](#多-agent-协同矩阵)

</div>

---

## 为什么构建这个系统？

在频繁协同多个 AI Agent（Antigravity、Claude Code、Codex、Muse、Agentero 等）开发项目与学习的日常里，零散的笔记和临时提示词会迅速暴露出三个结构性问题：

1. **认知空心化**：把任务直接甩给 AI，项目跑通了，但自己没真正内化架构取舍、踩坑根因与核心原理，过两周就忘，面试一追问就露怯。
2. **软约束在大数据量下的失效**：单纯靠提示词要求 Agent 自己去扫目录、读总表，在笔记量变大后会出现 **Token 消耗暴涨、长上下文注意力漂移和召回准确率下降**。
3. **工具割裂与边界混乱**：不同 Agent 之间无法共享你的实战经验；私有反思、公开简历、个人博客和开源方法混在一起，既容易泄露隐私，也难以长期维护。

**`kite-agent-kb` 的目标不是追求表面的「极简」，也不是堆砌无意义的「复杂」，而是建立一套能够随个人数据规模长期演进的系统性本地知识库架构**：底层资产开放稳定、人机职责边界清晰、多 Agent 协议统一，并按真实规模将概率性的提示词软约束逐步升级为确定性的代码硬约束。

---

## 系统架构（四大支柱）

```mermaid
flowchart TB
    subgraph L1["1. 统一数据资产层（私有纯 Markdown · 开放不锁定）"]
        Works["works/ 作品档案<br/>基线→实测 + 取舍 + 自测"]
        Exp["experience/ 实战避坑<br/>现象→根因→规则 + 复用计数"]
        Learn["learning/ 原理学习<br/>大白话 + 机制 + 复述"]
        Blog["blog/ 个人写作（选配）<br/>仅单篇人工协作 · 禁批量生产"]
        Papers["papers/ 文献研究（选配）<br/>兼容 Agentero / Obsidian"]
    end

    subgraph L2["2. 检索与预算层（按规模从软约束演进至代码硬约束）"]
        S1["Stage 1 冷启动：INDEX.md 单行路由 + Skill 预算约束"]
        S2["Stage 2 成长期：确定性本地索引/FTS5 + 硬 Token 截断 + 校验"]
        S3["Stage 3 大规模：混合检索 (BM25 + 向量/重排) + 标准 MCP"]
        S1 --> S2 --> S3
    end

    subgraph L3["3. 多 Agent 协同与防空心化闭环"]
        Use["开工 · kb-use<br/>按需精准召回 + 定基线指标"]
        Build["协作构建<br/>Antigravity · Claude Code · Codex · Muse · Agentero"]
        Grow["收工 · kb-grow<br/>讲透核心 → 2~3 问自测 → 确认才标已掌握"]
        Use --> Build --> Grow
    end

    subgraph L4["4. 白名单单向输出层（隐私隔离）"]
        Resume["脱敏个人简历"]
        PublicBlog["公开博客"]
        OpenRepo["开源方法与工程沉淀"]
    end

    L1 <--> L2 <--> L3
    L1 -- "仅限已掌握 + 人工确认" --> L4
```

### 支柱一：清晰的资产分层与写入边界
所有核心数据均采用标准 Markdown 存在你自己的本地私有仓库，天然兼容 Agentero / Obsidian / 任意编辑器与 Git：

```text
your-kb/notes/
├── INDEX.md                 # 全局路由总表与 4 个反虚荣成长指标
├── works/                   # 作品档案（可运行 + 基线→实测 + 关键取舍 + 面试自测）
├── experience/              # 跨项目实战经验与避坑（现象 → 根因 → 规则 + 复用计数）
├── learning/                # 边做边学原理笔记（大白话 + 机制 + 个人复述）
├── memory/                  # （可选）严格私有个人记忆：按半衰期拆分为画像/规则/当前关注(TTL 14天)，现态覆盖不写编年史
├── blog/                    # （可选）个人写作区：允许明确指令下单篇协作辅助，严禁其他 Agent 批量生产
└── templates/               # 标准化空白模板（work.md / experience.md / learning.md / memory-current.md）
```

*(目录名支持按习惯本地化为中文，如 `作品/`、`经验/`、`学习/`、`记忆/`、`博客/`、`模板/`，同步更新 Skill 路径即可。其中个人记忆区遵循「**按半衰期分层 + 现态覆盖（历史交 Git）+ 动态项强挂 `[截至日期]` + 超期先核实**」机制，防止旧记忆误导 Agent。)*

### 支柱二：防空心化的认知与量化闭环
拒绝「AI 帮我水了 100 篇笔记」式的虚假积累，只盯 **4 个反虚荣指标**，并把它们嵌入开工和收工流程：

| 指标 | 衡量什么 | 口径与机制 |
| --- | --- | --- |
| **闭环作品数** | 有没有真实硬核产出 | 必须同时满足「可运行 + 有基线/实测对比表 + 完成复盘」 |
| **已掌握笔记数** | 有没有真正学会 | 必须经过 Agent 讲透核心点 + **2~3 问面试式自测** 并写入本人复述，否则只能标 `草稿` |
| **经验累计复用** | 知识库有没有真正反哺新项目 | 某条避坑经验在新项目真实命中即 `+1`；长期为 `0` 的条目定期精简淘汰 |
| **召回预算控制** | 上下文与 Token 有没有失控 | 冷启动期严格 `≤ INDEX.md + 2 篇`；成长期由确定性检索代码硬截断预算 |

### 支柱三：提示词软约束与代码硬约束的分阶段演进
这是本系统区别于「纯提示词模板」的关键设计——**单人长期维护的核心是长期可扩展、不腐烂，而不是为了省事永久依赖软提示词**：

| 演进阶段 | 典型数据规模 | 核心检索与约束机制 | 解决的系统瓶颈 |
| --- | --- | --- | --- |
| **Stage 1 · 冷启动**（当前 v0.1） | 0 → ~50 篇 | `INDEX.md` 单行路由 + `kb-use` / `kb-grow` Skill | 快速跑通内容积累与复盘习惯，避免第一天造空壳工具 |
| **Stage 2 · 成长期**（规划 v0.2） | ~50 → 300 篇 | 确定性本地索引/检索 CLI（SQLite FTS5 / BM25 + 硬字符截断 + 自动维护索引与双链校验） | 解决 `INDEX.md` 膨胀带来的 Token 暴涨、召回飘移与人工/AI 漏更索引 |
| **Stage 3 · 大规模期**（规划 v1.0） | 300+ 篇 / 多模态长文档 | 混合检索（BM25 + 本地向量/重排）+ 跨客户端标准 MCP 服务 | 支撑跨领域模糊语义召回与多工具统一接入，同时兼顾精度与 Token 成本 |

> **职责划分原则**：语义理解、总结提炼与费曼追问交给 Agent；索引构建、精准检索、Token 硬截断、隐私扫描与链接校验随着规模增长交由确定性代码强制执行。底层始终是开放 Markdown，检索层升级零数据迁移成本。

### 支柱四：多 Agent 协同协议（双向触发 + 确定性 Hook 硬触发）

纯提示词约束存在两个天然盲区：**开工首轮漏读**（问通用问题时懒加载 Skill 未激活）与**长会话收工漏回流**（多轮开发提交代码后，提示词被上下文冲淡，忘了同步知识库/简历/主页）。本系统采用**三层协同触发**：
- **L0 常驻双向全局规则（`~/.agents/KB_RULE.md`，约 1.5 KB）**：软链到各 Agent 全局规则入口（`GEMINI.md` / `CLAUDE.md` / `AGENTS.md`），同时约束「开工必先读 `INDEX.md`」与「提交/发布/里程碑收工必触发 `kb-grow` 清单」；
- **按需详细 Skill（`kb-use` / `kb-grow`）**：放在 `~/.agents/skills/` 软链分发，承载具体路由表、2~3 问自测复盘、记忆现态覆写与多端展示面（简历/主页/GitHub 主页）确认同步细则；
- **跨三端确定性 Hook（`scripts/kb-sync-hook.py`，零依赖 Python 标准库）**：接入 Antigravity（`PostToolUse` + `Stop` + `PreInvocation`）、Claude Code 与 Codex（`PostToolUse` + `SessionStart`）。在任意非元仓库执行 `git commit`/`push`/`tag`/`gh release create` 时记录待回流状态，并在回合收尾或新会话首轮零死循环提醒；空状态时通过 shell `[ -s ... ]` 短路跳过 Python（<1ms），不自动静默修改公开站点，完成或跳过后 `--clear` 清除。

#### 多 Agent 协同矩阵

| Agent | 接入方式 | 默认路径 / 机制 |
| --- | --- | --- |
| **Antigravity** | `install.sh --with-hooks` | `~/.gemini/config/{skills,GEMINI.md,hooks.json}` |
| **Claude Code** | `install.sh --with-hooks` | `~/.claude/{skills,CLAUDE.md,settings.json}` |
| **Codex** | `install.sh --with-hooks` | `~/.codex/{skills,AGENTS.md,hooks.json}` |
| **Agentero Desktop** | `install.sh` 自动软链 | `<your-kb>/.agents/skills/` |
| **Muse CLI** | `install.sh` 自动软链 | `~/.config/muse/skills/` |
| **Meta Muse 桌面版** | 一次性写入长期记忆 | 将两份 Skill 规则发给 Muse 记住本地路径与禁写边界 |

---

## 笔记与索引长什么样？

<details>
<summary><strong>点击展开：<code>INDEX.md</code> 总索引示例</strong></summary>

```markdown
# 我的作品与经验总索引

> Agent 规则：先读本文件，每次最多再打开 1~2 篇相关笔记，禁止全目录扫描；`blog/` 仅允许在用户明确要求下辅助单篇撰写/润色，严禁其他 Agent 擅自写入或批量生产。

## 成长指标
- 闭环作品数：`2`
- 已掌握笔记数：`5`
- 经验累计复用：`4`
- 最近更新：`2026-12-21`

## 作品 (`works/`)
- [kite-agent-kb](works/kite-agent-kb.md) | 多Agent, 知识库, 系统演进 | 跨 5 个 Agent 协同，建立软/硬约束分阶段演进架构 | 已掌握

## 经验与避坑 (`experience/`)
- [长期维护知识库的演进原则](experience/long-term-kb-evolution.md) | 提示词软约束, 代码硬约束 | 小规模轻索引起步，大数据期用确定性代码控精度与 Token | 复用: 2
```

</details>

<details>
<summary><strong>点击展开：<code>work.md</code> 作品档案模板</strong></summary>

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

---

## 快速初始化（v0.1）

### 方式一：一键脚本（macOS / Linux）

```bash
git clone https://github.com/ciyuan1234/kite-agent-kb.git
cd kite-agent-kb

# 1. 初始化你的私有本地知识库，并自动软链给本机已安装的 Agent（绝不覆盖已有文件）
./install.sh --kb "$HOME/Documents/my-kb"

# 2.（推荐）同时绑定展示面路径并无损接入跨三端确定性同步 Hook
./install.sh \
  --kb "$HOME/Documents/my-kb" \
  --resume "$HOME/resume/resume-data.js" \
  --homepage "$HOME/homepage/content/profile.yaml" \
  --github-profile "$HOME/github-profile" \
  --with-hooks

# 3. 查看/清除待回流提交状态
python3 ~/.agents/kb-sync-hook.py --status
python3 ~/.agents/kb-sync-hook.py --clear <repo-name>
```

### 方式二：手动接入（或桌面端 Agent）

1. 将 `templates/INDEX.md` 与 `templates/*.md` 复制到你的本地私有知识库目录（如 Agentero 或 Obsidian Vault 的 `notes/` 下）。
2. 将 `skills/kb-use/SKILL.md` 与 `skills/kb-grow/SKILL.md` 放入对应 Agent 的 skills 目录并替换 `<YOUR_KB_NOTES_PATH>`。
3. 无本地 Skill 目录的桌面端 Agent（如 Meta Muse 桌面版）：直接将规则发进对话写入长期记忆即可。

---

## 演进路线

- [x] **v0.1（冷启动系统底座）**：确立资产分层与写入边界、4 个反虚荣指标、`kb-use` / `kb-grow` 跨 Agent 软链与私有/开源物理隔离
- [x] **v0.1.5（双向触发与确定性 Hook 硬触发）**：升级 L0 全局双向规则、接入跨 Antigravity / Claude Code / Codex 零依赖提交监听 Hook（防循环 + 0ms 空状态短路 + 单元测试）与多展示面同步清单
- [ ] **v0.2（成长期 · 确定性检索 CLI）**：引入本地检索 CLI（SQLite FTS5 / BM25 + 硬 Token 截断 + 自动索引更新 + 隐私/双链校验），接管纯提示词的检索软约束
- [ ] **v0.3（白名单输出管线）**：沉淀私有知识库向脱敏简历、个人博客的单向校验与提炼能力
- [ ] **v1.0（大规模长期期）**：接入混合检索（BM25 + 向量/重排）与跨客户端标准 MCP 服务，在大数据量下同时稳住召回精度与 Token 成本

## License

[MIT](./LICENSE)
