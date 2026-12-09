# Inventory Worker

## Overview

`inventory_worker.py` is the Python backend worker for the **Inventory
and Seasonal Availability Management** workflow. It connects to Camunda
8 and handles the service tasks defined in the inventory BPMN process.

The worker uses `pyzeebe` to communicate with Camunda. It processes job
variables, performs validation and availability checks, and returns
results to the BPMN workflow.

## Requirements

The worker requires Python, `pyzeebe`, `python-dotenv`, and credentials
for a Camunda 8 SaaS cluster.

Install dependencies from the repository root:

``` bash
pip install -r requirements.txt
```

## Configuration

The worker loads its Camunda connection settings from a `.env` file in
the repository root.

  Variable                Description
  ----------------------- ---------------------------------------------
  `ZEEBE_CLIENT_ID`       Camunda client ID
  `ZEEBE_CLIENT_SECRET`   Camunda client secret
  `ZEEBE_CLUSTER_ID`      Camunda cluster ID
  `ZEEBE_REGION`          Camunda cluster region; defaults to `lhr-1`

Example `.env` structure:

``` dotenv
ZEEBE_CLIENT_ID=your-client-id
ZEEBE_CLIENT_SECRET=your-client-secret
ZEEBE_CLUSTER_ID=your-cluster-id
ZEEBE_REGION=lhr-1
```

Replace the example values with your own Camunda credentials. Never
commit `.env` or expose its contents. Ensure `.gitignore` excludes it.

The worker resolves `.env` relative to the repository root, so it can be
run from the repository root even though the Python file is stored in
`workers/`.

## Registered Service Tasks

  ----------------------------------------------------------------------------------------
  Camunda job type                  Python function                Purpose
  --------------------------------- ------------------------------ -----------------------
  `retrieve-product-record`         `retrieve_product_record`      Simulates retrieving a
                                                                   product record and
                                                                   returns whether it was
                                                                   found, along with
                                                                   example stock and
                                                                   availability values.

  `validate-inventory-update`       `validate_inventory_update`    Checks that the stock
                                                                   quantity is present and
                                                                   non-negative, both
                                                                   dates are provided,
                                                                   dates use `YYYY-MM-DD`,
                                                                   and the end date is not
                                                                   before the start date.

  `save-stock-season-update`        `save_updated_stock_season`    Simulates saving the
                                                                   updated stock and
                                                                   seasonal availability
                                                                   information. Returns a
                                                                   save result and
                                                                   timestamp.

  `evaluate-product-availability`   `evaluate_availability`        Determines availability
                                                                   using the submitted
                                                                   quantity and whether
                                                                   today's date falls
                                                                   within the supplied
                                                                   availability period.

  `set-product-available`           `set_product_available`        Returns an `AVAILABLE`
                                                                   status for the product.

  `set-product-unavailable`         `set_product_unavailable`      Returns an
                                                                   `UNAVAILABLE` status
                                                                   for the product.

  `notify-producer-stock-status`    `notify_producer_new_status`   Simulates notifying the
                                                                   Producer of the updated
                                                                   availability status.

  `notify-producer-rejection`       `notify_producer_rejection`    Simulates notifying the
                                                                   Producer when an update
                                                                   is rejected, including
                                                                   validation errors.

  `escalate-to-administrator`       `escalate_to_administrator`    Simulates escalating an
                                                                   inventory issue to the
                                                                   Marketplace
                                                                   Administrator.
  ----------------------------------------------------------------------------------------

## Validation and Availability Rules

The validation task checks that:

-   A stock quantity has been supplied.
-   The stock quantity is a number greater than or equal to zero.
-   Both availability dates have been supplied.
-   Dates use the `YYYY-MM-DD` format.
-   The availability end date is not earlier than the start date.

The availability evaluation returns `False` when the stock quantity is
zero or less. Otherwise, the product is considered available only when
the current date falls within the submitted availability period.

## Error Handling

The `save-stock-season-update` task has an exception handler. If the
simulated save operation raises an exception, the handler prints the
failure message and sets the Camunda job error status using the error
code `INVENTORY_UPDATE_FAILED`.

The BPMN error-handling route can then direct the process to the
escalation task. The escalation worker prints the product ID and reason
for administrator attention.

For testing the BPMN error route, the save function supports the process
variable `simulateSaveFailure`. When this variable is `true`, the
function raises a `RuntimeError`. It should normally be left unset or
`false`.

## Running the Worker

From the repository root, run:

``` bash
python workers/inventory_worker.py
```

When connected, the worker prints:

``` text
Inventory worker connected to Camunda.
Waiting for inventory service tasks...
```

Keep the worker running while starting or completing the inventory
process in Camunda.

## Current Implementation Limitations

Some operations are simulated at this development stage:

-   Product records use example values; no live database is connected.
-   Saving inventory updates is simulated; no persistent database write
    takes place.
-   Producer notifications are printed to the terminal; no live email or
    messaging service is connected.
-   Administrator escalation is printed to the terminal; no live
    administrator notification service is connected.

These components can be integrated with real database and notification
services in a later development stage.

## Security Notes

-   Keep `.env` out of version control.
-   Do not place Camunda client secrets directly in the Python source
    code.
-   Do not include real credentials in screenshots, documentation or
    commits.
