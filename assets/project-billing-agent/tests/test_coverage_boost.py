"""Additional tests to bring coverage above 70%."""
import json
import os
import tempfile
import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

pytestmark = pytest.mark.usefixtures("add_agent_to_path")


# ── mcp_tools: _build_mock_tools and get_mcp_tools (IBD_TESTING path) ───────

class TestMcpToolsMockMode:
    def test_get_mcp_tools_returns_mock_tools_in_test_mode(self, tmp_path, monkeypatch):
        """In IBD_TESTING=1 mode, get_mcp_tools should return tools from mcp-mock.json."""
        import asyncio
        import mcp_tools

        mock_config = {
            "servers": {
                "test-server": {
                    "mcp_server_name": "test.server",
                    "description": "Test server",
                    "tools": {
                        "list_items": {
                            "description": "List all items",
                            "input_schema": {
                                "type": "object",
                                "properties": {
                                    "$top": {"type": "string", "description": "Max results"}
                                },
                                "required": []
                            },
                            "mock_response": {"results": [{"id": "1", "name": "Item 1"}]}
                        },
                        "get_item": {
                            "description": "Get a single item",
                            "input_schema": {
                                "type": "object",
                                "properties": {
                                    "id": {"type": "string", "description": "Item ID"},
                                    "count": {"type": "integer", "description": "Count"},
                                    "ratio": {"type": "number", "description": "Ratio"},
                                    "active": {"type": "boolean", "description": "Active flag"}
                                },
                                "required": ["id"]
                            },
                            "mock_response": {"id": "1", "name": "Item 1"}
                        }
                    }
                }
            }
        }
        mock_file = tmp_path / "mcp-mock.json"
        mock_file.write_text(json.dumps(mock_config))
        monkeypatch.setattr(mcp_tools, "_MOCK_FILE", mock_file)

        tools = asyncio.get_event_loop().run_until_complete(mcp_tools.get_mcp_tools())
        assert len(tools) == 2
        names = {t.name for t in tools}
        assert "list_items" in names
        assert "get_item" in names

    def test_build_mock_tools_returns_empty_on_missing_file(self, tmp_path, monkeypatch):
        """_build_mock_tools returns empty list when mcp-mock.json does not exist."""
        import mcp_tools
        nonexistent = tmp_path / "nonexistent.json"
        monkeypatch.setattr(mcp_tools, "_MOCK_FILE", nonexistent)
        result = mcp_tools._build_mock_tools()
        assert result == []

    def test_build_mock_tools_returns_empty_on_invalid_json(self, tmp_path, monkeypatch):
        """_build_mock_tools returns empty list on invalid JSON."""
        import mcp_tools
        bad_file = tmp_path / "mcp-mock.json"
        bad_file.write_text("{invalid json}")
        monkeypatch.setattr(mcp_tools, "_MOCK_FILE", bad_file)
        result = mcp_tools._build_mock_tools()
        assert result == []


# ── agent: _run_agent error path and stream/invoke error propagation ─────────

class TestAgentErrorPaths:
    @pytest.mark.asyncio
    async def test_run_agent_propagates_exception(self):
        """_run_agent should re-raise exceptions from the graph."""
        from agent import SampleAgent

        failing_graph = AsyncMock()
        failing_graph.ainvoke = AsyncMock(side_effect=RuntimeError("graph exploded"))

        with patch("langchain_litellm.ChatLiteLLM"):
            agent = SampleAgent()
            agent._graph = failing_graph

            with pytest.raises(RuntimeError, match="graph exploded"):
                await agent._run_agent("test query")

    @pytest.mark.asyncio
    async def test_stream_propagates_exception(self):
        """stream() should re-raise exceptions that occur during processing."""
        from agent import SampleAgent

        failing_graph = AsyncMock()
        failing_graph.ainvoke = AsyncMock(side_effect=RuntimeError("stream error"))

        with patch("langchain_litellm.ChatLiteLLM"):
            agent = SampleAgent()
            agent._graph = failing_graph

            chunks = []
            with pytest.raises(RuntimeError, match="stream error"):
                async for chunk in agent.stream("test", context_id="ctx"):
                    chunks.append(chunk)

        # First chunk (Processing...) should have been yielded before the error
        assert len(chunks) == 1
        assert chunks[0]["is_task_complete"] is False

    @pytest.mark.asyncio
    async def test_invoke_propagates_exception(self):
        """invoke() should re-raise exceptions from the graph."""
        from agent import SampleAgent

        failing_graph = AsyncMock()
        failing_graph.ainvoke = AsyncMock(side_effect=ValueError("invoke error"))

        with patch("langchain_litellm.ChatLiteLLM"):
            agent = SampleAgent()
            agent._graph = failing_graph

            with pytest.raises(ValueError, match="invoke error"):
                await agent.invoke("test", context_id="ctx")


# ── agent: LangGraph should_continue routing ─────────────────────────────────

class TestAgentGraphRouting:
    @pytest.mark.asyncio
    async def test_graph_ends_without_tool_calls(self):
        """When LLM returns a message with no tool_calls, graph should end."""
        from agent import SampleAgent
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
        from langchain_core.tools import StructuredTool

        def noop_tool(query: str = "") -> str:
            """No-op tool."""
            return "{}"

        stub = StructuredTool.from_function(noop_tool, name="stub_tool")

        # Use a real AIMessage so LangGraph can process it
        ai_msg = AIMessage(content="Final answer from agent", tool_calls=[])

        with patch("langchain_litellm.ChatLiteLLM") as mock_llm_cls:
            mock_llm = MagicMock()
            mock_llm.bind_tools = MagicMock(return_value=mock_llm)
            mock_llm.ainvoke = AsyncMock(return_value=ai_msg)
            mock_llm_cls.return_value = mock_llm

            agent = SampleAgent()
            graph = agent._build_graph([stub])

            result = await graph.ainvoke({
                "messages": [
                    SystemMessage(content="You are a test agent."),
                    HumanMessage(content="Hello")
                ]
            })
            last = result["messages"][-1]
            assert last.content == "Final answer from agent"
