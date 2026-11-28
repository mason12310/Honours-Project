# workflow-builder

制作、分析和优化工作流定义的 Claude Code Skill。

## 支持的引擎

- **n8n** — 低代码可视化自动化
- **Temporal** — 分布式工作流引擎
- **Airflow** — Python DAG 调度
- **Prefect** — 现代 Python 工作流

## 功能

- **引导生成**：需求模糊时通过分轮提问逐步明确，再生成完整工作流
- **分析优化**：对已有工作流从正确性、可靠性、安全性等维度审查
- **直接生成**：需求明确时直接生成符合最佳实践的工作流定义

## 安装

```bash
# 用户级别（所有项目可用）
unzip workflow-builder.zip -d ~/.claude/skills/

# 项目级别（仅当前项目可用）
unzip workflow-builder.zip -d <project>/.claude/skills/
```

## 触发条件

当用户需要创建多步骤自动化流程、编排多个操作、审查改进已有 workflow、用工作流引擎实现 Saga/补偿事务时自动触发。
