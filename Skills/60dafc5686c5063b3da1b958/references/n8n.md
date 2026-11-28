# n8n 工作流参考

## 工作流 JSON 结构

n8n 工作流是 JSON 文件，顶层结构：

```json
{
  "name": "工作流名称",
  "nodes": [...],
  "connections": {...},
  "settings": {...},
  "staticData": null,
  "versionId": "uuid"
}
```

## 核心概念

### 节点 (nodes)

每个节点是一个处理单元。关键字段：

```json
{
  "parameters": {},  // 节点配置参数
  "id": "uuid",
  "name": "节点名称(应语义化)",
  "type": "n8n-nodes-base.httpRequest",  // 节点类型
  "typeVersion": 4.2,
  "position": [x, y]  // 画布位置
}
```

### 连接 (connections)

```json
{
  "源节点名": {
    "main": [
      [{ "node": "目标节点名", "type": "main", "index": 0 }]
    ]
  }
}
```

## 常用节点类型

### 触发器

| type | 说明 | 关键参数 |
|------|------|----------|
| `n8n-nodes-base.webhook` | Webhook 接收 | `httpMethod`, `path`, `responseMode` |
| `n8n-nodes-base.scheduleTrigger` | 定时触发 | `rule` (cron 表达式) |
| `n8n-nodes-base.manualTrigger` | 手动触发 | 无特殊参数 |
| `n8n-nodes-base.formTrigger` | 表单提交触发 | `formFields` |

### 数据处理

| type | 说明 | 关键参数 |
|------|------|----------|
| `n8n-nodes-base.set` | 设置/修改字段 | `values` (键值对，值可用表达式) |
| `n8n-nodes-base.filter` | 条件过滤 | `conditions` |
| `n8n-nodes-base.switch` | 多分支路由 | `dataProperty`, `rules` |
| `n8n-nodes-base.merge` | 合并数据流 | `mode` (combine/mergeByKey) |
| `n8n-nodes-base.splitInBatches` | 分批处理 | `batchSize` |
| `n8n-nodes-base.code` | 自定义 JS 代码 | `jsCode` |
| `n8n-nodes-base.function` | 自定义 JS（旧版） | `functionCode` |
| `n8n-nodes-base.limit` | 限制条数 | `maxItems` |

### 通信

| type | 说明 | 关键参数 |
|------|------|----------|
| `n8n-nodes-base.httpRequest` | HTTP 调用 | `url`, `method`, `authentication`, `sendBody`, `options` |
| `n8n-nodes-base.emailSend` | 发送邮件 | `fromEmail`, `toEmail`, `subject`, `text` |
| `n8n-nodes-base.slack` | Slack 消息 | `channel`, `text`, `authentication` |
| `n8n-nodes-base.telegram` | Telegram 消息 | `chatId`, `text` |
| `n8n-nodes-base.discord` | Discord 消息 | `webhookUrl`, `content` |

### 流程控制

| type | 说明 |
|------|------|
| `n8n-nodes-base.errorTrigger` | 捕获上游错误 |
| `n8n-nodes-base.executeWorkflow` | 调用子工作流 |
| `n8n-nodes-base.wait` | 等待指定时间 |
| `n8n-nodes-base.loop` | 循环（n8n 中通常用 splitInBatches） |
| `n8n-nodes-base.stickyNote` | 便签注释 |

## 表达式语法

n8n 用双大括号引用数据：

```
// 引用上一节点的输出
{{ $json.field_name }}

// 引用节点参数
{{ $('NodeName').item.json.field_name }}

// 引用工作流静态数据
{{ $workflow.name }}

// 引用环境变量
{{ $env.MY_VAR }}

// 条件判断
{{ $json.status === 'done' ? '是' : '否' }}

// 日期格式化
{{ $now.format('YYYY-MM-DD') }}

// 数学运算
{{ $json.price * $json.quantity }}
```

如果节点参数需要表达式，使用 `=` 前缀：
```json
"parameters": {
  "url": "=https://api.example.com/users/{{ $json.userId }}"
}
```

## 错误处理

### 方案一：Error Trigger 节点

在可能失败的节点后面连接 Error Trigger，出错时走错误分支：

```
[正常流程] → [可能失败的节点] → [后续处理]
                    ↓ (on error)
              [Error Trigger] → [错误通知/日志]
```

### 方案二：节点级重试

在 HTTP Request 等节点的 `options` 中设置：
```json
"options": {
  "retryOnFail": true,
  "maxTries": 3,
  "waitBetweenTries": 5000
}
```

### 方案三：Code 节点 try-catch

```javascript
try {
  const result = await $http.get('https://api.example.com/data');
  return { success: true, data: result };
} catch (error) {
  return { success: false, error: error.message };
}
```

## 最佳实践

1. **节点命名**：每个节点改名体现功能，不用默认名 "HTTP Request1"
2. **环境变量**：API Key、URL 等用 `$env.VAR_NAME` 引用，不硬编码
3. **Note 节点**：在关键分支处加注释说明逻辑
4. **分页处理**：API 调用注意分页，用 Loop 或 splitInBatches 处理
5. **Webhook 响应**：Webhook 触发时及时返回 200，用 `responseMode: "responseNode"` 异步处理
6. **版本兼容**：标签中标注最低 n8n 版本

## 凭证引用

凭证不在 JSON 中保存，在节点中通过 `credentials` 字段引用：

```json
{
  "parameters": {
    "authentication": "genericCredentialType",
    "genericAuthType": "httpBasicAuth"
  },
  "credentials": {
    "httpBasicAuth": {
      "id": "CREDENTIAL_ID",
      "name": "我的 API 凭证"
    }
  }
}
```

生成时，凭证留空或标注 `{{请替换为你的凭证}}`。
