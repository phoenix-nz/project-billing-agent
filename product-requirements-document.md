# Product Requirements Document (PRD)

**Title:** Project Billing Agent  
**Date:** 2026-05-20  
**Owner:** Project Billing Team  
**Solution Category:** AI Agent

## Product Purpose & Value Proposition

**Elevator Pitch:**  
Project billing managers waste significant time manually checking which billing elements are due and then individually creating billing requests and preliminary invoices in S/4HANA. This agent automates that end-to-end cycle — from identifying due elements to initiating the approval workflow.

**Business Need:**  
Project-based businesses must regularly invoice customers for completed work milestones or time/material charges. Identifying which billing elements are due, creating billing requests, and generating preliminary invoices for approval is a repetitive manual task prone to delays and omissions.

**Expected Value:**  
- Eliminate manual identification of due project billing elements  
- Accelerate the billing cycle by automating request and preliminary invoice creation  
- Reduce billing delays and revenue leakage from missed billing deadlines  

**Product Objectives (Prioritized):**  
1. Automatically identify all project billing elements due for invoicing in S/4HANA  
2. Create project billing requests for all qualifying billing elements  
3. Generate preliminary invoices (pro-forma) and submit them into the S/4HANA approval workflow  
4. Report a structured summary of actions taken, including exceptions requiring human review  

## Requirements

### Must-Have Requirements

**R1**: Query Due Project Billing Elements

- **Problem to Solve**: Billing managers don't have an automated way to know which project billing elements are due today or overdue.
- **User Story**: As a billing manager, I need the agent to automatically retrieve all project billing elements whose billing date is on or before today so that no billable items are missed.
- **Acceptance Criteria**:
  - Given a connected S/4HANA system, when the agent runs, then it returns all billing elements with a due date ≤ today that have not yet been billed.
- **Priority Rank**: 1

**R2**: Create Project Billing Request

- **Problem to Solve**: Creating billing requests manually for each due billing element is time-consuming and error-prone.
- **User Story**: As a billing manager, I need the agent to create a project billing request in S/4HANA for each qualifying billing element so that billing can proceed without manual input.
- **Acceptance Criteria**:
  - Given a list of due billing elements, when the agent processes each one, then a billing request is created in S/4HANA and the request ID is captured.
- **Priority Rank**: 2

**R3**: Create Preliminary Invoice

- **Problem to Solve**: After a billing request exists, a preliminary invoice must be generated before approval can proceed.
- **User Story**: As a billing manager, I need the agent to create a preliminary billing document for each billing request so that the approval workflow can be initiated.
- **Acceptance Criteria**:
  - Given a created billing request, when the agent continues, then a preliminary billing document is created in S/4HANA.
- **Priority Rank**: 3

**R4**: Initiate Approval Phase

- **Problem to Solve**: Preliminary invoices need to enter the approval workflow in S/4HANA before they can be finalized.
- **User Story**: As a billing approver, I need the preliminary invoice to be routed into the standard approval workflow so that I can review and approve it without extra manual steps.
- **Acceptance Criteria**:
  - Given a created preliminary invoice, when the agent completes processing, then the document is in the S/4HANA approval workflow queue.
- **Priority Rank**: 4

**R5**: Structured Run Summary

- **Problem to Solve**: Billing managers need visibility into what the agent did and what requires follow-up.
- **User Story**: As a billing manager, I need a summary of all actions taken by the agent so that I can quickly review results and handle any exceptions.
- **Acceptance Criteria**:
  - Given a completed agent run, when the agent finishes, then it returns a summary listing: items processed, billing requests created, preliminary invoices created, and any errors.
- **Priority Rank**: 5

## Solution Architecture

**Architecture Overview:**  
A Python-based AI Agent (A2A protocol) deployed on SAP BTP AI Core. The agent connects to SAP S/4HANA Cloud Public or Private Edition via OData APIs using OAuth2 client credentials. The agent reasons over the retrieved billing data, sequences API calls, handles errors, and produces a structured output.

**Key Components:**

- **Project Billing Agent** — Python A2A agent running on SAP BTP AI Core
- **SAP S/4HANA Cloud** — System of record for project billing elements, billing requests, and preliminary invoices
- **OData API Layer** — Three OData endpoints used: Project Billing Request, Preliminary Billing Document, Billing Document

**Integration Points:**

- `CE_PROJECTBILLINGREQUEST_0001` — Read due billing elements; create project billing requests (read + write)
- `CE_PRELIMINARYBILLINGDOCUMENT_0001` — Create preliminary billing documents (write)
- `CE_BILLINGDOCUMENT_0001` — Read billing document status for deduplication (read)

### Agent Extensibility & Instrumentation

**Agent Extensibility:**
- The agent is designed with extension points to support future capabilities such as: filtering by sales organization, customer, or project type; custom approval routing logic; and notification triggers (e.g., email on preliminary invoice creation).
- Extensibility is exposed via additional instructions and tool hooks following the A2A extensibility model.

**Business Step Instrumentation:**
- All business steps emit structured log statements for observability on SAP BTP.
- Log pattern: `[MILESTONE_ID].[achieved|missed]: [description]`
- See Milestones section for full definitions.

### Automation & Agent Behaviour

**Automation Level:** Autonomous agent

**Actions the system performs without human approval:**
- Query due project billing elements from S/4HANA
- Create project billing requests
- Create preliminary billing documents

**Actions that require human review or approval:**
- Final invoice approval (handled natively by S/4HANA approval workflow)
- Exception items flagged by the agent (e.g., API errors, data issues)

**Model or engine used:** LLM via SAP Generative AI Hub (for reasoning and orchestration)

**Tools or connectors invoked:**
- `get_due_billing_elements` — Reads due project billing elements from S/4HANA via `CE_PROJECTBILLINGREQUEST_0001` (read-only)
- `create_billing_request` — Creates a project billing request in S/4HANA via `CE_PROJECTBILLINGREQUEST_0001` (write)
- `create_preliminary_invoice` — Creates a preliminary billing document via `CE_PRELIMINARYBILLINGDOCUMENT_0001` (write)

**Guardrails & fail-safes:**
- Agent never modifies or cancels existing finalized billing documents
- Duplicate check: skip billing elements that already have an open billing request
- On API error for any individual item, log the error and continue with remaining items
- Agent does not approve invoices — approval remains exclusively with human approvers in S/4HANA

## Milestones

### M1: Due Billing Elements Identified

- **Description**: Agent has retrieved all project billing elements with a billing due date ≤ today
- **Achieved when**: At least one due billing element is returned from S/4HANA
- **Log on achievement**: `M1.achieved: due billing elements identified, count={n}`
- **Log on miss**: `M1.missed: no due billing elements found or query failed`

### M2: Project Billing Request Created

- **Description**: A project billing request has been successfully created for a due billing element
- **Achieved when**: S/4HANA returns a billing request ID for the created request
- **Log on achievement**: `M2.achieved: billing request created, id={billing_request_id}`
- **Log on miss**: `M2.missed: billing request creation failed for element={element_id}`

### M3: Preliminary Invoice Created

- **Description**: A preliminary billing document has been generated for the billing request
- **Achieved when**: S/4HANA returns a preliminary billing document ID
- **Log on achievement**: `M3.achieved: preliminary invoice created, id={preliminary_doc_id}`
- **Log on miss**: `M3.missed: preliminary invoice creation failed for request={billing_request_id}`

### M4: Approval Phase Initiated

- **Description**: The preliminary invoice is in the S/4HANA approval workflow queue
- **Achieved when**: Preliminary billing document status reflects pending approval in S/4HANA
- **Log on achievement**: `M4.achieved: approval phase initiated for document={preliminary_doc_id}`
- **Log on miss**: `M4.missed: approval phase not confirmed for document={preliminary_doc_id}`

### M5: Run Summary Reported

- **Description**: Agent has completed processing all items and returned a structured summary
- **Achieved when**: Summary is returned with counts and any exception details
- **Log on achievement**: `M5.achieved: run complete, processed={total}, created={created}, errors={errors}`
- **Log on miss**: `M5.missed: agent run did not complete successfully`
