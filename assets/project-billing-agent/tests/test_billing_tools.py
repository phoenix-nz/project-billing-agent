"""Unit tests for billing tools in project-billing-agent."""
import pytest
from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch

pytestmark = pytest.mark.usefixtures("add_agent_to_path")


# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_mcp_tools():
    """Return a list of mock MCP StructuredTool objects."""
    tool = MagicMock()
    tool.name = "GET_ProjectBillingRequest"
    return [tool]


# ── get_due_billing_elements ──────────────────────────────────────────────────

class TestGetDueBillingElements:
    def test_returns_dict_with_expected_keys(self):
        from tools.billing_tools import get_due_billing_elements
        result = get_due_billing_elements.invoke({"today_date": "2026-05-20"})
        assert isinstance(result, dict)
        assert "elements" in result
        assert "count" in result
        assert "filter_date" in result

    def test_uses_provided_date(self):
        from tools.billing_tools import get_due_billing_elements
        result = get_due_billing_elements.invoke({"today_date": "2026-01-15"})
        assert result["filter_date"] == "2026-01-15"

    def test_defaults_to_today_when_no_date(self):
        from tools.billing_tools import get_due_billing_elements
        result = get_due_billing_elements.invoke({"today_date": ""})
        assert result["filter_date"] == date.today().isoformat()

    def test_elements_is_list(self):
        from tools.billing_tools import get_due_billing_elements
        result = get_due_billing_elements.invoke({"today_date": "2026-05-20"})
        assert isinstance(result["elements"], list)


# ── create_billing_request ───────────────────────────────────────────────────

class TestCreateBillingRequest:
    def test_returns_dict_with_expected_keys(self):
        from tools.billing_tools import create_billing_request
        result = create_billing_request.invoke({
            "project_billing_element_uuid": "test-uuid-1234",
            "billing_date": "2026-05-20",
        })
        assert isinstance(result, dict)
        assert "ProjectBillingRequestUUID" in result
        assert "status" in result
        assert "success" in result
        assert "element_uuid" in result

    def test_carries_element_uuid(self):
        from tools.billing_tools import create_billing_request
        uuid = "f47ac10b-58cc-4372-a567-0e02b2c3d479"
        result = create_billing_request.invoke({
            "project_billing_element_uuid": uuid,
            "billing_date": "2026-05-20",
        })
        assert result["element_uuid"] == uuid


# ── create_billing_document_request ──────────────────────────────────────────

class TestCreateBillingDocumentRequest:
    def test_returns_dict_with_expected_keys(self):
        from tools.billing_tools import create_billing_document_request
        result = create_billing_document_request.invoke({
            "project_billing_request_uuid": "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
        })
        assert isinstance(result, dict)
        assert "BillingDocumentRequestID" in result
        assert "status" in result
        assert "success" in result
        assert "request_uuid" in result

    def test_carries_request_uuid(self):
        from tools.billing_tools import create_billing_document_request
        uuid = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
        result = create_billing_document_request.invoke({
            "project_billing_request_uuid": uuid
        })
        assert result["request_uuid"] == uuid


# ── create_preliminary_invoice ───────────────────────────────────────────────

class TestCreatePreliminaryInvoice:
    def test_returns_dict_with_expected_keys(self):
        from tools.billing_tools import create_preliminary_invoice
        result = create_preliminary_invoice.invoke({
            "billing_document_request_id": "0090000001"
        })
        assert isinstance(result, dict)
        assert "PrelimBillingDocument" in result
        assert "status" in result
        assert "success" in result
        assert "billing_document_request_id" in result

    def test_carries_billing_document_request_id(self):
        from tools.billing_tools import create_preliminary_invoice
        doc_id = "0090000001"
        result = create_preliminary_invoice.invoke({
            "billing_document_request_id": doc_id
        })
        assert result["billing_document_request_id"] == doc_id


# ── submit_for_approval ───────────────────────────────────────────────────────

class TestSubmitForApproval:
    def test_returns_dict_with_expected_keys(self):
        from tools.billing_tools import submit_for_approval
        result = submit_for_approval.invoke({
            "prelim_billing_document": "0080000001"
        })
        assert isinstance(result, dict)
        assert "PrelimBillingDocument" in result
        assert "status" in result
        assert "success" in result

    def test_carries_prelim_billing_document(self):
        from tools.billing_tools import submit_for_approval
        doc_id = "0080000001"
        result = submit_for_approval.invoke({
            "prelim_billing_document": doc_id
        })
        assert result["PrelimBillingDocument"] == doc_id
