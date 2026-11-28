# Temporal 工作流参考

## 核心概念

Temporal 工作流由两部分组成：

- **Workflow**：编排逻辑，确定性执行，不应有副作用。负责决定做什么、调用哪些 Activity、按什么顺序。
- **Activity**：实际执行单元，可以有副作用（网络调用、数据库操作、文件 IO）。Temporal 会自动重试失败的 Activity。

## 各语言 SDK 模式

### TypeScript

```typescript
// activities.ts
import { proxyActivities } from '@temporalio/workflow';

export async function sendEmail(to: string, body: string): Promise<void> {
  // 实际调用邮件服务
}

export async function callExternalAPI(url: string, data: any): Promise<any> {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!response.ok) throw new Error(`API error: ${response.status}`);
  return response.json();
}

// workflows.ts
import { proxyActivities, sleep, log } from '@temporalio/workflow';
import type * as activities from './activities';

const { sendEmail, callExternalAPI } = proxyActivities<typeof activities>({
  startToCloseTimeout: '30 seconds',
  retry: { maximumAttempts: 3, initialInterval: '1 second' },
});

export async function orderProcessingWorkflow(order: Order): Promise<void> {
  log.info('Processing order', { orderId: order.id });

  // 步骤1：验证订单
  const validated = await validateOrder(order);

  // 步骤2：调用外部支付
  try {
    await callExternalAPI('https://payment.example.com/charge', {
      orderId: order.id,
      amount: order.total,
    });
  } catch (err) {
    // 补偿逻辑
    await sendEmail(order.email, '支付失败，订单已取消');
    throw err;
  }

  // 步骤3：发送确认邮件
  await sendEmail(order.email, `订单 ${order.id} 已确认`);
}
```

### Go

```go
package workflows

import (
    "time"
    "go.temporal.io/sdk/workflow"
)

// Activity 定义
func SendEmail(ctx context.Context, to, subject, body string) error {
    // 实际调用邮件服务
    return nil
}

func CallExternalAPI(ctx context.Context, url string, data map[string]interface{}) (map[string]interface{}, error) {
    // 实际调用
    return nil, nil
}

// Workflow 定义
func OrderProcessingWorkflow(ctx workflow.Context, order Order) error {
    logger := workflow.GetLogger(ctx)

    // 配置 Activity 选项
    ao := workflow.ActivityOptions{
        StartToCloseTimeout: 30 * time.Second,
        RetryPolicy: &temporal.RetryPolicy{
            MaximumAttempts: 3,
            InitialInterval: time.Second,
        },
    }
    ctx = workflow.WithActivityOptions(ctx, ao)

    // 步骤1：验证订单
    var validatedOrder Order
    err := workflow.ExecuteActivity(ctx, ValidateOrder, order).Get(ctx, &validatedOrder)
    if err != nil {
        return err
    }

    // 步骤2：调用支付
    paymentCtx := workflow.WithActivityOptions(ctx, workflow.ActivityOptions{
        StartToCloseTimeout: 10 * time.Second,
    })
    err = workflow.ExecuteActivity(paymentCtx, CallExternalAPI,
        "https://payment.example.com/charge",
        map[string]interface{}{"orderId": order.ID, "amount": order.Total},
    ).Get(ctx, nil)
    if err != nil {
        // 补偿：发失败通知
        _ = workflow.ExecuteActivity(ctx, SendEmail, order.Email,
            "支付失败", "订单处理失败，请重试").Get(ctx, nil)
        return err
    }

    // 步骤3：发确认邮件
    err = workflow.ExecuteActivity(ctx, SendEmail, order.Email,
        "订单确认", "您的订单已确认").Get(ctx, nil)
    return err
}
```

### Python

```python
from temporalio import workflow, activity
from datetime import timedelta

@activity.defn
async def send_email(to: str, subject: str, body: str) -> None:
    """发送邮件的 Activity"""
    # 实际邮件发送逻辑
    pass

@activity.defn
async def call_external_api(url: str, data: dict) -> dict:
    """调用外部 API 的 Activity"""
    import aiohttp
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=data) as resp:
            if resp.status >= 400:
                raise Exception(f"API error: {resp.status}")
            return await resp.json()

@workflow.defn
class OrderProcessingWorkflow:
    @workflow.run
    async def run(self, order: dict) -> None:
        # 步骤1：验证
        validated = await workflow.execute_activity(
            validate_order, order,
            start_to_close_timeout=timedelta(seconds=30),
            retry_policy=temporalio.common.RetryPolicy(maximum_attempts=3),
        )

        # 步骤2：支付
        try:
            await workflow.execute_activity(
                call_external_api,
                "https://payment.example.com/charge",
                {"order_id": order["id"], "amount": order["total"]},
                start_to_close_timeout=timedelta(seconds=10),
            )
        except Exception:
            # 补偿
            await workflow.execute_activity(
                send_email, order["email"],
                "支付失败", "请重试",
                start_to_close_timeout=timedelta(seconds=10),
            )
            raise

        # 步骤3：通知
        await workflow.execute_activity(
            send_email, order["email"],
            "订单确认", f"订单 {order['id']} 已确认",
            start_to_close_timeout=timedelta(seconds=10),
        )
```

## 关键模式

### 重试策略

```typescript
// 不重试（幂等操作不需要）
retry: { maximumAttempts: 1 }

// 线性重试
retry: {
  maximumAttempts: 5,
  initialInterval: '2 seconds',
  backoffCoefficient: 1,  // 线性
}

// 指数退避（推荐）
retry: {
  maximumAttempts: 5,
  initialInterval: '1 second',
  maximumInterval: '1 minute',
  backoffCoefficient: 2,  // 指数
}
```

### 超时设置

| 超时类型 | 含义 | 推荐值 |
|----------|------|--------|
| `startToCloseTimeout` | Activity 从开始到完成的总时间 | 根据实际操作设定 |
| `scheduleToCloseTimeout` | 从调度到完成（含排队） | startToClose + 30s |
| `heartbeatTimeout` | 心跳间隔（长任务必须） | startToClose / 3 |

### Saga 补偿事务

多步骤需要回滚时用 Saga 模式：

```typescript
export async function transferWorkflow(transfer: Transfer): Promise<void> {
  try {
    await debitAccount(transfer.from, transfer.amount);
    try {
      await creditAccount(transfer.to, transfer.amount);
    } catch (err) {
      // credit 失败，补偿 debit
      await creditAccount(transfer.from, transfer.amount);
      throw err;
    }
  } catch (err) {
    // debit 直接失败，无需补偿
    throw err;
  }
}
```

### 信号和查询 (Signal & Query)

```typescript
// 等待外部信号
import { defineSignal, defineQuery, setHandler, condition } from '@temporalio/workflow';

export const approveSignal = defineSignal('approve');
export const statusQuery = defineQuery<string>('status');

export async function approvalWorkflow(): Promise<string> {
  let approved = false;

  setHandler(approveSignal, () => { approved = true; });
  setHandler(statusQuery, () => approved ? 'approved' : 'pending');

  await condition(() => approved);
  return 'approved';
}
```

### 子工作流

将复杂流程拆分为子工作流：

```typescript
import { executeChild } from '@temporalio/workflow';

export async function mainWorkflow(data: Data): Promise<void> {
  // 并行执行子工作流
  const [result1, result2] = await Promise.all([
    executeChild(subWorkflowA, { data: data.partA }),
    executeChild(subWorkflowB, { data: data.partB }),
  ]);
  await finalizeWorkflow(result1, result2);
}
```

## 部署

### Worker 启动 (TS)

```typescript
import { Worker } from '@temporalio/worker';
import * as activities from './activities';

async function run() {
  const worker = await Worker.create({
    workflowsPath: require.resolve('./workflows'),
    activities,
    taskQueue: 'my-task-queue',
  });
  await worker.run();
}
run().catch(err => console.error(err));
```

### 环境变量
- `TEMPORAL_ADDRESS`：Temporal Server 地址（默认 localhost:7233）
- `TEMPORAL_NAMESPACE`：命名空间（默认 default）
- `TEMPORAL_TASK_QUEUE`：任务队列名

## 最佳实践

1. **Workflow 必须确定性**：不要在工作流中调用 `Date.now()`、`Math.random()` 或直接做 HTTP 请求，用 Activity
2. **Activity 幂等**：假设 Activity 可能被执行多次，做好幂等处理
3. **长 Activity 用心跳**：超过 1 分钟的 Activity 必须实现心跳
4. **避免大负载**：Workflow 和 Activity 之间传递的数据尽量小（< 256KB）
5. **设置合理的超时**：每个 Activity 都要有 startToCloseTimeout
6. **版本化 Workflow**：修改已有 Workflow 用 `patched` / `deprecatePatch`
