# Traceability: i\* → Strategic BPMN → Operational BPMN → Camunda

**Workstream:** Consistency between models and implementation
**Last updated:** `8/12/2026`

## Purpose

This document demonstrates that each i\* dependency is traced through the strategic and operational BPMN models to the Camunda implementation. Dependency IDs match the i\* SD and SR models, and BPMN Documentation fields in Camunda Modeler carry the matching dependency ID, so the chain can be followed in both directions.

## Traceability table

| ID | i\* dependency | Strategic BPMN | Operational BPMN | Camunda |
|---|---|---|---|---|
| **D1** | Product & Traceability Details (resource) | Submit Product & Traceability Data | Listing: Submit Product & Traceability Data | Form `product-listing-form` |
| **D2** | Automated Stock Availability (goal) | Validate Real-time Stock States; Enforce Automatic Inventory Verification | Inventory: Enter Stock or Season Update, Evaluate Availability, Set Product Available / Unavailable | Form `stock-season-update-form`, availability rule, `availabilityStatus` |
| **D3** | Organic Verification Result (resource) | External Verification Service message flows | Listing: Verify Organic Certification, Organic Verification Result, Approved? | Service task `verify-organic-certificate` (simulated service) |
| **D4** | High API Availability (softgoal) | External Verification Service message flows | Listing: timer boundary event, Notify Producer of Verification Delay, Administrator Review | Timer boundary event; user task with candidate group `marketplace-admin` |
| **D5** | Verified In-Stock Catalogue (resource) | Publish Validated Product | Listing: Publish Validated Product; Inventory: Set Product Available | Publish service task, `productStatus` |
| **S3-1** | Producer feedback on automated decisions (E1, E3 — proposed C2 / C4 / C5 in LESP Section 7) | Notify Producer of Outcome | Listing: Notify Producer of Rejected Claim; Inventory: Notify Producer of Status Change | Notification service task |
| **S3-2** | Protection of producer personal data (L4 — proposed C6 in LESP Section 7) | Protect Producer Personal Data (softgoal) | Both processes: minimal form fields; restricted Tasklist access | Candidate groups, variable set reviewed against purpose |
| **S3-3** | Accessible forms (S3 — proposed C6 in LESP Section 7) | Accessible Forms (softgoal) | Both forms | Form labels, error text, tab order |

## Consistency notes

- Actor names are aligned across the i\*, strategic BPMN and operational BPMN models.
- Payment and settlement dependencies are modelled at strategic level only.
- Rows **S3-1** to **S3-3** are implemented in Camunda and evidenced in the LESP document but are **not yet numbered dependencies** in the SD/SR models. They are listed as proposed changes **C2, C4, C5 and C6** in LESP Section 7.
- The simulated nature of the organic verification service is stated in the README and in every mock service response (see LESP issue **P3**).