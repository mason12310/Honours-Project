---
name: 'agent-debugging'
description: 'Debug LangChain/LlamaIndex agents with trace analysis and prompt inspection'
argument-hint: '[agent file path] [test scenario]'
user-invocable: true
---

# Agent Debugging Skill

Comprehensive debugging workflow for LangChain and LlamaIndex agents with trace analysis, prompt inspection, and performance profiling.

## Workflow Steps

### Step 1: Analyze Agent Configuration
- Load agent file: `${input:agentFile:src/agents/}`
- Parse agent definition (tools, prompts, memory)
- Validate configuration completeness
- Check model parameters (temperature, max_tokens, etc.)

### Step 2: Inspect Agent Traces
- Enable debug logging for LangChain/LlamaIndex
- Run test scenario with tracing enabled
- Capture all LLM calls, tool invocations, and decisions
- Analyze execution flow and timing

### Step 3: Examine Prompts
- Extract all prompts sent to LLM
- Check for:
  - Clarity and specificity
  - Context window usage
  - System vs user message balance
  - Tool descriptions completeness

### Step 4: Profile Performance
- Measure token usage per call
- Track API latency
- Identify bottlenecks (slow tools, redundant calls)
- Calculate cost per execution

### Step 5: Test Tool Execution
- Validate each tool individually
- Check input/output schemas
- Test error handling
- Verify tool descriptions match behavior

### Step 6: Generate Debug Report
Create comprehensive report with:
- **Execution Summary**: Total time, LLM calls, tool invocations
- **Prompt Analysis**: Token counts, clarity issues
- **Tool Performance**: Success/failure rates, latency
- **Recommendations**: Specific improvements

## Usage

Debug an agent with test scenario:
```
/agent-debugging src/agents/customer_support.py "Handle refund request"
```

## Debug Configuration

Create `debug_config.py` for tracing:
```python
import logging
from langchain.callbacks import StdOutCallbackHandler
from langchain.globals import set_debug, set_verbose

# Enable debugging
set_debug(True)
set_verbose(True)

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('agent_debug.log'),
        logging.StreamHandler()
    ]
)
```

## Agent Debugging Checklist

### ✓ Configuration Issues
- [ ] Model name and version correct
- [ ] API keys properly configured
- [ ] Temperature and token limits appropriate
- [ ] Tools properly registered
- [ ] Memory configuration valid

### ✓ Prompt Issues
- [ ] System prompt sets clear role and constraints
- [ ] Tool descriptions are clear and complete
- [ ] Examples provided for complex tasks
- [ ] Context window not exceeded
- [ ] Few-shot examples are relevant

### ✓ Tool Issues
- [ ] Tool inputs match expected schema
- [ ] Tool outputs are properly formatted
- [ ] Error handling is comprehensive
- [ ] Tool descriptions match actual behavior
- [ ] Tools have proper validation

### ✓ Performance Issues
- [ ] Unnecessary LLM calls identified
- [ ] Redundant tool invocations eliminated
- [ ] Caching implemented where appropriate
- [ ] Parallel execution opportunities found
- [ ] Token usage optimized

## Example Agent Debug Session

### Agent Configuration
```python
from langchain.agents import AgentExecutor, create_openai_functions_agent
from langchain_openai import ChatOpenAI
from langchain.tools import tool

@tool
def get_user_data(user_id: str) -> dict:
    """Retrieve user data from database."""
    # Tool implementation
    pass

llm = ChatOpenAI(model="gpt-4", temperature=0)
agent = create_openai_functions_agent(llm, tools=[get_user_data], prompt=prompt)
agent_executor = AgentExecutor(agent=agent, tools=[get_user_data], verbose=True)
```

### Step-by-Step Debugging

1. **Run with tracing**:
```python
from langchain.callbacks import tracing_v2_enabled

with tracing_v2_enabled(project_name="agent-debug"):
    result = agent_executor.invoke({"input": "Get info for user 123"})
```

2. **Analyze traces** at [LangSmith](https://smith.langchain.com)

3. **Inspect prompts**:
```python
# View formatted prompt
print(prompt.format(input="Get info for user 123", agent_scratchpad=""))
```

4. **Test tool individually**:
```python
# Test tool directly
result = get_user_data.invoke({"user_id": "123"})
print(f"Tool result: {result}")
```

5. **Check error handling**:
```python
# Test with invalid input
try:
    result = get_user_data.invoke({"user_id": "invalid"})
except Exception as e:
    print(f"Error handled: {e}")
```

## Common Issues and Fixes

### Issue: Agent loops indefinitely
**Symptoms**: Agent makes same tool calls repeatedly
**Debug Steps**:
- Check if tool output format matches expected schema
- Verify agent can parse tool results correctly
- Review stop conditions in agent configuration
**Fix**: Add max_iterations parameter, improve tool output formatting

### Issue: Tool not being called
**Symptoms**: Agent responds without using available tools
**Debug Steps**:
- Review tool description clarity
- Check if tool name is descriptive
- Verify input schema is clear
**Fix**: Improve tool description with examples, use more specific names

### Issue: Hallucinated tool outputs
**Symptoms**: Agent invents tool results instead of calling tool
**Debug Steps**:
- Check if tools are properly registered
- Verify agent type supports function calling
- Review prompt instructions
**Fix**: Use function-calling model (GPT-4, Claude 3), add explicit tool-usage instructions

### Issue: High latency
**Symptoms**: Agent takes too long to respond
**Debug Steps**:
- Profile each LLM call and tool invocation
- Check for sequential operations that could be parallel
- Review prompt length and complexity
**Fix**: Implement caching, parallelize tool calls, reduce prompt size

### Issue: Exceeding context window
**Symptoms**: Errors about token limits
**Debug Steps**:
- Count tokens in prompts and messages
- Review conversation history length
- Check tool descriptions size
**Fix**: Implement conversation summarization, trim tool descriptions, use smaller model

## Debug Report Template

```markdown
# Agent Debug Report: customer_support.py

## Execution Summary
- **Scenario**: Handle refund request
- **Total Duration**: 3.2s
- **LLM Calls**: 4
- **Tool Invocations**: 2
- **Total Tokens**: 1,234 (850 prompt + 384 completion)
- **Estimated Cost**: $0.025

## Execution Trace
1. **LLM Call 1** (0.8s, 450 tokens)
   - Decides to use `get_order_details` tool
   - Input: `{"order_id": "ORD-123"}`
   
2. **Tool: get_order_details** (0.3s)
   - Success: Retrieved order data
   - Output: `{"order_id": "ORD-123", "status": "delivered", "amount": 49.99}`

3. **LLM Call 2** (0.9s, 380 tokens)
   - Decides to use `process_refund` tool
   - Input: `{"order_id": "ORD-123", "reason": "defective_product"}`

4. **Tool: process_refund** (1.0s)
   - Success: Refund processed
   - Output: `{"refund_id": "REF-456", "status": "approved", "amount": 49.99}`

5. **LLM Call 3** (0.2s, 154 tokens)
   - Formulates final response

## Prompt Analysis
- **System Prompt**: 350 tokens - Clear role definition
- **Tool Descriptions**: 180 tokens - All tools well-documented
- **Conversation History**: 320 tokens - Appropriate length
- **Total Context**: 850 tokens (10% of 8K limit)

### Prompt Quality: ✓ Good
- Clear instructions and constraints
- Tool descriptions match behavior
- Examples provided for key scenarios

## Tool Performance
| Tool | Calls | Success | Avg Latency | Issues |
|------|-------|---------|-------------|--------|
| get_order_details | 1 | 100% | 300ms | None |
| process_refund | 1 | 100% | 1000ms | Slow |
| check_eligibility | 0 | N/A | N/A | Not used |

## Issues Found
1. **Slow tool: process_refund** (1.0s)
   - Consider implementing async processing
   - Add caching for eligibility checks

2. **Unused tool: check_eligibility**
   - Tool description may be unclear
   - Consider merging with get_order_details

## Recommendations
1. ✓ **Optimize process_refund tool**: Implement async refund processing to reduce latency
2. ✓ **Improve tool descriptions**: Add examples to check_eligibility description
3. ⚠ **Add caching**: Cache order details for 5 minutes to avoid redundant queries
4. ⚠ **Implement retry logic**: Add exponential backoff for tool failures
5. ℹ **Consider streaming**: Stream responses for better UX

## Cost Analysis
- **Current**: $0.025 per execution
- **Monthly (1000 executions)**: $25.00
- **Optimization potential**: 30% reduction with caching

## Next Steps
1. Implement recommended optimizations
2. Add integration tests for error scenarios
3. Set up monitoring for tool latency
4. Create runbook for common failures
```

## Integration with Testing

Add debug assertions to tests:
```python
import pytest
from langchain.callbacks import get_openai_callback

def test_agent_token_usage():
    """Test agent stays within token budget."""
    with get_openai_callback() as cb:
        result = agent_executor.invoke({"input": "Test query"})
        
        assert cb.total_tokens < 2000, "Agent exceeded token budget"
        assert cb.total_cost < 0.05, "Agent exceeded cost budget"

def test_agent_tool_usage():
    """Test agent uses appropriate tools."""
    from unittest.mock import MagicMock
    
    # Mock tools to track usage
    mock_tool = MagicMock()
    agent_executor.tools[0].func = mock_tool
    
    result = agent_executor.invoke({"input": "Get user 123"})
    
    mock_tool.assert_called_once()
```

## Best Practices
- Always test agents with tracing enabled first
- Create test scenarios covering all tools
- Monitor token usage and costs
- Implement comprehensive error handling
- Use type hints for tool inputs/outputs
- Document expected behavior clearly
- Set up alerts for performance degradation
