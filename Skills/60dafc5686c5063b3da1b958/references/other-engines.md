# Airflow / Prefect / 其他引擎参考

## Airflow

### 基本 DAG 结构

```python
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.operators.email import EmailOperator
from airflow.operators.http_operator import SimpleHttpOperator

default_args = {
    'owner': 'data-team',
    'retries': 3,
    'retry_delay': timedelta(minutes=5),
    'start_date': datetime(2026, 1, 1),
    'email_on_failure': True,
    'email': ['alerts@example.com'],
}

with DAG(
    dag_id='my_data_pipeline',
    default_args=default_args,
    description='数据管道：采集→清洗→入库→通知',
    schedule='0 6 * * *',  # 每天早上6点
    catchup=False,
    tags=['data', 'etl'],
) as dag:

    extract = PythonOperator(
        task_id='extract_data',
        python_callable=extract_from_api,
        op_kwargs={'endpoint': 'https://api.example.com/data'},
    )

    transform = PythonOperator(
        task_id='transform_data',
        python_callable=clean_and_enrich,
    )

    load = BashOperator(
        task_id='load_to_db',
        bash_command='psql -d mydb -c "COPY data FROM \'/tmp/cleaned.csv\'"',
    )

    notify = EmailOperator(
        task_id='send_notification',
        to='team@example.com',
        subject='数据管道完成',
        html_content='今日数据已入库，共 {{ ti.xcom_pull("load_to_db") }} 条',
    )

    extract >> transform >> load >> notify
```

### 常用 Operator

| Operator | 用途 |
|----------|------|
| `PythonOperator` | 执行 Python 函数 |
| `BashOperator` | 执行 Shell 命令 |
| `EmailOperator` | 发送邮件 |
| `SimpleHttpOperator` | 调用 HTTP API |
| `PostgresOperator` | 执行 SQL（PostgreSQL） |
| `S3FileTransformOperator` | S3 文件操作 |
| `DockerOperator` | 在 Docker 中运行任务 |
| `KubernetesPodOperator` | 在 K8s Pod 中运行 |
| `BranchPythonOperator` | 条件分支 |
| `TriggerDagRunOperator` | 触发其他 DAG |

### 最佳实践

1. **幂等任务**：每个 task 可重跑
2. **start_date 用固定日期**：不要用 `datetime.now()`
3. **小 DAG**：每个 DAG 职责单一
4. **catchup=False**：历史任务回溯通常不需要
5. **XCom 传小数据**：task 间传递少量数据（<48KB），大量数据用外部存储

---

## Prefect

### 基本 Flow 结构 (Prefect 2.x)

```python
from prefect import flow, task
from prefect.tasks import task_input_hash
from datetime import timedelta

@task(
    retries=3,
    retry_delay_seconds=60,
    cache_key_fn=task_input_hash,
    cache_expiration=timedelta(hours=1),
)
def extract_data(api_url: str) -> list[dict]:
    import requests
    resp = requests.get(api_url, timeout=30)
    resp.raise_for_status()
    return resp.json()

@task
def transform_data(raw_data: list[dict]) -> list[dict]:
    cleaned = []
    for item in raw_data:
        cleaned.append({
            'id': item['id'],
            'name': item['name'].strip(),
            'price': float(item.get('price', 0)),
        })
    return cleaned

@task
def load_to_db(records: list[dict], db_url: str) -> int:
    from sqlalchemy import create_engine
    engine = create_engine(db_url)
    count = 0
    with engine.begin() as conn:
        for record in records:
            conn.execute("INSERT INTO products VALUES (:id, :name, :price)", record)
            count += 1
    return count

@flow(name="每日数据管道", log_prints=True)
def data_pipeline(api_url: str = "https://api.example.com/data",
                  db_url: str = "postgresql://localhost/mydb"):
    raw = extract_data(api_url)
    cleaned = transform_data(raw)
    count = load_to_db(cleaned, db_url)
    print(f"本次入库 {count} 条记录")

if __name__ == "__main__":
    data_pipeline()
```

### Prefect vs Airflow 选择

| 场景 | 推荐 |
|------|------|
| 传统数据仓库定时 ETL | Airflow |
| 需要动态 DAG / 参数化 pipeline | Prefect |
| ML pipeline / 实验性任务 | Prefect |
| 企业级调度 + 丰富 UI | Airflow |
| 轻量部署 + 简单上手 | Prefect |

### Prefect 部署

```bash
# 本地运行
python my_flow.py

# 部署到 Prefect Cloud / Server
prefect deployment build my_flow.py:data_pipeline \
  --name "每日管道" \
  --schedule "0 6 * * *" \
  --apply
```

---

## 其他引擎速览

### Dagster
- Python 资产模型，关注数据而非任务
- 适合数据平台团队
- 基本单元是 `@asset` 而非 `task`

### Kestra
- YAML 定义工作流，声明式配置
- 类似 n8n 的文本配置体验
- 适合需要版本控制工作流的团队

### Argo Workflows
- Kubernetes 原生
- YAML 定义，每个步骤是一个容器
- 适合微服务和 CI/CD 场景

用户如果提到这些引擎，按以下方式处理：
- 确认引擎名称和版本
- 用 WebSearch 查阅最新文档
- 基于用户需求生成对应格式的工作流
