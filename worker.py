import asyncio
import os
import uuid
from datetime import date, datetime
from pyzeebe import ZeebeWorker, ZeebeClient, create_camunda_cloud_channel

# ===========================================================================
# 1. CAMUNDA 8 SAAS CONNECTION CONFIGURATION
#    Connects this Python worker component to your Camunda Cloud cluster.
# ===========================================================================
CLIENT_ID = os.getenv("ZEEBE_CLIENT_ID", "bl8EANp2QBIAGGeGpw~8usnCIvOPWgcd")
CLIENT_SECRET = os.getenv("ZEEBE_CLIENT_SECRET", "bbwpnmABHQC0KLwkKS.oEpQ9Qcsf6oZ8KpZ.gTgbTUIPSYFVSsflGzA~9LDfIRYx")
CLUSTER_ID = os.getenv("ZEEBE_CLUSTER_ID", "848240b1-573c-4a07-bd52-723bea5b23b7")
REGION = os.getenv("ZEEBE_REGION", "lhr-1")

# Global ZeebeClient initialised inside main() so it binds to the active asyncio event loop
client: ZeebeClient = None


def parse_iso_date(date_str: str):
    """Safely parse a YYYY-MM-DD date string submitted from a Camunda form."""
    if not date_str:
        return None
    try:
        return datetime.strptime(str(date_str)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


# ===========================================================================
# 2. SERVICE INTERFACE 1: Validate Product Submission & Generate IDs
#    Job Type: validate-mandatory-fields
# ===========================================================================
async def validate_product_submission(**kwargs):
    """
    Validates all mandatory form fields, checks date constraints, and generates
    unique productId / producerId correlation keys for downstream tasks.
    """
    print("Received form data from marketplace submission:", kwargs)

    productName = kwargs.get("productName", "")
    description = kwargs.get("description", "")
    price = kwargs.get("price", 0.0)
    availableQuantity = kwargs.get("availableQuantity", kwargs.get("quantity", 0))
    availabilityPeriod = kwargs.get("availabilityPeriod", kwargs.get("seasonStart", ""))
    farmOrigin = kwargs.get("farmOrigin", "")
    harvestDate = kwargs.get("harvestDate", "")

    # Read the organic checkbox regardless of which key name the form uses
    is_organic = bool(
        kwargs.get(
            "organicCertification",
            kwargs.get("organicClaimed", kwargs.get("checkbox_l1hyd", False)),
        )
    )

    errors = []
    today = date.today()

    # Check mandatory text fields
    if not str(productName).strip():
        errors.append("Product name is required.")
    if not str(description).strip():
        errors.append("Description is required.")
    if not str(farmOrigin).strip():
        errors.append("Farm origin is required.")

    # Check numeric fields
    try:
        if float(price) <= 0:
            errors.append("Price must be greater than 0.")
    except (TypeError, ValueError):
        errors.append("Price must be a valid number.")

    try:
        if int(availableQuantity) <= 0:
            errors.append("Available quantity must be at least 1.")
    except (TypeError, ValueError):
        errors.append("Available quantity must be a whole number.")

    # Validate harvest date (must exist and cannot be in the future)
    parsed_harvest = parse_iso_date(harvestDate)
    if not parsed_harvest:
        errors.append("Valid harvest date is required.")
    elif parsed_harvest > today:
        errors.append("Harvest date cannot be in the future.")

    # Validate availability period (must exist and cannot be in the past)
    parsed_availability = parse_iso_date(availabilityPeriod)
    if not parsed_availability:
        errors.append("Valid availability period date is required.")
    elif parsed_availability < today:
        errors.append("Availability period cannot be in the past.")

    is_valid = len(errors) == 0
    product_id = str(uuid.uuid4())

    print(
        f"[Validation] Product='{productName}' | productId={product_id} | "
        f"Valid={is_valid} | organicCertified={is_organic}"
    )
    if errors:
        print(f"[Validation Errors] {errors}")

    return {
        "Valid": is_valid,
        "validationErrors": errors,
        "productId": product_id,
        "producerId": product_id,
        "organicCertified": is_organic,
    }


# ===========================================================================
# 3. EXTERNAL CERTIFICATION SERVICE POOL (Asynchronous Message Simulation)
#    Simulates an external partner pool replying via message correlation.
# ===========================================================================
async def simulate_external_verification(
    product_id: str,
    product_name: str,
    farm_origin: str,
    harvest_date: str,
):
    """
    Waits briefly so the BPMN token enters the Intermediate Message Catch Event,
    evaluates the farm against approved organic farms, and publishes the response.
    """
    await asyncio.sleep(1.5)

    origin_clean = str(farm_origin).strip().lower()
    parsed_harvest = parse_iso_date(harvest_date)

    # Sandbox Mock Rule: Approve only if the farm is on the approved list and harvest date is valid
    approved_organic_farms = ["alphafarm", "greenvalley", "organicacres", "eco-farm"]
    is_certified = (
        origin_clean in approved_organic_farms
        and parsed_harvest is not None
        and parsed_harvest <= date.today()
    )
    status = "APPROVED" if is_certified else "REJECTED"

    # Publish the correlated message back to the 'Receive Verification Result' catch event
    await client.publish_message(
        name="OrganicVerificationResponse",
        correlation_key=str(product_id),
        variables={
            "isCertified": is_certified,
            "verificationStatus": status,
            "organicApproved": is_certified,
        },
    )
    print(
        f"[External Pool] Sent message '{status}' (organicApproved={is_certified}) "
        f"for '{product_name}' (productId={product_id})"
    )


# ===========================================================================
# 4. SERVICE INTERFACE 2: Send Verification Request to External Pool
#    Job Type: verify-organic-certification
# ===========================================================================
async def verify_organic_certification(**kwargs):
    """
    Triggers the asynchronous external certification check without blocking
    the Zeebe worker, then completes so the token moves to the catch event.
    """
    productId = kwargs.get("productId", str(uuid.uuid4()))
    productName = kwargs.get("productName", "Unknown Product")
    farmOrigin = kwargs.get("farmOrigin", "")
    harvestDate = kwargs.get("harvestDate", "")

    print(
        f"[Marketplace] Requesting organic verification for '{productName}' "
        f"(productId={productId})..."
    )

    asyncio.create_task(
        simulate_external_verification(
            product_id=productId,
            product_name=productName,
            farm_origin=farmOrigin,
            harvest_date=harvestDate,
        )
    )

    return {
        "productId": productId,
        "verificationRequested": True,
    }


# ===========================================================================
# 5. SERVICE INTERFACE 3: Check Organic Verification Result
#    Job Type: check-organic-verification-result
# ===========================================================================
async def check_organic_verification_result(**kwargs):
    """
    Reads the verification result received from the external message event
    and outputs 'organicApproved' for the 'Approved?' exclusive gateway.
    """
    productId = kwargs.get("productId", "")
    isCertified = kwargs.get("isCertified", kwargs.get("organicApproved", False))

    print(
        f"[Marketplace] Checked verification for productId={productId}: "
        f"organicApproved={isCertified}"
    )
    return {
        "organicApproved": bool(isCertified),
    }


# ===========================================================================
# 6. SERVICE INTERFACE 4: Label Product (Organic / Non-Organic)
#    Job Types: label-product-as-organic, label-product-as-non-organic
# ===========================================================================
async def label_product_as_organic(**kwargs):
    """Tags an approved product with the ORGANIC label before publishing."""
    productId = kwargs.get("productId", "")
    productName = kwargs.get("productName", "Unknown Product")

    print(f"[Marketplace] Labelling '{productName}' (ID: {productId}) as ORGANIC.")
    return {
        "productLabel": "ORGANIC",
        "isOrganicLabelled": True,
    }


async def label_product_as_non_organic(**kwargs):
    """Tags a standard or unverified product with the NON-ORGANIC label."""
    productId = kwargs.get("productId", "")
    productName = kwargs.get("productName", "Unknown Product")

    print(f"[Marketplace] Labelling '{productName}' (ID: {productId}) as NON-ORGANIC.")
    return {
        "productLabel": "NON-ORGANIC",
        "isOrganicLabelled": False,
    }


# ===========================================================================
# 7. SERVICE INTERFACE 5: Publish Validated Product
#    Job Type: publish-product
# ===========================================================================
async def publish_product(**kwargs):
    """
    Publishes the validated product to the marketplace and constructs a
    tailored status message reflecting its organic or non-organic label.
    """
    productId = kwargs.get("productId", "")
    productName = kwargs.get("productName", "Unknown Product")
    price = kwargs.get("price", 0.0)
    availableQuantity = kwargs.get("availableQuantity", kwargs.get("quantity", 0))

    # Determine organic status from the label task (with safe boolean fallback)
    is_organic = kwargs.get("isOrganicLabelled", kwargs.get("organicApproved", False))
    productLabel = kwargs.get("productLabel", "ORGANIC" if is_organic else "NON-ORGANIC")

    if productLabel == "ORGANIC":
        publish_message = (
            f"PUBLISHED CERTIFIED ORGANIC PRODUCT: '{productName}' (ID: {productId}) | "
            f"Price: £{price} | Stock: {availableQuantity}"
        )
    else:
        publish_message = (
            f"PUBLISHED STANDARD (NON-ORGANIC) PRODUCT: '{productName}' (ID: {productId}) | "
            f"Price: £{price} | Stock: {availableQuantity}"
        )

    print(f"[Marketplace] {publish_message}")
    return {
        "listingStatus": "PUBLISHED",
        "productLabel": productLabel,
        "publishedMessage": publish_message,
    }


# ===========================================================================
# 8. SERVICE INTERFACE 6: Notify Producer
#    Job Type: notify-producer
# ===========================================================================
async def notify_producer(**kwargs):
    """
    Notifies the producer that their product is live, clearly stating whether
    it was listed as Organic or Non-Organic.
    """
    productId = kwargs.get("productId", "")
    productName = kwargs.get("productName", "Unknown Product")
    productLabel = kwargs.get("productLabel", "NON-ORGANIC")
    price = kwargs.get("price", 0.0)
    availableQuantity = kwargs.get("availableQuantity", kwargs.get("quantity", 0))

    if productLabel == "ORGANIC":
        notification = (
            f"Producer notified: Your CERTIFIED ORGANIC product '{productName}' "
            f"(ID: {productId}) is now live at £{price} (Stock: {availableQuantity})."
        )
    else:
        notification = (
            f"Producer notified: Your NON-ORGANIC product '{productName}' "
            f"(ID: {productId}) is now live at £{price} (Stock: {availableQuantity})."
        )

    print(f"[Notification] {notification}")
    return {
        "producerNotified": True,
        "notificationMessage": notification,
    }


# ===========================================================================
# 9. START THE ZEEBE WORKER
# ===========================================================================
async def main():
    global client

    # Establish gRPC connection to Camunda 8 SaaS
    channel = create_camunda_cloud_channel(
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        cluster_id=CLUSTER_ID,
        region=REGION,
    )
    client = ZeebeClient(channel)
    worker = ZeebeWorker(channel)

    # Register each BPMN Service Task job type to its corresponding Python handler
    worker.task(task_type="validate-mandatory-fields")(validate_product_submission)
    worker.task(task_type="verify-organic-certification")(verify_organic_certification)
    worker.task(task_type="check-organic-verification-result")(check_organic_verification_result)
    worker.task(task_type="label-product-as-organic")(label_product_as_organic)
    worker.task(task_type="label-product-as-non-organic")(label_product_as_non_organic)
    worker.task(task_type="publish-product")(publish_product)
    worker.task(task_type="notify-producer-published")(notify_producer)

    print("Component Worker connected and listening for service contracts...")
    await worker.work()


if __name__ == "__main__":
    asyncio.run(main())