"""Debug utilities for LangChain/LlamaIndex agents."""
import time
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class LLMCall:
    """Record of a single LLM call."""
    timestamp: datetime
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: float
    model: str
    temperature: float
    prompt_preview: str
    response_preview: str

@dataclass
class ToolInvocation:
    """Record of a single tool invocation."""
    timestamp: datetime
    tool_name: str
    inputs: Dict[str, Any]
    outputs: Any
    latency_ms: float
    success: bool
    error: Optional[str] = None

@dataclass
class AgentDebugSession:
    """Complete agent debug session data."""
    scenario: str
    start_time: datetime
    end_time: Optional[datetime] = None
    llm_calls: List[LLMCall] = field(default_factory=list)
    tool_invocations: List[ToolInvocation] = field(default_factory=list)
    final_output: Optional[str] = None
    
    @property
    def duration_ms(self) -> float:
        """Calculate total duration in milliseconds."""
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds() * 1000
        return 0
    
    @property
    def total_tokens(self) -> int:
        """Calculate total tokens used."""
        return sum(call.total_tokens for call in self.llm_calls)
    
    @property
    def estimated_cost(self) -> float:
        """Estimate cost based on token usage (GPT-4 pricing)."""
        prompt_cost = sum(call.prompt_tokens for call in self.llm_calls) * 0.03 / 1000
        completion_cost = sum(call.completion_tokens for call in self.llm_calls) * 0.06 / 1000
        return prompt_cost + completion_cost


class AgentDebugger:
    """Debug utility for LangChain/LlamaIndex agents."""
    
    def __init__(self, log_file: str = "agent_debug.log"):
        """Initialize debugger with logging configuration."""
        self.session: Optional[AgentDebugSession] = None
        self.logger = logging.getLogger("agent_debugger")
        self.logger.setLevel(logging.DEBUG)
        
        # File handler
        fh = logging.FileHandler(log_file)
        fh.setLevel(logging.DEBUG)
        
        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        fh.setFormatter(formatter)
        ch.setFormatter(formatter)
        
        self.logger.addHandler(fh)
        self.logger.addHandler(ch)
    
    def start_session(self, scenario: str):
        """Start a new debug session."""
        self.session = AgentDebugSession(
            scenario=scenario,
            start_time=datetime.now()
        )
        self.logger.info(f"Started debug session: {scenario}")
    
    def record_llm_call(
        self,
        prompt: str,
        response: str,
        prompt_tokens: int,
        completion_tokens: int,
        latency_ms: float,
        model: str,
        temperature: float
    ):
        """Record an LLM call."""
        if not self.session:
            raise RuntimeError("No active debug session")
        
        call = LLMCall(
            timestamp=datetime.now(),
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            latency_ms=latency_ms,
            model=model,
            temperature=temperature,
            prompt_preview=prompt[:200] + "..." if len(prompt) > 200 else prompt,
            response_preview=response[:200] + "..." if len(response) > 200 else response
        )
        
        self.session.llm_calls.append(call)
        self.logger.debug(
            f"LLM Call: {model} | {call.total_tokens} tokens | {latency_ms:.0f}ms"
        )
    
    def record_tool_invocation(
        self,
        tool_name: str,
        inputs: Dict[str, Any],
        outputs: Any,
        latency_ms: float,
        success: bool,
        error: Optional[str] = None
    ):
        """Record a tool invocation."""
        if not self.session:
            raise RuntimeError("No active debug session")
        
        invocation = ToolInvocation(
            timestamp=datetime.now(),
            tool_name=tool_name,
            inputs=inputs,
            outputs=outputs,
            latency_ms=latency_ms,
            success=success,
            error=error
        )
        
        self.session.tool_invocations.append(invocation)
        
        status = "✓" if success else "✗"
        self.logger.debug(
            f"Tool {status}: {tool_name} | {latency_ms:.0f}ms"
        )
        if error:
            self.logger.error(f"Tool Error: {error}")
    
    def end_session(self, final_output: str) -> AgentDebugSession:
        """End debug session and return results."""
        if not self.session:
            raise RuntimeError("No active debug session")
        
        self.session.end_time = datetime.now()
        self.session.final_output = final_output
        
        self.logger.info(
            f"Session completed: {self.session.duration_ms:.0f}ms | "
            f"{self.session.total_tokens} tokens | "
            f"${self.session.estimated_cost:.4f}"
        )
        
        return self.session
    
    def generate_report(self) -> str:
        """Generate markdown debug report."""
        if not self.session:
            raise RuntimeError("No active debug session")
        
        report = f"""# Agent Debug Report: {self.session.scenario}

## Execution Summary
- **Total Duration**: {self.session.duration_ms:.0f}ms
- **LLM Calls**: {len(self.session.llm_calls)}
- **Tool Invocations**: {len(self.session.tool_invocations)}
- **Total Tokens**: {self.session.total_tokens:,}
- **Estimated Cost**: ${self.session.estimated_cost:.4f}

## Execution Trace
"""
        
        # Interleave LLM calls and tool invocations by timestamp
        events = []
        for i, call in enumerate(self.session.llm_calls, 1):
            events.append(("llm", i, call))
        for i, inv in enumerate(self.session.tool_invocations, 1):
            events.append(("tool", i, inv))
        
        events.sort(key=lambda x: x[2].timestamp)
        
        for event_type, idx, event in events:
            if event_type == "llm":
                report += f"\n### LLM Call {idx}\n"
                report += f"- **Duration**: {event.latency_ms:.0f}ms\n"
                report += f"- **Tokens**: {event.total_tokens} ({event.prompt_tokens} prompt + {event.completion_tokens} completion)\n"
                report += f"- **Model**: {event.model} (temp={event.temperature})\n"
                report += f"- **Prompt Preview**: {event.prompt_preview}\n"
                report += f"- **Response Preview**: {event.response_preview}\n"
            else:
                report += f"\n### Tool Invocation {idx}: {event.tool_name}\n"
                report += f"- **Status**: {'✓ Success' if event.success else '✗ Failed'}\n"
                report += f"- **Duration**: {event.latency_ms:.0f}ms\n"
                report += f"- **Inputs**: `{event.inputs}`\n"
                report += f"- **Outputs**: `{event.outputs}`\n"
                if event.error:
                    report += f"- **Error**: {event.error}\n"
        
        # Tool performance summary
        report += "\n## Tool Performance\n\n"
        report += "| Tool | Calls | Success Rate | Avg Latency |\n"
        report += "|------|-------|--------------|-------------|\n"
        
        tool_stats = {}
        for inv in self.session.tool_invocations:
            if inv.tool_name not in tool_stats:
                tool_stats[inv.tool_name] = {"calls": 0, "successes": 0, "latency": []}
            tool_stats[inv.tool_name]["calls"] += 1
            if inv.success:
                tool_stats[inv.tool_name]["successes"] += 1
            tool_stats[inv.tool_name]["latency"].append(inv.latency_ms)
        
        for tool_name, stats in tool_stats.items():
            success_rate = (stats["successes"] / stats["calls"]) * 100
            avg_latency = sum(stats["latency"]) / len(stats["latency"])
            report += f"| {tool_name} | {stats['calls']} | {success_rate:.0f}% | {avg_latency:.0f}ms |\n"
        
        report += f"\n## Final Output\n\n{self.session.final_output}\n"
        
        return report


# Example usage with LangChain
def debug_langchain_agent():
    """Example of debugging a LangChain agent."""
    from langchain.agents import AgentExecutor, create_openai_functions_agent
    from langchain_openai import ChatOpenAI
    from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain.tools import tool
    
    # Initialize debugger
    debugger = AgentDebugger("agent_debug.log")
    
    # Define tools
    @tool
    def get_user_data(user_id: str) -> dict:
        """Retrieve user data from database."""
        time.sleep(0.3)  # Simulate DB query
        return {"user_id": user_id, "name": "John Doe", "email": "john@example.com"}
    
    # Create agent
    llm = ChatOpenAI(model="gpt-4", temperature=0)
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a helpful assistant."),
        ("user", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad")
    ])
    
    agent = create_openai_functions_agent(llm, [get_user_data], prompt)
    agent_executor = AgentExecutor(agent=agent, tools=[get_user_data], verbose=True)
    
    # Start debug session
    debugger.start_session("Get user info")
    
    # Run agent (with manual instrumentation for demonstration)
    # In practice, use LangChain callbacks for automatic instrumentation
    result = agent_executor.invoke({"input": "Get info for user 123"})
    
    # Record example LLM call (would be automatic with callbacks)
    debugger.record_llm_call(
        prompt="Get info for user 123",
        response="I'll use get_user_data tool",
        prompt_tokens=50,
        completion_tokens=20,
        latency_ms=800,
        model="gpt-4",
        temperature=0
    )
    
    # Record example tool invocation
    debugger.record_tool_invocation(
        tool_name="get_user_data",
        inputs={"user_id": "123"},
        outputs={"user_id": "123", "name": "John Doe", "email": "john@example.com"},
        latency_ms=300,
        success=True
    )
    
    # End session
    session = debugger.end_session(result["output"])
    
    # Generate report
    report = debugger.generate_report()
    print(report)
    
    with open("agent_debug_report.md", "w") as f:
        f.write(report)


if __name__ == "__main__":
    debug_langchain_agent()
