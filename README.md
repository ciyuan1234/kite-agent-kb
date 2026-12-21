# minimal-agent-kb

> 面向多 Agent 时代的**极简个人本地知识库方案**：零自定义代码、零向量库维护成本、纯 Markdown + 单行总索引 + 2 份跨 Agent 通用 Skill。

## 为什么做这套方案？

在频繁使用多个 AI Agent（Antigravity、Claude Code、Codex、Muse、Agentero 等）写代码、做项目时，很容易遇到两个真实痛点：

1. **用 AI 做完项目，却什么都没学到（认知空心化）**：把需求直接甩给 AI，代码跑通了，但一周后忘了为什么这样设计，面试也讲不清取舍和踩坑根因。
2. **多 Agent 共享知识库，上下文容易爆炸**：把整库塞进 `AGENTS.md` / `CLAUDE.md` 会烧掉大量无关 Token；但刚起步时（< 200~300 篇笔记）直接上向量 RAG 又会切碎上下文、增加维护负担，反而分散做作品的精力。

这套方案用最朴素的纯文本约定同时解决这两个问题：
- **不爆上下文**：靠一份每条仅占 1 行的 `INDEX.md` 做总路由，任何 Agent 先读总表，每次最多再打开 **1~2 篇**最相关笔记。
- **防空心化**：收工时强制走「**Agent 先讲透核心点 → 2~3 道面试式追问自测 → 记下你自己的理解**」流程，通过自测才标为 `已掌握`。
- **真量化、可联动简历**：作品模板内置「**开工基线 → 收工实测**」对比表，每次项目自然攒出可验证的数据与脱敏简历素材。
- **隐私与思路天然隔离**：个人笔记放本地私有仓库，模板与 Skill 保持纯通用无隐私。

---

## 核心闭环

```mermaid
flowchart LR
    Start["开工前（1 分钟）<br/>kb-use：查 INDEX.md 复用旧经验<br/>+ 定 1~2 个本地基线指标"]
    Build["做作品 / 写代码<br/>(Antigravity / Claude Code / Codex / Muse)"]
    Reflect["收工后（3~5 分钟）<br/>kb-grow：讲透核心点 → 2~3 问自测<br/>→ 写入自己的理解与实测数据"]
    Vault["纯 Markdown 私有知识库<br/>works / experience / learning<br/>+ INDEX.md 追加 1 行 & 指标 +1"]
    Resume["可选：同步脱敏要点到个人简历"]

    Start --> Build --> Reflect --> Vault
    Vault -. "下次开工直接反哺（复用 +1）" .-> Start
    Vault -. "已掌握的硬核作品" .-> Resume
```

---

## 目录结构

```text
your-kb/notes/
├── INDEX.md                 # 唯一总索引（含 4 个反虚荣成长指标，每篇笔记只占 1 行）
├── works/                   # 作品档案（可运行 + 实测指标 + 核心取舍 + 面试自测）
├── experience/              # 跨项目避坑与实战经验（现象 → 根因 → 规则 + 复用计数）
├── learning/                # 边做边学原理笔记（大白话 + 机制 + 个人复述）
└── templates/               # 三份极简空白模板
    ├── work.md
    ├── experience.md
    └── learning.md
```

### 4 个反虚荣量化指标（不看字数，只看真成长）

| 指标 | 说明 |
| --- | --- |
| **闭环作品数** | `works/` 中同时满足「可运行 + 有实测对比 + 已复盘」的作品数 |
| **已掌握笔记数** | 经过 2~3 问自测、用自己的话完成复述的笔记数 |
| **经验累计复用** | `experience/` 中的避坑规则在新项目被真正用上的次数 |
| **单次召回上限** | Agent 查库严格限制在 `INDEX.md` + 最多 2 篇（≤ 3 个文件） |

---

## 30 秒快速上手

### 方式一：一键初始化脚本（macOS / Linux）

```bash
git clone https://github.com/ciyuan1234/minimal-agent-kb.git
cd minimal-agent-kb

# 初始化你的本地知识库目录，并将 kb-use / kb-grow 安装到本机已检测到的 Agent
./install.sh --kb "$HOME/Documents/my-kb"
```

如果你有本地简历数据文件需要按需联动，可以附带 `--resume` 参数：

```bash
./install.sh --kb "$HOME/Documents/my-kb" --resume "$HOME/resume/resume-data.js"
```

脚本会自动：
1. 在 `<your-kb>/notes/` 创建 `INDEX.md`、`works/`、`experience/`、`learning/` 及 `templates/`（绝不覆盖已有文件）；
2. 将 `kb-use`、`kb-grow` 生成到 `~/.agents/skills/`（填入你的本地路径）并软链到本机已存在的 Agent Skill 目录（Antigravity `~/.gemini/config/skills/`、Claude Code `~/.claude/skills/`、Codex `~/.codex/skills/`、Muse CLI `~/.config/muse/skills/`，以及 Agentero 知识库内的 `.agents/skills/`）。

### 方式二：手动复制 / 桌面端 Agent（如 Meta Muse）

1. 把 `templates/` 中的 `INDEX.md` 和 3 份模板复制到你自己的知识库目录（如 Agentero 或 Obsidian Vault 的 `notes/` 下）；
2. 支持本地目录的 Agent：把 `skills/kb-use/SKILL.md` 和 `skills/kb-grow/SKILL.md` 复制到其 skills 目录并替换 `<YOUR_KB_NOTES_PATH>`；
3. **无本地 Skill 目录的桌面端 Agent（如 Meta Muse 桌面版）**：直接把 `kb-use` 和 `kb-grow` 的规则粘贴到对话框或长期记忆中，让它记住你的知识库路径即可。

---

## 日常怎么用？

- **开工前**：对任意 Agent 说「先用 `kb-use` 查一下我知识库里有没有相关经验，顺便帮我定 1~2 个本地基线指标」。
- **收工后**：对任意 Agent 说「用 `kb-grow` 帮我复盘今天这个项目并沉淀到知识库」。
- **兼容 Agentero / Obsidian**：所有文件均为标准 Markdown，天然支持 `[[wikilinks]]`、Mermaid 图表与 Git 私有备份。

---

## 什么时候才需要加 RAG？

在你的个人笔记未超过 **200~300 篇** 之前，**不建议上 RAG**——单行 `INDEX.md` + Agent 原生读/搜能保留完整上下文、代码/报错命中更准且零维护成本。未来积累到数百篇后再把任意本地检索工具套在同一批 Markdown 文件上即可，无需迁移数据。

## License

[MIT](./LICENSE)
