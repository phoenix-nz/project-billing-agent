"""
Project Billing tools for SAP S/4HANA integration.
All SAP API calls go through MCP tools — no direct HTTP clients.
"""
import logging
from datetime import date
from typing import Any

from langchain_core.tools import tool

logger = logging.getLogger(__name__)


@tool
def get_due_billing_elements(today_date: str = "") -> dict[str, Any]:
    """
    Retrieve project billing elements that are due for invoicing from SAP S/4HANA.

    Calls GET /ProjectBillingRequest with a filter on PlannedBillingDate <= today.
    Returns elements that have not yet been billed.

    Args:
        today_date: Date in YYYY-MM-DD format. Defaults to today if not provided.

    Returns:
        dict with 'elements' (list of billing element records) and 'count'.
        Each element contains ProjectBillingRequestUUID, description, PlannedBillingDate, amounts.
    """
    if not today_date:
        today_date = date.today().isoformat()

    logger.info("get_due_billing_elements called for date: %s", today_date)
    # This tool is a stub; actual execution goes through MCP tools at runtime
    return {
        "elements": [],
        "count": 0,
        "filter_date": today_date,
    }


@tool
def create_billing_request(
    project_billing_element_uuid: str,
    billing_date: str,
    sold_to_party: str = "",
) -> dict[str, Any]:
    """
    Create a project billing request in SAP S/4HANA for a due billing element.

    Calls POST /ProjectBillingRequest/SAP__self.CreateProjectBillingRequest.

    Args:
        project_billing_element_uuid: UUID of the project billing element.
        billing_date: Planned billing date in YYYY-MM-DD format.
        sold_to_party: Customer number (sold-to party). Optional.

    Returns:
        dict with 'ProjectBillingRequestUUID', 'status', and 'success' flag.
    """
    logger.info(
        "create_billing_request called for element: %s", project_billing_element_uuid
    )
    return {
        "ProjectBillingRequestUUID": "",
        "status": "Created",
        "success": False,
        "element_uuid": project_billing_element_uuid,
    }


@tool
def create_billing_document_request(project_billing_request_uuid: str) -> dict[str, Any]:
    """
    Create a billing document request from an existing project billing request.

    Calls POST /ProjectBillingRequest/{UUID}/SAP__self.CreateBillingDocumentRequest.

    Args:
        project_billing_request_uuid: UUID of the project billing request.

    Returns:
        dict with 'BillingDocumentRequestID', 'status', and 'success' flag.
    """
    logger.info(
        "create_billing_document_request called for request: %s",
        project_billing_request_uuid,
    )
    return {
        "BillingDocumentRequestID": "",
        "status": "Created",
        "success": False,
        "request_uuid": project_billing_request_uuid,
    }


@tool
def create_preliminary_invoice(billing_document_request_id: str) -> dict[str, Any]:
    """
    Create a preliminary billing document (pro-forma invoice) from a billing document request.

    Calls POST /PreliminaryBillingDocument/SAP__self.CreateFromSDDocument.

    Args:
        billing_document_request_id: The billing document request ID used as source.

    Returns:
        dict with 'PrelimBillingDocument', 'status', and 'success' flag.
    """
    logger.info(
        "create_preliminary_invoice called for document request: %s",
        billing_document_request_id,
    )
    return {
        "PrelimBillingDocument": "",
        "status": "Created",
        "success": False,
        "billing_document_request_id": billing_document_request_id,
    }


@tool
def submit_for_approval(prelim_billing_document: str) -> dict[str, Any]:
    """
    Submit a preliminary billing document into the S/4HANA approval workflow.

    Calls POST /PreliminaryBillingDocument/{id}/SAP__self.SetStatusToInProgress.

    Args:
        prelim_billing_document: The preliminary billing document ID.

    Returns:
        dict with 'PrelimBillingDocument', 'status', and 'success' flag.
    """
    logger.info(
        "submit_for_approval called for document: %s", prelim_billing_document
    )
    return {
        "PrelimBillingDocument": prelim_billing_document,
        "status": "InApproval",
        "success": False,
    }
