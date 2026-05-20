# API Discovery Results — Project Billing Agent

## Discovered APIs

| API Name | ORD ID | Type | Spec File |
|---|---|---|---|
| Project Billing Request | `sap.s4:apiResource:CE_PROJECTBILLINGREQUEST_0001:v1` | OData | `specification/project-billing-agent/api-specs/project-billing-request.json` |
| Preliminary Billing Document | `sap.s4:apiResource:CE_PRELIMINARYBILLINGDOCUMENT_0001:v1` | OData | `specification/project-billing-agent/api-specs/preliminary-billing-document.json` |

## Key Endpoints Used

### Project Billing Request (`CE_PROJECTBILLINGREQUEST_0001`)
- `GET /ProjectBillingRequest` — List due billing elements (filter by PlannedBillingDate)
- `POST /ProjectBillingRequest/SAP__self.CreateProjectBillingRequest` — Create a project billing request
- `POST /ProjectBillingRequest/{UUID}/SAP__self.CreateBillingDocumentRequest` — Create billing document request

### Preliminary Billing Document (`CE_PRELIMINARYBILLINGDOCUMENT_0001`)
- `POST /PreliminaryBillingDocument/SAP__self.CreateFromSDDocument` — Create preliminary invoice from SD document
- `POST /PreliminaryBillingDocument/{id}/SAP__self.SetStatusToInProgress` — Submit for approval
