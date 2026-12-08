import asyncio
import os
from datetime import date, datetime, timezone
from dotenv import load_dotenv
from pyzeebe import Job, JobController, ZeebeWorker, create_camunda_cloud_channel

# Load environment variables from .env
load_dotenv()

# Camunda 8 SaaS connection settings
CLIENT_ID = os.getenv("ZEEBE_CLIENT_ID")
CLIENT_SECRET = os.getenv("ZEEBE_CLIENT_SECRET")
CLUSTER_ID = os.getenv("ZEEBE_CLUSTER_ID")
REGION = os.getenv("ZEEBE_REGION", "lhr-1")

# Retrieve Product Record

async def retrieve_product_record(**kwargs):
    """
    Simulates retrieving a product record.
    Database integration will be added later.
    """

    product_id = kwargs.get("productId", "")

    print(f"Retrieving product record: {product_id}")

    if not product_id:
        return {
            "productFound": False,
            "errorMessage": "Product ID is missing."
        }

    return {
        "productFound": True,
        "existingQuantity": 10,
        "existingAvailabilityFrom": "2026-01-01",
        "existingAvailabilityTo": "2027-12-31"
    }


async def validate_inventory_update(**kwargs):
    """
    Validates the updated stock quantity and availability dates.
    """

    quantity = kwargs.get("availableQuantity")
    availability_from = kwargs.get("availabilityFrom")
    availability_to = kwargs.get("availabilityTo")

    errors = []

    if quantity is None:
        errors.append("Available quantity is required.")
    elif not isinstance(quantity, (int, float)) or quantity < 0:
        errors.append("Available quantity must be zero or greater.")

    if not availability_from:
        errors.append("Availability start date is required.")

    if not availability_to:
        errors.append("Availability end date is required.")

    if availability_from and availability_to:
        try:
            start_date = date.fromisoformat(availability_from)
            end_date = date.fromisoformat(availability_to)

            if end_date < start_date:
                errors.append("Availability end date cannot be before start date.")

        except (ValueError, TypeError):
            errors.append("Availability dates must use YYYY-MM-DD format.")

    return {
        "updateValid": len(errors) == 0,
        "validationErrors": errors
    }


# Save Updated Stock and Season

async def save_updated_stock_season(**kwargs):
    """
    Simulates saving updated stock and seasonal information.
    """

    product_id = kwargs.get("productId")

    print(f"Saving inventory update for product: {product_id}")

    # Simulate a save failure when testing the error boundary
    if kwargs.get("simulateSaveFailure", False):
        raise RuntimeError("Failed to save inventory update.")

    return {
        "stockUpdateSaved": True,
        "updateSavedAt": datetime.now(timezone.utc).isoformat()
    }


async def handle_save_error(
    exception: Exception,
    job: Job,
    job_controller: JobController
):
    """
    Handles errors when saving updated stock and seasonal information.
    """

    error_message = str(exception)

    print(f"Inventory save failed: {error_message}")

    await job_controller.set_error_status(
        message=error_message,
        error_code="INVENTORY_UPDATE_FAILED"
    )

# Evaluate Product Availability

async def evaluate_availability(**kwargs):
    """
    Determines whether a product should be available
    based on stock quantity and seasonal dates.
    """

    quantity = kwargs.get("availableQuantity", 0)
    availability_from = kwargs.get("availabilityFrom")
    availability_to = kwargs.get("availabilityTo")

    today = date.today()

    if quantity <= 0:
        available = False

    else:
        try:
            start_date = date.fromisoformat(availability_from)
            end_date = date.fromisoformat(availability_to)

            available = start_date <= today <= end_date

        except (ValueError, TypeError):
            available = False

    print(f"Product availability evaluated: {available}")

    return {
        "productAvailable": available
    }


# Set Product as Available

async def set_product_available(**kwargs):
    """
    Sets the product availability status to available.
    """

    print(f"Product {kwargs.get('productId')} is now AVAILABLE.")

    return {
        "availabilityUpdated": True,
        "availabilityStatus": "AVAILABLE"
    }


# Set Product as Unavailable

async def set_product_unavailable(**kwargs):
    """
    Sets the product availability status to unavailable.
    """

    print(f"Product {kwargs.get('productId')} is now UNAVAILABLE.")

    return {
        "availabilityUpdated": True,
        "availabilityStatus": "UNAVAILABLE"
    }


# Notify Producer of New Status

async def notify_producer_new_status(**kwargs):
    """
    Simulates notifying the producer about the
    updated product availability.
    """

    product_id = kwargs.get("productId")
    status = kwargs.get("availabilityStatus")

    print(
        f"Notification: Producer informed that product "
        f"{product_id} is {status}."
    )

    return {
        "producerNotified": True
    }


# Notify Producer of Rejection

async def notify_producer_rejection(**kwargs):
    """
    Notifies the producer when an inventory update
    fails validation.
    """

    product_id = kwargs.get("productId")
    validation_errors = kwargs.get("validationErrors", [])

    print(
        f"Notification: Inventory update for product "
        f"{product_id} rejected. Reason: {' '.join(validation_errors)}"
    )

    return {
        "producerNotified": True
    }


# Escalate to Administrator

async def escalate_to_administrator(**kwargs):
    """
    Simulates escalating an inventory issue
    to a marketplace administrator.
    """

    product_id = kwargs.get("productId")
    error_message = kwargs.get("errorMessage", "An inventory issue occurred.")

    print(
        f"Escalation: Product {product_id} requires administrator attention. "
        f"Reason: {error_message}"
    )

    return {
        "administratorNotified": True
    }


# Start Camunda Worker

async def main():

    # Check that the required credentials are available

    if not all([CLIENT_ID, CLIENT_SECRET, CLUSTER_ID]):
        raise RuntimeError(
            "Missing Camunda credentials. Check your .env file."
        )

    # Connect to Camunda

    channel = create_camunda_cloud_channel(
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        cluster_id=CLUSTER_ID,
        region=REGION
    )

    worker = ZeebeWorker(channel)

    # Register inventory service tasks
    worker.task(task_type="retrieve-product-record")(
        retrieve_product_record
    )

    worker.task(task_type="validate-inventory-update")(
        validate_inventory_update
    )

    worker.task(
        task_type="save-stock-season-update",
        exception_handler=handle_save_error
    )(
        save_updated_stock_season
    )

    worker.task(task_type="evaluate-product-availability")(
        evaluate_availability
    )

    worker.task(task_type="set-product-available")(
        set_product_available
    )

    worker.task(task_type="set-product-unavailable")(
        set_product_unavailable
    )

    worker.task(task_type="notify-producer-stock-status")(
        notify_producer_new_status
    )

    worker.task(task_type="notify-producer-rejection")(
        notify_producer_rejection
    )

    worker.task(task_type="escalate-to-administrator")(
        escalate_to_administrator
    )

    print("Inventory worker connected to Camunda.")
    print("Waiting for inventory service tasks...")

    await worker.work()


if __name__ == "__main__":
    asyncio.run(main())
