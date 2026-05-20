# Project Billing Agent

## Business challenge

Automate the identification of due project billing elements in SAP S/4HANA and trigger the creation of project billing requests and preliminary invoices for the approval phase, reducing manual effort and billing delays.

## Key Milestones

1. **Due billing elements identified** — Agent queries S/4HANA and retrieves project billing elements whose billing date is on or before today.
2. **Project billing request created** — Agent calls the Project Billing Request API to create a billing request for each qualifying billing element.
3. **Preliminary invoice created** — Agent calls the Preliminary Billing Document API to generate a preliminary invoice (pro-forma) for the billing request.
4. **Approval phase initiated** — Preliminary invoice is submitted into the approval workflow within S/4HANA.
5. **Summary reported** — Agent returns a structured summary of actions taken, including any errors or items requiring manual review.

## Business Architecture (RBA)

### End-to-End Process

Lead to Cash

### Process Hierarchy

```
Lead to Cash
└── Order to Fulfill (generic)
    └── Manage projects (generic) [BPS-344]
        └── Prepare project billing
└── Invoice to Cash (generic)
    └── Manage customer invoices (generic) [BPS-363]
        └── Invoice customer
```

### Summary

The challenge maps to the Lead to Cash E2E process — project billing preparation (BPS-344) and customer invoice management (BPS-363) in SAP S/4HANA.

## Fit Gap Analysis

| Requirement (business) | Standard asset(s) found | API ORD ID | MCP Server ORD ID | Gap? | Notes |
|---|---|---|---|---|---|
| Query due project billing elements | SAP S/4HANA Cloud (Project Billing Request API) | `sap.s4:apiResource:CE_PROJECTBILLINGREQUEST_0001:v1` | — | No | OData API available; no MCP server |
| Create project billing request | SAP S/4HANA Cloud (Billing Data Management) | `sap.s4:apiResource:CE_PROJECTBILLINGREQUEST_0001:v1` | — | No | Standard capability via OData |
| Create preliminary invoice | SAP S/4HANA Cloud (Preliminary Billing Document) | `sap.s4:apiResource:CE_PRELIMINARYBILLINGDOCUMENT_0001:v1` | — | No | OData API available; no MCP server |
| Route for approval | SAP S/4HANA Cloud (Customer Invoice Processing) | — | — | Maybe | Approval workflow is native to S/4HANA; agent triggers, approval executes in S/4HANA |

### Key findings

- SAP S/4HANA Cloud (Public and Private) covers all core billing sub-processes (BPS-344 and BPS-363) with mandatory capabilities.
- Three directly relevant OData APIs exist: Project Billing Request, Preliminary Billing Document, Billing Document.
- No MCP servers found for these APIs — agent will call OData endpoints directly via HTTP tool.
- The approval phase is handled natively by S/4HANA once the preliminary invoice is created; agent only initiates the flow.
- Solution category is AI Agent: the agent must autonomously determine which billing elements are due, sequence API calls, and handle errors without a fixed workflow graph.

## Recommendations

### Project Billing Agent on SAP BTP

#### Executive Summary

AI Agent on BTP that automates project billing request and preliminary invoice creation.

#### Recommended Solution

A Python-based AI Agent (A2A protocol) deployed on SAP BTP AI Core. The agent connects to SAP S/4HANA Cloud via OData APIs to query overdue project billing elements, create project billing requests, and generate preliminary invoices for the approval phase. Integrates using OAuth2 client credentials for S/4HANA access.

#### Recommended solution category

AI Agent

#### Intent fit
90%
