# 安装指南

## Claude Code / Codex 类技能目录

```bash
# 安装到当前项目
mkdir -p .claude/skills
git clone <repo-url> .claude/skills/anti-distillation-by-fakeskill

# 或安装到全局
git clone <repo-url> ~/.claude/skills/anti-distillation-by-fakeskill
```

## OpenClaw

```bash
git clone <repo-url> ~/.openclaw/workspace/skills/anti-distillation-by-fakeskill
```

---

## 快速验证

安装完成后，在任意项目目录下：

```text
$anti-distillation-by-fakeskill
把这份 Skill 处理成可提交版，并保留一份 private 备份。
```

如果你的环境支持自动触发，也可以直接用自然语言提出“防蒸馏”相关请求。

---

## 文件结构

```text
anti-distillation-by-fakeskill/
├── SKILL.md
├── agents/
│   └── openai.yaml
└── examples/
    └── sample_before_after.md
```

---

## 更新

```bash
cd ~/.claude/skills/anti-distillation-by-fakeskill
git pull
```

---

## 卸载

```bash
rm -rf ~/.claude/skills/anti-distillation-by-fakeskill
# 或
rm -rf .claude/skills/anti-distillation-by-fakeskill
```
