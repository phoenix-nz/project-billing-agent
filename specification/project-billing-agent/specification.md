# Specification: project-billing-agent

> **Guidelines**: Read [guidelines.md](../guidelines.md) and [guidelines-agent.md](../guidelines-agent.md) before executing ANY tasks below. Follow all constraints described there throughout execution.

## Basic Setup

- [x] Read the project input (`product-requirements-document.md`, `intent.md`)
- [x] Bootstrap agent code in `assets/project-billing-agent/` using skill `sap-agent-bootstrap` (invoke from inside `assets/project-billing-agent/`, use copy commands â do NOT create files manually)
- [x] Install dependencies, validate the agent starts and responds at `/.well-known/agent.json`

## Agent Functionality: Query Due Project Billing Elements (R1)

- [x] Implement tool `get_due_billing_elements` in `assets/project-billing-agent/app/tools/billing_tools.py`
  - Calls `GET /ProjectBillingRequest` on the `CE_PROJECTBILLINGREQUEST_0001` OData API (via MCP)
  - Filters elements where `PlannedBillingDate` is on or before today (`le <today>`)
  - Filters only elements not yet billed (status filter per API schema)
  - Sets `$top=100` on every call to prevent context overflow
  - Returns a list of billing element records with `ProjectBillingRequestUUID`, `ProjectBillingRequestDescription`, `PlannedBillingDate`, and relevant amounts
- [x] Add tool docstring describing purpose, parameters, and return shape

## Agent Functionality: Create Project Billing Request (R2)

- [x] Implement tool `create_billing_request` in `assets/project-billing-agent/app/tools/billing_tools.py`
  - Calls `POST /ProjectBillingRequest/SAP__self.CreateProjectBillingRequest` on the `CE_PROJECTBILLINGREQUEST_0001` OData API (via MCP)
  - Accepts required parameters from the billing element (project, customer, amount, billing date)
  - Returns the created `ProjectBillingRequestUUID` and status
  - On success, emits: `M2.achieved: billing request created, id={billing_request_id}`
  - On failure, emits: `M2.missed: billing request creation failed for element={element_id}`

## Agent Functionality: Create Billing Document Request (R2 - additional step)

- [x] Implement tool `create_billing_document_request` in `assets/project-billing-agent/app/tools/billing_tools.py`
  - Calls `POST /ProjectBillingRequest/{ProjectBillingRequestUUID}/SAP__self.CreateBillingDocumentRequest` (via MCP)
  - Accepts `ProjectBillingRequestUUID`
  - Returns the billing document request ID

## Agent Functionality: Create Preliminary Invoice (R3)

- [x] Implement tool `create_preliminary_invoice` in `assets/project-billing-agent/app/tools/billing_tools.py`
  - Calls `POST /PreliminaryBillingDocument/SAP__self.CreateFromSDDocument` on the `CE_PRELIMINARYBILLINGDOCUMENT_0001` OData API (via MCP)
  - Accepts the billing document request as source document reference
  - Returns `PrelimBillingDocument` ID and status
  - On success, emits: `M3.achieved: preliminary invoice created, id={preliminary_doc_id}`
  - On failure, emits: `M3.missed: preliminary invoice creation failed for request={billing_request_id}`

## Agent Functionality: Initiate Approval Phase (R4)

- [x] Implement tool `submit_for_approval` in `assets/project-billing-agent/app/tools/billing_tools.py`
  - Calls `POST /PreliminaryBillingDocument/{PrelimBillingDocument}/SAP__self.SetStatusToInProgress` (via MCP)
  - Accepts `PrelimBillingDocument` ID
  - Returns updated document status
  - On success, emits: `M4.achieved: approval phase initiated for document={preliminary_doc_id}`
  - On failure, emits: `M4.missed: approval phase not confirmed for document={preliminary_doc_id}`

## Agent System Prompt

- [x] Update the agent system prompt in `assets/project-billing-agent/app/agent.py` to instruct the agent to:
  - Check for project billing elements due on or before today
  - For each due element: create a billing request â create a billing document request â create a preliminary invoice â submit for approval
  - Set `$top=100` on all list operations
  - Never hallucinate data â use only data returned by tools
  - Skip elements that already have an open billing request (deduplication)
  - Continue processing remaining items on individual failures; log errors
  - Return a structured summary at the end: total items found, billing requests created, preliminary invoices created, submitted for approval, errors

## Business Step Instrumentation

- [x] Add OpenTelemetry custom span for each milestone using decorator or context manager form on the `_run_agent()` helper (NEVER inside an async generator with `yield`)
- [x] Emit `M1.achieved: due billing elements identified, count={n}` after successful retrieval
- [x] Emit `M1.missed: no due billing elements found or query failed` on empty or failed retrieval
- [x] Emit `M2.achieved` / `M2.missed` in `create_billing_request` tool
- [x] Emit `M3.achieved` / `M3.missed` in `create_preliminary_invoice` tool
- [x] Emit `M4.achieved` / `M4.missed` in `submit_for_approval` tool
- [x] Emit `M5.achieved: run complete, processed={total}, created={created}, errors={errors}` on successful completion
- [x] Emit `M5.missed: agent run did not complete successfully` on unhandled failure
- [x] Verify `auto_instrument()` is called at top of `main.py` before any AI framework imports

## MCP Integration

- [x] Verify `api-discovery-results.md` exists or create it documenting the two APIs:
  - `sap.s4:apiResource:CE_PROJECTBILLINGREQUEST_0001:v1` â Project Billing Request
  - `sap.s4:apiResource:CE_PRELIMINARYBILLINGDOCUMENT_0001:v1` â Preliminary Billing Document
- [x] API spec files exist at:
  - `specification/project-billing-agent/api-specs/project-billing-request.json`
  - `specification/project-billing-agent/api-specs/preliminary-billing-document.json`
- [x] Invoke `mcp-translation-file` skill to generate MCP translation files from the API specs
- [x] Invoke `setup-solution` skill to register the MCP server assets
- [x] Wire MCP tool loading in `agent.py` using `get_mcp_tools()` from `mcp_tools.py` â NEVER create direct HTTP clients
- [x] Invoke `mcp-mock-config` skill to generate `mcp-mock.json` after MCP server assets are registered

## Testing

- [x] `conftest.py` only sets `IBD_TESTING=true`
- [x] Write unit test for `get_due_billing_elements` tool, run immediately after writing
- [x] Write unit test for `create_billing_request` tool, run immediately after writing
- [x] Write unit test for `create_billing_document_request` tool, run immediately after writing
- [x] Write unit test for `create_preliminary_invoice` tool, run immediately after writing
- [x] Write unit test for `submit_for_approval` tool, run immediately after writing
- [x] Write one integration test executing end-to-end agent flow: mock MCP tools and LLM, verify agent produces a run summary
- [x] Run `pytest` from `assets/project-billing-agent/` (no args, no extra flags)
- [x] Verify `assets/project-billing-agent/app/agent.py` has exactly 3 decorated functions (`@agent_model`, `@agent_config`, `@prompt_section`) â run `grep -c "^@agent_model\|^@agent_config\|^@prompt_section" assets/project-billing-agent/app/agent.py` and confirm 3
- [x] Run `pytest` again from `assets/project-billing-agent/` to generate final `test_report.json`
- [x] Verify `test_report.json` exists in `assets/project-billing-agent/`

## Validation Checklist

- [x] `grep -r "M[0-9]\.achieved" assets/project-billing-agent/app/` â must return results
- [x] `grep -r "sap_cloud_sdk.agent_decorators" assets/project-billing-agent/app/` â must return results
- [x] `grep -c "^@agent_model\|^@agent_config\|^@prompt_section" assets/project-billing-agent/app/agent.py` â must return 3
- [x] `ls assets/project-billing-agent/test_report.json` â must exist
