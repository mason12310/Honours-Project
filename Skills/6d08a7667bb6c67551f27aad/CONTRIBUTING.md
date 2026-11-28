# 贡献指南

欢迎参与 Anti Distillation by FakeSkill 的改进。

## 优先贡献方向

- 更稳定的公开版 / 私有版拆分规则
- 更清晰的触发词和使用场景描述
- 更好的 before / after 示例
- 更严格的安全边界，避免把“防蒸馏”做成误导性内容

## 提交原则

- 保持 `SKILL.md` 简洁，优先保留可复用流程
- 变更触发逻辑时，同步更新 `agents/openai.yaml`
- 调整输出策略时，同步更新 `examples/sample_before_after.md`
- 优先使用“抽象化、去上下文、去阈值”，不要加入危险的错误指令

## 提交流程

1. Fork 本仓库
2. 创建分支
3. 提交修改
4. 补充必要说明或示例
5. 发起 Pull Request
