# Camunda 8 Marketplace Product Listing Worker

A Python `pyzeebe` worker that connects to **Camunda 8 SaaS** over gRPC(Remote Procedure Calls) to execute the backend service tasks and asynchronous message correlation for the **Marketplace Product Listing & Organic Verification** BPMN process.


### pyzeebe is an open-source, asynchronous Python client library for Zeebe—the workflow engine at the core of Camunda 8. It allows Python applications to connect to a Camunda 8 cluster over gRPC (using asyncio) to execute workflow tasks and send events back to the engine.
---

## Overview

This worker listens for active jobs on a Camunda 8 cluster and handles the full lifecycle of a producer's product submission:

1. **Form Validation:** Checks mandatory fields, numeric constraints, and date rules, then generates a unique `productId`.
2. **External Organic Verification (Async Simulation):** When a producer claims organic status, the worker triggers a background coroutine that simulates an external certification body and publishes a correlated `OrganicVerificationResponse` message back to Camunda.
3. **Labelling & Publishing:** Routes products to either the organic or non-organic labelling task, publishes the listing with a tailored status message, and notifies the producer.

---

## Service Tasks & Job Types

Each BPMN Service Task in Camunda Modeler maps to an asynchronous handler registered in `main()`:

| BPMN Job Type | Python Handler | Purpose | Key Output Variables |
| :--- | :--- | :--- | :--- |
| `validate-mandatory-fields` | `validate_product_submission` | Validates text, price (`> 0`), quantity (`>= 1`), harvest date (not in the future), and availability period (not in the past). Generates UUIDs. | `Valid`, `validationErrors`, `productId`, `producerId`, `organicCertified` |
| `verify-organic-certification` | `verify_organic_certification` | Spawns an asynchronous background task (`simulate_external_verification`) so the BPMN token can advance to the Message Catch Event without blocking. | `productId`, `verificationRequested` |
| `check-organic-verification-result` | `check_organic_verification_result` | Reads the result delivered by the external message event and outputs a boolean for the `Approved?` exclusive gateway. | `organicApproved` |
| `label-product-as-organic` | `label_product_as_organic` | Tags approved products as certified organic. | `productLabel` (`"ORGANIC"`), `isOrganicLabelled` (`True`) |
| `label-product-as-non-organic` | `label_product_as_non_organic` | Tags standard or rejected products as non-organic. | `productLabel` (`"NON-ORGANIC"`), `isOrganicLabelled` (`False`) |
| `publish-product` | `publish_product` | Publishes the product and builds a status message reflecting its organic or non-organic label. | `listingStatus` (`"PUBLISHED"`), `productLabel`, `publishedMessage` |
| `notify-producer-published` | `notify_producer` | Logs and returns a confirmation message notifying the producer that their listing is live. | `producerNotified` (`True`), `notificationMessage` |

---

## Asynchronous Message Correlation

To simulate the **External Certification Service** pool without blocking the Zeebe worker:

1. `verify_organic_certification` schedules `simulate_external_verification` using `asyncio.create_task(...)` and completes immediately.
2. `simulate_external_verification` pauses for `1.5` seconds (`asyncio.sleep(1.5)`) so the BPMN token has time to enter the **Intermediate Message Catch Event** (`Receive Verification Result`).
3. It evaluates the submission against the sandbox rules:
   * **Approved Farms:** `alphafarm`, `greenvalley`, `organicacres`, `eco-farm` (case-insensitive).
   * **Harvest Date:** Must be a valid `YYYY-MM-DD` date on or before today.
4. It calls `client.publish_message(...)` with:
   * **Message Name:** `OrganicVerificationResponse`
   * **Correlation Key:** `productId`
   * **Payload:** `isCertified`, `verificationStatus` (`"APPROVED"` or `"REJECTED"`), and `organicApproved`.

---

## Prerequisites & Setup

* **Python 3.9+**
* A deployed **Camunda 8 SaaS** cluster with matching BPMN Job Types and Message Catch Event configuration.

### 1. Install Dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install pyzeebe
```

### 2. Configure Credentials

The script reads connection details from environment variables (with defaults currently set in the file):

```bash
export ZEEBE_CLIENT_ID="your-client-id"
export ZEEBE_CLIENT_SECRET="your-client-secret"
export ZEEBE_CLUSTER_ID="your-cluster-id"
export ZEEBE_REGION="lhr-1"
```

> **Security Note:** Before pushing this project to a public GitHub repository, remove the hardcoded `CLIENT_ID` and `CLIENT_SECRET` fallback values from `worker.py` and load them exclusively from environment variables or a `.env` file added to `.gitignore`.

---

## Running the Worker

Start the worker from your terminal:

```bash
python3 worker.py
```

When connected, you will see:

```text
Component Worker connected and listening for service contracts...
```

Leave the terminal running while you start and complete process instances in Camunda Tasklist / Operate. All validation checks, external pool messages, publishing confirmations, and producer notifications will print directly to the console.