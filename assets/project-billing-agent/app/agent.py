import logging
from dataclasses import dataclass
from typing import AsyncGenerator, Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from opentelemetry import trace
from sap_cloud_sdk.agent_decorators import agent_config, agent_model, prompt_section

from mcp_tools import get_mcp_tools

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

# ── Decorator declarations (exactly 3) ───────────────────────────────────────

@agent_model(
    key="config.model",
    label="LLM Model",
    description="The language model powering this agent",
)
def get_model_name() -> str:
    return "sap/anthropic--claude-4.5-sonnet"


@agent_config(
    key="config.temperature",
    label="LLM Temperature",
    description="Controls randomness of responses (0.0 = deterministic, 1.0 = creative)",
)
def get_temperature() -> float:
    return 0.0


@prompt_section(
    key="prompts.system",
    label="System Prompt",
    description="The full system prompt defining the agent's role and behavior",
    validation={"format": "markdown", "max_length": 5000},
)
def get_system_prompt() -> str:
    return (
        "You are an AI agent that checks for due project billing elements in SAP S/4HANA "
        "and creates project billing requests and preliminary invoices for the approval phase.\n\n"
        "## Instructions\n"
        "1. Call get_due_billing_elements to retrieve all project billing elements due on or before today.\n"
        "2. For each due element:\n"
        "   a. Call create_billing_request to create a project billing request.\n"
        "   b. Call create_billing_document_request with the returned UUID.\n"
        "   c. Call create_preliminary_invoice with the billing document request ID.\n"
        "   d. Call submit_for_approval with the preliminary billing document ID.\n"
        "3. Skip elements that already have an open billing request.\n"
        "4. On individual item failure: log the error and continue with remaining items.\n"
        "5. Always set $top=100 on all list operations to prevent context overflow.\n"
        "6. Never hallucinate data — use only data returned by tools.\n"
        "7. Return a structured summary: total items found, billing requests created, "
        "preliminary invoices created, submitted for approval, and errors."
    )


# ── Agent ─────────────────────────────────────────────────────────────────────

@dataclass
class AgentResponse:
    status: Literal["input_required", "completed", "error"]
    message: str


class SampleAgent:
    SUPPORTED_CONTENT_TYPES = ["text", "text/plain"]

    def __init__(self):
        from langchain_litellm import ChatLiteLLM
        self.llm = ChatLiteLLM(model=get_model_name(), temperature=get_temperature())
        self._graph = None

    def _build_graph(self, tools):
        llm_with_tools = self.llm.bind_tools(tools)
        tool_node = ToolNode(tools)

        def should_continue(state: MessagesState) -> Literal["tools", "__end__"]:
            last = state["messages"][-1]
            if hasattr(last, "tool_calls") and last.tool_calls:
                return "tools"
            return "__end__"

        async def call_model(state: MessagesState):
            response = await llm_with_tools.ainvoke(state["messages"])
            return {"messages": [response]}

        builder = StateGraph(MessagesState)
        builder.add_node("model", call_model)
        builder.add_node("tools", tool_node)
        builder.add_edge(START, "model")
        builder.add_conditional_edges(
            "model", should_continue, {"tools": "tools", "__end__": END}
        )
        builder.add_edge("tools", "model")
        return builder.compile()

    async def _get_graph(self):
        if self._graph is None:
            tools = await get_mcp_tools()
            logger.info(
                "Building graph with %d tool(s): %s", len(tools), [t.name for t in tools]
            )
            self._graph = self._build_graph(tools)
        return self._graph

    @tracer.start_as_current_span("project_billing_agent.run")
    async def _run_agent(self, query: str) -> str:
        """
        Core business logic — instrumented helper extracted from stream/invoke
        so that OpenTelemetry spans are never used inside async generators.
        """
        span = trace.get_current_span()
        try:
            messages = [
                SystemMessage(content=get_system_prompt()),
                HumanMessage(content=query),
            ]
            graph = await self._get_graph()
            result = await graph.ainvoke({"messages": messages})
            response = result["messages"][-1].content

            # M5 — run completed
            logger.info("M5.achieved: run complete")
            span.set_attribute("milestone", "M5.achieved")
            return response

        except Exception as exc:
            logger.error("M5.missed: agent run did not complete successfully: %s", exc)
            span.set_attribute("milestone", "M5.missed")
            span.record_exception(exc)
            raise

    async def stream(self, query: str, context_id: str) -> AsyncGenerator[dict, None]:
        yield {
            "is_task_complete": False,
            "require_user_input": False,
            "content": "Processing...",
        }
        try:
            response = await self._run_agent(query)
            yield {
                "is_task_complete": True,
                "require_user_input": False,
                "content": response,
            }
        except Exception:
            logger.error("stream() failed", exc_info=True)
            raise

    async def invoke(self, query: str, context_id: str) -> AgentResponse:
        try:
            response = await self._run_agent(query)
            return AgentResponse(status="completed", message=response)
        except Exception:
            logger.error("invoke() failed", exc_info=True)
            raise
