#!/usr/bin/env python3
"""Validate n8n workflow JSON structure.

Checks:
1. Valid JSON
2. Required top-level fields (nodes, connections)
3. Nodes have required fields (id, name, type, position, parameters)
4. Connections reference existing nodes
5. No connections to non-existent nodes
6. Common mistake detection (hardcoded credentials, missing error handling hints)

Usage:
    python validate_n8n.py <workflow.json>
"""

import json
import sys
from pathlib import Path


def validate_workflow(filepath: str) -> list[str]:
    issues: list[str] = []
    warnings: list[str] = []

    # 1. Valid JSON
    try:
        with open(filepath, encoding='utf-8') as f:
            wf = json.load(f)
    except json.JSONDecodeError as e:
        return [f"JSON 解析失败: {e}"]
    except FileNotFoundError:
        return [f"文件不存在: {filepath}"]

    # 2. Top-level fields
    if 'nodes' not in wf:
        issues.append("缺少 'nodes' 字段")
        return issues
    if 'connections' not in wf:
        issues.append("缺少 'connections' 字段")

    nodes = wf.get('nodes', [])
    connections = wf.get('connections', {})

    if not isinstance(nodes, list):
        issues.append("'nodes' 必须是数组")
        return issues

    # 3. Node validation
    node_names = set()
    node_ids = set()

    for i, node in enumerate(nodes):
        if not isinstance(node, dict):
            issues.append(f"nodes[{i}] 不是对象")
            continue

        node_id = node.get('id')
        node_name = node.get('name', f'节点{i}')

        if not node_id:
            issues.append(f"nodes[{i}] ({node_name}): 缺少 'id'")
            continue

        if 'name' not in node:
            issues.append(f"nodes[{i}] (id={node_id}): 缺少 'name'")
        if 'type' not in node:
            issues.append(f"nodes[{i}] ({node_name}): 缺少 'type'")
        if 'position' not in node:
            issues.append(f"nodes[{i}] ({node_name}): 缺少 'position'")
        if 'parameters' not in node:
            issues.append(f"nodes[{i}] ({node_name}): 缺少 'parameters'")

        node_names.add(node.get('name', ''))
        node_ids.add(node_id)

        # Check for common issues
        params = node.get('parameters', {})

        # Hardcoded credentials check
        for key, val in params.items():
            if isinstance(val, str):
                lower_val = val.lower()
                lower_key = key.lower()
                if any(kw in lower_key for kw in ['key', 'token', 'secret', 'password', 'api']):
                    if val and not val.startswith('{{') and not val.startswith('$env'):
                        warnings.append(
                            f"nodes[{i}] ({node_name}): "
                            f"参数 '{key}' 疑似硬编码凭据，建议用 $env.VAR 或 {{}} 表达式"
                        )

        # Missing error handling for external calls
        if node.get('type') in (
            'n8n-nodes-base.httpRequest',
            'n8n-nodes-base.emailSend',
        ):
            options = params.get('options', {})
            if not options.get('retryOnFail'):
                warnings.append(
                    f"nodes[{i}] ({node_name}): "
                    f"外部调用未启用重试 (retryOnFail)，建议开启"
                )

        # Default node name
        if node_name.startswith(('HTTP Request', 'Set', 'Webhook', 'Code', 'Function')):
            if node_name == node.get('type', '').split('.')[-1]:
                warnings.append(
                    f"nodes[{i}] ({node_name}): 使用默认名称，建议改为语义化名称"
                )

    # 4. Connection validation
    for source_name, source_connections in connections.items():
        if source_name not in node_names:
            issues.append(f"connections: 源节点 '{source_name}' 在 nodes 中不存在")

        if not isinstance(source_connections, dict):
            continue

        for output_type, targets in source_connections.items():
            if not isinstance(targets, list):
                continue
            for target_list in targets:
                if not isinstance(target_list, list):
                    continue
                for target in target_list:
                    if isinstance(target, dict):
                        target_name = target.get('node', '')
                        if target_name and target_name not in node_names:
                            issues.append(
                                f"connections: 目标节点 '{target_name}' "
                                f"(来自 '{source_name}') 在 nodes 中不存在"
                            )

    # 5. Unconnected nodes
    connected = set()
    for source_name, source_connections in connections.items():
        connected.add(source_name)
        for targets in source_connections.values():
            for target_list in targets:
                for target in target_list:
                    if isinstance(target, dict) and target.get('node'):
                        connected.add(target['node'])

    for name in node_names:
        if name not in connected:
            warnings.append(f"节点 '{name}' 未连接任何其他节点")

    # Report
    all_issues = [f"[ERROR] {i}" for i in issues] + [f"[WARN]  {w}" for w in warnings]

    if not all_issues:
        all_issues.append("验证通过，没有发现问题。")

    return all_issues


def main():
    if len(sys.argv) < 2:
        print("用法: python validate_n8n.py <workflow.json>")
        sys.exit(1)

    filepath = sys.argv[1]
    results = validate_workflow(filepath)
    for line in results:
        print(line)

    errors = sum(1 for r in results if r.startswith('[ERROR]'))
    if errors > 0:
        sys.exit(1)


if __name__ == '__main__':
    main()
