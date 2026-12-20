"""
编辑器高亮技能 (Highlighter Skill)

生成前端高亮指令，支持多种高亮类型和位置指定。

主要功能：
- 多种高亮类型：警告、错误、信息、成功等
- 位置指定：支持行号、字符范围、关键词匹配
- 批量高亮：支持一次生成多个高亮指令
- 自动清除：支持设置高亮自动清除时间

使用示例：
    from src.skills.skill_highlighter import HighlighterSkill

    skill = HighlighterSkill()
    result = await skill.execute(
        positions=[{"line": 10, "start": 0, "end": 20}],
        highlight_type="warning",
    )

**Feature: ai-agent-implementation-analysis**
**Validates: Requirements 4.9**
"""

from __future__ import annotations

import re
import uuid
from typing import Any

from src.skills.base_skill import BaseSkill, SkillResult
from src.skills.skill_registry import register_skill
from src.utils import logger


# 高亮类型
HIGHLIGHT_TYPES = {
    "info": {
        "color": "#1890ff",
        "background": "rgba(24, 144, 255, 0.1)",
        "border": "#1890ff",
        "label": "信息",
    },
    "warning": {
        "color": "#faad14",
        "background": "rgba(250, 173, 20, 0.1)",
        "border": "#faad14",
        "label": "警告",
    },
    "error": {
        "color": "#ff4d4f",
        "background": "rgba(255, 77, 79, 0.1)",
        "border": "#ff4d4f",
        "label": "错误",
    },
    "success": {
        "color": "#52c41a",
        "background": "rgba(82, 196, 26, 0.1)",
        "border": "#52c41a",
        "label": "成功",
    },
    "highlight": {
        "color": "#8c8c8c",
        "background": "rgba(140, 140, 140, 0.1)",
        "border": "#8c8c8c",
        "label": "高亮",
    },
}


@register_skill
class HighlighterSkill(BaseSkill):
    """
    编辑器高亮技能

    生成前端高亮指令，支持多种高亮类型。
    """

    name = "skill-highlighter"
    description = "生成编辑器高亮指令"
    version = "1.0.0"
    parameters = {
        "type": "object",
        "properties": {
            "positions": {
                "type": "array",
                "description": "位置列表",
                "items": {
                    "type": "object",
                    "properties": {
                        "line": {"type": "integer"},
                        "start": {"type": "integer"},
                        "end": {"type": "integer"},
                    },
                },
            },
            "keywords": {
                "type": "array",
                "description": "关键词列表",
                "items": {"type": "string"},
            },
            "highlights": {
                "type": "array",
                "description": "批量高亮配置",
                "items": {
                    "type": "object",
                    "properties": {
                        "line": {"type": "integer"},
                        "start": {"type": "integer"},
                        "end": {"type": "integer"},
                        "type": {"type": "string"},
                        "message": {"type": "string"},
                    },
                },
            },
            "highlight_type": {
                "type": "string",
                "description": "高亮类型",
                "enum": list(HIGHLIGHT_TYPES.keys()),
                "default": "info",
            },
            "content": {
                "type": "string",
                "description": "文档内容（关键词匹配时需要）",
            },
            "auto_clear": {
                "type": "integer",
                "description": "自动清除时间（秒，0表示不清除）",
                "default": 0,
            },
            "message": {
                "type": "string",
                "description": "高亮提示信息",
            },
        },
        "required": [],
    }

    async def execute(
        self,
        positions: list[dict[str, int]] | None = None,
        keywords: list[str] | None = None,
        highlights: list[dict[str, Any]] | None = None,
        highlight_type: str = "info",
        content: str | None = None,
        auto_clear: int = 0,
        message: str | None = None,
        **kwargs: Any,
    ) -> SkillResult:
        """
        执行高亮

        Args:
            positions: 位置列表
            keywords: 关键词列表
            highlights: 批量高亮配置
            highlight_type: 高亮类型
            content: 文档内容
            auto_clear: 自动清除时间（秒）
            message: 高亮提示信息

        Returns:
            高亮指令
        """
        # 参数验证
        if not positions and not keywords and not highlights:
            return SkillResult.fail("必须提供 positions、keywords 或 highlights")

        if highlight_type not in HIGHLIGHT_TYPES:
            return SkillResult.fail(f"不支持的高亮类型: {highlight_type}")

        try:
            actions = []

            # 处理批量高亮
            if highlights:
                for h in highlights:
                    action = self._create_highlight_action(
                        positions=[{
                            "line": h.get("line", 0),
                            "start": h.get("start", 0),
                            "end": h.get("end", -1),
                        }],
                        highlight_type=h.get("type", highlight_type),
                        auto_clear=auto_clear,
                        message=h.get("message"),
                    )
                    actions.append(action)

            # 处理位置高亮
            elif positions:
                action = self._create_highlight_action(
                    positions=positions,
                    highlight_type=highlight_type,
                    auto_clear=auto_clear,
                    message=message,
                )
                actions.append(action)

            # 处理关键词高亮
            elif keywords and content:
                keyword_positions = self._find_keyword_positions(keywords, content)
                if keyword_positions:
                    action = self._create_highlight_action(
                        positions=keyword_positions,
                        highlight_type=highlight_type,
                        auto_clear=auto_clear,
                        message=message,
                    )
                    actions.append(action)

            return SkillResult.ok(
                data={
                    "actions": actions,
                    "count": len(actions),
                },
                metadata={
                    "highlight_type": highlight_type,
                    "auto_clear": auto_clear,
                },
            )

        except Exception as e:
            logger.error(f"Highlight generation failed: {e}", exc_info=True)
            return SkillResult.fail(f"高亮生成失败: {e}")

    def _create_highlight_action(
        self,
        positions: list[dict[str, int]],
        highlight_type: str,
        auto_clear: int,
        message: str | None,
    ) -> dict[str, Any]:
        """
        创建高亮动作

        Args:
            positions: 位置列表
            highlight_type: 高亮类型
            auto_clear: 自动清除时间
            message: 提示信息

        Returns:
            高亮动作
        """
        style = HIGHLIGHT_TYPES.get(highlight_type, HIGHLIGHT_TYPES["info"])

        action = {
            "id": str(uuid.uuid4()),
            "type": "highlight",
            "params": {
                "positions": positions,
                "highlight_type": highlight_type,
                "style": style,
                "auto_clear": auto_clear * 1000 if auto_clear > 0 else 0,
            },
            "priority": 2,
        }

        if message:
            action["params"]["message"] = message
            action["params"]["tooltip"] = message

        return action

    def _find_keyword_positions(
        self,
        keywords: list[str],
        content: str,
    ) -> list[dict[str, int]]:
        """
        查找关键词位置

        Args:
            keywords: 关键词列表
            content: 文档内容

        Returns:
            位置列表
        """
        positions = []
        lines = content.split("\n")

        for keyword in keywords:
            pattern = re.compile(re.escape(keyword))

            for line_num, line in enumerate(lines):
                for match in pattern.finditer(line):
                    positions.append({
                        "line": line_num,
                        "start": match.start(),
                        "end": match.end(),
                        "keyword": keyword,
                    })

        return positions

    def get_style(self, highlight_type: str) -> dict[str, str]:
        """
        获取高亮样式

        Args:
            highlight_type: 高亮类型

        Returns:
            样式配置
        """
        return HIGHLIGHT_TYPES.get(highlight_type, HIGHLIGHT_TYPES["info"])


class MockHighlighterSkill(HighlighterSkill):
    """
    模拟高亮技能（用于测试）
    """
    pass


# 便捷函数
async def highlight_positions(
    positions: list[dict[str, int]],
    highlight_type: str = "info",
    **kwargs: Any,
) -> SkillResult:
    """
    高亮指定位置的便捷函数

    Args:
        positions: 位置列表
        highlight_type: 高亮类型
        **kwargs: 其他参数

    Returns:
        高亮指令
    """
    skill = HighlighterSkill()
    return await skill.execute(
        positions=positions,
        highlight_type=highlight_type,
        **kwargs,
    )


async def highlight_keywords(
    keywords: list[str],
    content: str,
    highlight_type: str = "info",
    **kwargs: Any,
) -> SkillResult:
    """
    高亮关键词的便捷函数

    Args:
        keywords: 关键词列表
        content: 文档内容
        highlight_type: 高亮类型
        **kwargs: 其他参数

    Returns:
        高亮指令
    """
    skill = HighlighterSkill()
    return await skill.execute(
        keywords=keywords,
        content=content,
        highlight_type=highlight_type,
        **kwargs,
    )


async def highlight_error(
    line: int,
    message: str,
    start: int = 0,
    end: int = -1,
    **kwargs: Any,
) -> SkillResult:
    """
    高亮错误的便捷函数

    Args:
        line: 行号
        message: 错误信息
        start: 起始位置
        end: 结束位置
        **kwargs: 其他参数

    Returns:
        高亮指令
    """
    skill = HighlighterSkill()
    return await skill.execute(
        positions=[{"line": line, "start": start, "end": end}],
        highlight_type="error",
        message=message,
        **kwargs,
    )


async def highlight_warning(
    line: int,
    message: str,
    start: int = 0,
    end: int = -1,
    **kwargs: Any,
) -> SkillResult:
    """
    高亮警告的便捷函数

    Args:
        line: 行号
        message: 警告信息
        start: 起始位置
        end: 结束位置
        **kwargs: 其他参数

    Returns:
        高亮指令
    """
    skill = HighlighterSkill()
    return await skill.execute(
        positions=[{"line": line, "start": start, "end": end}],
        highlight_type="warning",
        message=message,
        **kwargs,
    )


# 导出
__all__ = [
    "HighlighterSkill",
    "MockHighlighterSkill",
    "highlight_positions",
    "highlight_keywords",
    "highlight_error",
    "highlight_warning",
    "HIGHLIGHT_TYPES",
]
