# Agentic Finance MCP Server — SKILL.md

## What this skill does

**Agentic Finance** exposes a Model Context Protocol (MCP) server with 13 financial planning tools. Any MCP-compatible AI agent can connect, call the tools, and provide personalized financial advice to end users.

---

## Connection Details

| Field        | Value                                                       |
|-------------|-------------------------------------------------------------|
| **Type**     | `http` (Streamable HTTP / MCP 2025-03-26)                  |
| **URL**      | `https://<your-domain>/api/mcp/agentic-finance-mcp/mcp`    |
| **Auth**     | `Authorization: Bearer <API_KEY>`                          |
| **Version**  | `2.0.0`                                                    |

> **Local development:** replace `https://<your-domain>` with `http://localhost:3000`

---

## Getting an API Key

1. Register at `https://<your-domain>/register`
2. Go to **Dashboard → API Keys → Create Key**
3. Copy the key (it is shown only once, prefix `af_sk_`)
4. Pass it as `Authorization: Bearer af_sk_<key>` on every request

---

## Connecting from popular agents

### VS Code Copilot (`.vscode/mcp.json`)
```json
{
  "servers": {
    "agentic-finance": {
      "type": "http",
      "url": "http://localhost:3000/api/mcp/agentic-finance-mcp/mcp",
      "headers": {
        "Authorization": "Bearer af_sk_YOUR_KEY_HERE"
      }
    }
  }
}
```

### Claude Desktop (`claude_desktop_config.json`)
```json
{
  "mcpServers": {
    "agentic-finance": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "http://localhost:3000/api/mcp/agentic-finance-mcp/mcp",
        "--header",
        "Authorization: Bearer af_sk_YOUR_KEY_HERE"
      ]
    }
  }
}
```

### OpenClaw / any HTTP MCP client
```
Endpoint : http://localhost:3000/api/mcp/agentic-finance-mcp/mcp
Protocol : MCP Streamable HTTP (2025-03-26 spec)
Header   : Authorization: Bearer af_sk_YOUR_KEY_HERE
```

### Cursor (`~/.cursor/mcp.json`)
```json
{
  "mcpServers": {
    "agentic-finance": {
      "url": "http://localhost:3000/api/mcp/agentic-finance-mcp/mcp",
      "headers": {
        "Authorization": "Bearer af_sk_YOUR_KEY_HERE"
      }
    }
  }
}
```

---

## Available Tools (13 total)

### Direct / Compute Tools

| Tool | Description |
|------|-------------|
| `calculateSipPlan` | Calculate required monthly SIP to reach a target corpus |
| `analyzePortfolio` | Analyze current asset allocation vs ideal benchmark |
| `taxOptimizerIndia` | Suggest 80C / 80D investments given annual income |
| `accountLookup` | Look up a user account by ID |
| `transactionSearch` | Search credit transaction history with date/amount filters |

### Workflow Tools (multi-step agentic analysis)

| Tool | Description |
|------|-------------|
| `runGoalBasedInvestment` | Goal-based plan: SIP amount + asset allocation for any target |
| `runPortfolioRebalance` | Full rebalance analysis with actionable trade recommendations |
| `runTaxPlanning` | Indian tax planning across 80C / 80D / NPS |
| `runFraudDetection` | Transaction fraud detection with risk score and classification |
| `runInvoiceReconciliation` | Invoice matching and currency normalization |
| `runPaymentApproval` | Multi-step payment approval with compliance checks |
| `runCreditReport` | Comprehensive credit report with narrative and score |
| `getWorkflowStatus` | Poll the status of a previously triggered workflow run |

---

## Credit System

Every tool call deducts credits from the user's balance (linked to the API key).

| Tier | Rate |
|------|------|
| Token cost | proportional to LLM usage |
| Platform fee | fixed per-tool surcharge |

Top up credits from **Dashboard → Credits → Buy Credits**.

---

## Typical Agent Workflow

```
1. Ask user for their financial goal / income / timeline
2. Call taxOptimizerIndia or calculateSipPlan for quick answers
3. For deeper analysis, call run_* workflow tools (they run async)
4. Poll getWorkflowStatus(runId) until status = "COMPLETED"
5. Present the workflow result to the user
```

### Example prompt for your agent system prompt
```
You have access to the Agentic Finance MCP server (agentic-finance).
Always use the financial tools to give data-backed advice.
Never guess market returns or tax rules — call the tools.
When a user mentions investment, tax, or retirement, proactively run the relevant tool.
```

---

## Security Notes

- API keys are bearer tokens — never log or expose them to end users
- Each key is tied to a single user account and can be revoked from the dashboard
- All tool calls are audited in the database (`AuditLog` table)
- Rate limiting is applied per key

---

## Self-hosting (Docker)

```bash
# Build
docker build -t agentic-finance .

# Run
docker run -p 3000:3000 \
  -e DATABASE_URL="postgresql://..." \
  -e GOOGLE_GENERATIVE_AI_API_KEY="..." \
  -e JWT_SECRET="..." \
  -e NEXT_PUBLIC_APP_URL="http://localhost:3000" \
  agentic-finance
```

See `.env.example` for the full list of environment variables.
