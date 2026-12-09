# Bristol Regional Food Network Digital Marketplace

## Project Overview

This project focuses on the development of a Digital Marketplace for the Bristol Regional Food Network.

The project follows **Use Case 1: Producer Product and Inventory Management**, focusing on two major business functionalities:

1. **Product Listing and Validation** – allows producers to submit product information, validate listings and verify organic certification claims.
2. **Inventory and Seasonal Availability Management** – allows producers to update stock quantities and seasonal availability, ensuring product availability is accurately maintained.

The project uses Camunda 8 to model and execute business processes, with Python workers providing automated business logic for service tasks.

## Team Members

- Alpha Ousmane Barry
- Shentai Osborne
- Mercy Lang'at
- Cameron Rivera

## Technologies and Tools

- Camunda 8 and Camunda Web Modeler
- Python
- PyZeebe
- Python-dotenv
- GitHub and GitHub Projects
- BPMN
- Markdown

---

# Iteration 0 – Group Formation and Preparation

## Group Organisation and Communication

The group established communication arrangements using a WhatsApp group chat. We planned regular meetings and stand-ups outside practical sessions to discuss progress, coordinate tasks and resolve issues.

## Stakeholder Analysis

An initial stakeholder analysis was completed for Use Case 1 to identify the main stakeholders, their expectations, responsibilities and concerns.

The identified stakeholders included:

| Stakeholder | Main Interest |
|---|---|
| Producers | Listing products and maintaining stock and seasonal availability. |
| Customers | Accessing accurate product information and availability. |
| Organic Certification Verification Service | Verifying organic certification claims. |
| Marketplace System / Application | Validating product information and managing listings and inventory. |
| Development / Technical Team | Developing, integrating and testing the marketplace functionality. |

The analysis also identified dependencies between stakeholders, including the marketplace's reliance on accurate producer information and the external certification service when organic claims are submitted.

The full stakeholder analysis is documented in `docs/stakeholder-analysis.md`.

## Initial Product Backlog

The group identified candidate functionalities from the case study and shortlisted two major processes:

- Product Listing and Validation.
- Inventory and Seasonal Availability Management.

Organic certification verification was included within Product Listing and Validation, while seasonal product updates were included within Inventory and Seasonal Availability Management.

GitHub Projects was selected to manage the project backlog, sprint planning and task allocation.

---

# Sprint 1 – Strategic Process Analysis and Project Setup

## Strategic BPMN Modelling

A strategic BPMN model representing the overall enterprise process was developed collaboratively by Shentai Osborne and Cameron Rivera.

The model provided a high-level representation of the marketplace's business processes and the interactions between the relevant actors.

The strategic BPMN diagram is stored in:

`bpmn/strategic/`

## Initial Process Analysis

The group analysed the major business processes and organisational responsibilities associated with the Bristol Regional Food Network Digital Marketplace.

The two selected functionalities were examined to establish their main activities, stakeholders, dependencies and potential exception flows.

## GitHub Repository and Project Management

GitHub was used for version control and project management. Each team member worked on an individual branch, allowing contributions to be developed separately before being merged into the main branch.

---

# Sprint 2 – Operational BPMN and Initial Camunda Implementation

## Operational BPMN Models

Two detailed operational BPMN models were developed for the selected functionalities:

1. Product Listing and Validation.
2. Inventory and Seasonal Availability Management.

The models describe producer interactions, automated platform activities, decision gateways, external service interactions and alternative process paths.

The BPMN source files and diagram exports are organised under `bpmn/`.

## Camunda User Tasks and Forms

Camunda User Tasks and Forms were implemented to support the main user interaction points across the operational workflows.

My contributions included creating and configuring the **Enter Product Details** form used in the Product Listing and Validation process. The form allows Producers to enter the information required to submit a new product to the marketplace. The same form is also used for the Revise Product Information task, allowing Producers to update submitted product information.

I also implemented the **Inventory Update** form for the Inventory and Seasonal Availability Management process. This allows Producers to submit updated stock quantities and seasonal availability dates.

An initial Checkout form was also created while developing the Strategic BPMN model. However, the strategic model was subsequently simplified to represent the process at a higher level, so the Checkout form was not carried forward into the final operational implementation.

The forms used in the operational workflows are organised under `forms/`.

## Initial Executable Camunda Processes

Camunda Web Modeler was used to turn the BPMN models into executable workflows.

Initial service tasks were configured with appropriate job types to support communication between Camunda and the Python backend workers.

## Process Variables, Gateways and Business Logic

## Inventory Process Variables

The Inventory and Seasonal Availability Management BPMN uses process variables to store information submitted by Producers, retrieve existing product information and manage the execution of the workflow.

The following variables are used within the Inventory process:

| Variable | Purpose |
|---|---|
| `productId` | Identifies the product being updated. |
| `productName` | Stores the product name. |
| `availableQuantity` | Stores the submitted stock quantity. |
| `availabilityFrom` | Stores the seasonal availability start date. |
| `availabilityTo` | Stores the seasonal availability end date. |
| `existingQuantity` | Stores the existing stock quantity. |
| `existingAvailabilityFrom` | Stores the existing availability start date. |
| `existingAvailabilityTo` | Stores the existing availability end date. |
| `productFound` | Indicates whether the product record exists. |
| `updateValid` | Indicates whether the inventory update passes validation. |
| `validationErrors` | Stores validation errors. |
| `stockUpdateSaved` | Indicates whether the inventory update was saved. |
| `updateSavedAt` | Stores the update timestamp. |
| `productAvailable` | Indicates whether the product should be available. |
| `availabilityStatus` | Stores the product's availability status. |
| `availabilityUpdated` | Indicates whether the availability status was updated. |
| `retryCount` | Tracks the number of submission attempts. |

These variables allow information to pass between Camunda User Tasks, Service Tasks, Python workers and decision gateways, supporting validation, inventory updates, availability evaluation and exception handling.

---

# Sprint 3 – Service Tasks and Automated Business Logic

## Inventory and Seasonal Availability Management

The Inventory and Seasonal Availability Management workflow was further developed and implemented using Camunda 8 and a Python backend worker.

The workflow allows producers to submit updated stock quantities and seasonal availability dates. The Marketplace System retrieves the product record, validates the submitted information, processes the update and evaluates product availability.

The main availability rule is:

- A product is available when its stock quantity is greater than zero and the current date falls within its seasonal availability period.
- A product is unavailable when its stock quantity is zero or less, or when the current date falls outside its availability period.

## Python Worker Implementation

The Python worker is located at:

`workers/inventory_worker.py`

It uses **PyZeebe** to communicate with Camunda 8 and execute the registered service tasks.

The worker implements the following functions:

| Camunda Job Type | Python Function |
|---|---|
| `retrieve-product-record` | `retrieve_product_record` |
| `validate-inventory-update` | `validate_inventory_update` |
| `save-stock-season-update` | `save_updated_stock_season` |
| `evaluate-product-availability` | `evaluate_availability` |
| `set-product-available` | `set_product_available` |
| `set-product-unavailable` | `set_product_unavailable` |
| `notify-producer-stock-status` | `notify_producer_new_status` |
| `notify-producer-rejection` | `notify_producer_rejection` |
| `escalate-to-administrator` | `escalate_to_administrator` |

## Validation and Error Handling

The worker validates submitted inventory information, including:

- Product stock quantity.
- Availability start date.
- Availability end date.
- Correct date format.
- Valid seasonal date range.

The Marketplace System automatically validates the submitted inventory information through a Python service task. If the submitted information fails validation, the system follows the appropriate correction or rejection route within the BPMN workflow.

An exception handler is also implemented for inventory saving failures. If the saving operation fails, the system triggers the escalation route, which executes an automated service task to record and report the issue for administrator attention.

## Testing

The Inventory workflow was tested using different scenarios:

| Test Scenario | Expected Behaviour |
|---|---|
| Valid inventory update | Update is processed and availability is evaluated. |
| Zero stock quantity | Product is marked as unavailable. |
| Invalid availability date range | Validation fails and the correction or rejection route is followed. |
| Missing or invalid information | Submission is rejected or returned for correction. |
| Simulated inventory save failure | Error handling and administrator escalation are triggered. |

The workflow was executed through Camunda, with the Python worker processing the service tasks and returning results to the BPMN process.

## Worker Documentation

Further technical information about the Python worker, its configuration, service tasks, validation rules and execution instructions is available in:

`workers/inventory_worker.md`

---

# Running the Inventory Worker

## Requirements

Install the project dependencies from the repository root:

```bash
pip install -r requirements.txt
```

## Environment Configuration

The Inventory worker requires Camunda 8 SaaS credentials stored in a `.env` file in the repository root.

Required environment variables:

```dotenv
ZEEBE_CLIENT_ID=your-client-id
ZEEBE_CLIENT_SECRET=your-client-secret
ZEEBE_CLUSTER_ID=your-cluster-id
ZEEBE_REGION=lhr-1
```

Do not commit the `.env` file or expose its credentials.

## Start the Worker

Run the following command from the repository root:

```bash
python workers/inventory_worker.py
```

When connected successfully, the worker displays:

```text
Inventory worker connected to Camunda.
Waiting for inventory service tasks...
```

Keep the worker running while executing the Inventory BPMN process in Camunda.

# Current Implementation Limitations

Some functionality is simulated at this stage of development:

- Product records are retrieved using example data rather than a live database.
- Inventory saving is simulated and does not currently perform persistent database writes.
- Producer notifications are simulated through terminal output rather than live email or messaging services.
- Administrator escalation is simulated through terminal output.
- The organic certification verification service in the Product Listing process is simulated.

These components can be integrated with real database and external services during future development.

---