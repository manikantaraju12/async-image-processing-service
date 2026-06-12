from flask import Flask, request, jsonify
import boto3
import uuid
import json
import os
from botocore.config import Config

app = Flask(__name__)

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

@app.route("/images/upload", methods=["POST"])
def upload_image():
    if "image" not in request.files:
        return jsonify({"error": "No image file provided"}), 400

    image = request.files["image"]
    image_id = str(uuid.uuid4())
    s3_key = f"original/{image_id}.png"

    try:
        s3.upload_fileobj(image, RAW_BUCKET, s3_key)

        queue_url = sqs.get_queue_url(
            QueueName=QUEUE_NAME
        )["QueueUrl"]

        sqs.send_message(
            QueueUrl=queue_url,
            MessageBody=json.dumps({
                "image_id": image_id,
                "s3_key": s3_key
            })
        )

        return jsonify({
            "image_id": image_id,
            "message": "Image upload initiated"
        }), 202

    except Exception as e:
        print("UPLOAD ERROR:", e, flush=True)
        return jsonify({"error": "Internal server error"}), 500


@app.route("/images/processed/<image_id>", methods=["GET"])
def get_processed_image(image_id):
    try:
        key = f"{image_id}_thumbnail.png"

        s3.head_object(
            Bucket=PROCESSED_BUCKET,
            Key=key
        )

        url = s3.generate_presigned_url(
            ClientMethod="get_object",
            Params={
                "Bucket": PROCESSED_BUCKET,
                "Key": key,
                "ResponseContentType": "image/png"
            },
            ExpiresIn=3600
        ).replace("localstack", "localhost")

        return jsonify({"url": url}), 200

    except Exception:
        return jsonify({"error": "Processed image not found"}), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
