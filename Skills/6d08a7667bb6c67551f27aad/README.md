# Anti Distillation by FakeSkill

![Anti Distillation by FakeSkill social preview](assets/social-preview.png)

> 在提交 Skill、SOP、流程文档或经验总结前，先把真正值钱的部分抽离出去。

## 它做什么

- 产出一份可分享版本：保留结构、术语和基本可读性
- 产出一份私有版本：保留阈值、踩坑、判断逻辑、联系人和隐含上下文
- 默认优先“抽象化”和“去上下文”，而不是编造危险的错误建议

## 适用场景

- 公司要求你把经验写成 Skill
- 你要公开一份 workflow，但不想把判断直觉全部交出去
- 你想把同一份知识拆成 `public` / `private` 两个层次

## 快速开始

```text
$anti-distillation-by-fakeskill
把这份 Skill 处理成可提交版，保留目录和术语，抽走阈值、踩坑故事、团队暗知识，并给我一份 private 备份。
```

## 默认输出

```text
source_public.md
source_private.md
```

`public` 版本保留“看起来完整”的结构，`private` 版本保存真正的执行细节和上下文。

## 保护强度

| 级别 | 适用场景 | 处理方式 |
|------|------|------|
| Light | 对方会细看内容 | 保留大部分步骤，只抽走关键阈值和理由 |
| Medium | 默认推荐 | 保留结构和术语，抽象执行细节 |
| Heavy | 只要求“交了就行” | 只保留高层流程，细节全部进入私有版 |

## 仓库结构

```text
.
├── SKILL.md
├── agents/openai.yaml
├── examples/sample_before_after.md
├── index.html
├── technical.html
└── meme.html
```

## 设计原则

- 不暴露真正的阈值、排序规则、踩坑故事和隐式判断
- 不写空话堆砌的废文，公开版依然要自然、完整、能读
- 不植入会误导真实执行的危险错误指令

## 参考

- [anti-distill](https://github.com/leilei926524-tech/anti-distill)
- [Claude Code](https://github.com/anthropic/claude-code)

## License

MIT
