import asyncio
from datetime import datetime, date
from pyzeebe import ZeebeWorker, create_camunda_cloud_channel

async def main():
    channel = create_camunda_cloud_channel(
        client_id="bl8EANp2QBIAGGeGpw~8usnCIvOPWgcd",
        client_secret="bbwpnmABHQC0KLwkKS.oEpQ9Qcsf6oZ8KpZ.gTgbTUIPSYFVSsflGzA~9LDfIRYx",
        cluster_id="848240b1-573c-4a07-bd52-723bea5b23b7",
        region="lhr-1",
    )

    worker = ZeebeWorker(channel)

    # 1. First Task: Validate mandatory fields and ensure dates are not in the past
    @worker.task(task_type="validate-mandatory-fields")
    async def validate_mandatory_fields(**kwargs) -> dict:
        print("Received form data from marketplace submission:", kwargs)

        required_fields = [
            "productName",
            "description",
            "price",
            "availableQuantity",
            "availabilityPeriod",
            "farmOrigin",
            "harvestDate"
        ]

        date_fields = ["availabilityPeriod", "harvestDate"]
        today = date.today()
        missing = []

        for field in required_fields:
            val = kwargs.get(field)
            
            # Check for null, empty strings, or unselected dropdowns
            if val is None or str(val).strip() == "" or str(val).strip() == "Select":
                missing.append(field)
                continue

            # Check if date fields are in the past
            if field in date_fields:
                try:
                    # Camunda date components submit in YYYY-MM-DD format
                    input_date = datetime.strptime(str(val).strip(), "%Y-%m-%d").date()
                    if input_date < today:
                        print(f"Validation Error: {field} ({input_date}) is in the past (Today is {today}).")
                        missing.append(f"{field}_past")
                except ValueError:
                    missing.append(f"{field}_invalid")

        is_valid = len(missing) == 0
        print(f"Validation result -> Valid={is_valid}, Issues/Missing={missing}")

        return {
            "Valid": is_valid,
            "validationErrors": missing,
            "organicCertified": bool(kwargs.get("organicCertification", False))
        }

    # 2. Second Task: Verify organic certification
    @worker.task(task_type="verify-organic-certification")
    async def verify_organic_certification(**kwargs) -> dict:
        product = kwargs.get("productName", "Unknown Product")
        farm = kwargs.get("farmOrigin", "Unknown Farm")
        print(f"Checking organic certification for '{product}' from '{farm}'...")

        is_approved = bool(str(farm).strip())

        print(f"Organic verification result -> Approved={is_approved}")
        return {
            "organicApproved": is_approved
        }

    print("Worker connected and listening for tasks...")
    await worker.work()

if __name__ == "__main__":
    asyncio.run(main())