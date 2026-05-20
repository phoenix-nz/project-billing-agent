"""Integration test for project-billing-agent end-to-end flow."""
import asyncio
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

pytestmark = pytest.mark.usefixtures("add_agent_to_path")


@pytest.fixture
def mock_llm_response():
    """Return a canned LLM response simulating the agent's billing run summary."""
    msg = MagicMock()
    msg.content = (
        "Billing run complete.\n\n"
        "Summary:\n"
        "- Total billing elements found: 2\n"
        "- Billing requests created: 2\n"
        "- Preliminary invoices created: 2\n"
        "- Submitted for approval: 2\n"
        "- Errors: 0"
    )
    msg.tool_calls = []
    return msg


@pytest.fixture
def mock_graph(mock_llm_response):
    """Return a mock LangGraph that immediately returns the canned response."""
    graph = AsyncMock()
    graph.ainvoke = AsyncMock(
        return_value={"messages": [mock_llm_response]}
    )
    return graph


@pytest.mark.asyncio
async def test_invoke_returns_completed_status(mock_graph):
    """Agent invoke() should return a completed AgentResponse with a summary."""
    from agent import SampleAgent

    agent = SampleAgent()
    agent._graph = mock_graph

    response = await agent.invoke(
        "Check for due project billing elements and create billing requests",
        context_id="test-ctx-001",
    )

    assert response.status == "completed"
    assert "billing requests created" in response.message.lower() or "summary" in response.message.lower()


@pytest.mark.asyncio
async def test_stream_yields_processing_then_result(mock_graph):
    """Agent stream() should yield an intermediate 'Processing...' chunk then the final result."""
    from agent import SampleAgent

    agent = SampleAgent()
    agent._graph = mock_graph

    chunks = []
    async for chunk in agent.stream(
        "Check for due project billing elements",
        context_id="test-ctx-002",
    ):
        chunks.append(chunk)

    assert len(chunks) >= 2
    assert chunks[0]["is_task_complete"] is False
    assert chunks[-1]["is_task_complete"] is True
    assert len(chunks[-1]["content"]) > 0


@pytest.mark.asyncio
async def test_agent_uses_mcp_tools(monkeypatch):
    """Agent _get_graph() should call get_mcp_tools() and cache the result."""
    from agent import SampleAgent
    from langchain_core.tools import StructuredTool

    # Build a real StructuredTool stub so ToolNode accepts it
    def _noop(query: str = "") -> str:
        """No-op stub tool for testing."""
        return "{}"

    stub_tool = StructuredTool.from_function(_noop, name="GET_ProjectBillingRequest")
    tools_loaded = []

    async def fake_get_mcp_tools():
        tools_loaded.append(True)
        return [stub_tool]

    monkeypatch.setattr("agent.get_mcp_tools", fake_get_mcp_tools)

    with patch("langchain_litellm.ChatLiteLLM") as mock_llm_cls:
        mock_llm = MagicMock()
        mock_llm.bind_tools = MagicMock(return_value=mock_llm)
        mock_llm_cls.return_value = mock_llm

        agent = SampleAgent()
        agent._graph = None

        graph = await agent._get_graph()
        assert graph is not None
        assert agent._graph is not None
        assert len(tools_loaded) == 1, "get_mcp_tools should have been called once"
