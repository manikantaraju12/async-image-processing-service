print("🚀 Worker booting...", flush=True)

import boto3
import json
import os
import time
from PIL import Image, ImageDraw, ImageFont
from botocore.config import Config
from botocore.exceptions import ClientError

AWS_REGION = os.getenv("AWS_REGION")
AWS_ENDPOINT_URL = os.getenv("AWS_ENDPOINT_URL")
RAW_BUCKET = os.getenv("RAW_BUCKET")
PROCESSED_BUCKET = os.getenv("PROCESSED_BUCKET")
QUEUE_NAME = os.getenv("SQS_QUEUE_NAME")

aws_config = Config(
    region_name=AWS_REGION,
    s3={"addressing_style": "path"}
)

s3 = boto3.client(
    "s3",
    endpoint_url=AWS_ENDPOINT_URL,
    config=aws_config
)

sqs = boto3.client(
    "sqs",
    endpoint_url=AWS_ENDPOINT_URL,
    region_name=AWS_REGION
)

# -----------------------------
# WAIT FOR QUEUE (CLEAN START)
# -----------------------------
queue_url = None
while queue_url is None:
    try:
        queue_url = sqs.get_queue_url(QueueName=QUEUE_NAME)["QueueUrl"]
    except ClientError:
        print("⏳ Waiting for SQS queue to be ready...", flush=True)
        time.sleep(2)

print(f"📬 Connected to queue: {queue_url}", flush=True)

# -----------------------------
# WORKER LOOP WITH EXP BACKOFF
# -----------------------------
retry_count = 0

while True:
    try:
        response = sqs.receive_message(
            QueueUrl=queue_url,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=10
        )

        if "Messages" not in response:
            retry_count = 0
            continue

        message = response["Messages"][0]
        receipt_handle = message["ReceiptHandle"]
        body = json.loads(message["Body"])

        image_id = body["image_id"]
        s3_key = body["s3_key"]

        print(f"🖼 Processing {image_id}", flush=True)

        # Download
        s3.download_file(RAW_BUCKET, s3_key, "/tmp/input.png")

        img = Image.open("/tmp/input.png")
        img.thumbnail((150, 150))

        draw = ImageDraw.Draw(img)
        font = ImageFont.load_default()
        text = "PropelHQ"

        bbox = draw.textbbox((0, 0), text, font=font)
        x = img.width - (bbox[2] - bbox[0]) - 5
        y = img.height - (bbox[3] - bbox[1]) - 5

        draw.text((x, y), text, fill="white", font=font)

        output_path = "/tmp/output.png"
        img.save(output_path)

        output_key = f"{image_id}_thumbnail.png"
        s3.upload_file(output_path, PROCESSED_BUCKET, output_key)

        sqs.delete_message(
            QueueUrl=queue_url,
            ReceiptHandle=receipt_handle
        )

        print(f"✅ Done {image_id}", flush=True)
        retry_count = 0  # reset on success

    except Exception as e:
        retry_count += 1
        backoff = min(2 ** retry_count, 30)
        print(f"🔥 Worker error: {e} — retrying in {backoff}s", flush=True)
        time.sleep(backoff)
