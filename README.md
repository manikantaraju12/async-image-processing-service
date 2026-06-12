# Async Image Processing Service

## Overview

This project implements a **robust event-driven asynchronous image processing backend system**. Users upload images through an API, and the images are processed in the background by a worker service. The processed thumbnails can then be retrieved using a public URL.

The architecture follows **cloud-native distributed system principles**, using **Amazon S3 for storage and Amazon SQS for message queuing**. For local development and testing, **LocalStack** is used to simulate AWS services without requiring real AWS credentials.

The system demonstrates best practices for **asynchronous processing, message-driven architecture, containerization, and scalable backend design**.

---

# Architecture

## System Components

The application consists of three main components:

### API Service

The API service provides endpoints for users to upload images and retrieve processed thumbnails.

Responsibilities:

* Accepts image uploads via REST API
* Validates image types (JPEG, PNG)
* Generates a unique `image_id`
* Uploads raw images to an S3 bucket
* Publishes processing messages to an SQS queue
* Generates pre-signed URLs for processed images

### Worker Service

The worker service runs in the background and continuously processes messages from the queue.

Responsibilities:

* Poll messages from the SQS queue
* Download raw images from S3
* Resize images to a maximum dimension of **150 × 150 pixels**
* Maintain the original **aspect ratio**
* Apply a **“PropelHQ” watermark** to the bottom-right corner
* Upload processed images to a separate S3 bucket
* Delete processed messages from the queue
* Retry failed operations and support DLQ handling

### LocalStack

LocalStack simulates AWS services locally.

It provides:

* S3 storage
* SQS message queues

This allows the project to run **without a real AWS account**.

---

# Architecture Flow

```
Client
   │
   │ Upload Image
   ▼
API Service
   │
   │ Store Raw Image
   ▼
S3 (Raw Images Bucket)
   │
   │ Publish Message
   ▼
SQS Queue
   │
   ▼
Worker Service
   │
   │ Download Image
   │ Resize + Watermark
   ▼
S3 (Processed Images Bucket)
   │
   ▼
API returns processed image URL
```

This design enables:

* Asynchronous processing
* Fault tolerance
* Scalability
* Decoupled services

---

# Project Structure

```
async-image-processing-service
│
├── api-service
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── worker-service
│   ├── worker.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── screenshots
│
├── docker-compose.yml
├── README.md
├── .env.example
├── test.png
└── final.png
```

---


# Running the Project

From the root directory of the project, start all services:

```
docker-compose up -d
```

This will start:

* API Service
* Worker Service
* LocalStack (S3 + SQS)

---

# Creating AWS Resources in LocalStack

Open the LocalStack container:

```
docker exec -it async-image-processor-localstack-1 bash
```

Create S3 buckets:

```
awslocal s3 mb s3://raw-images-santhoshi
awslocal s3 mb s3://processed-images-santhoshi
```

Create Dead-Letter Queue:

```
awslocal sqs create-queue --queue-name image-processing-dlq-santhoshi
```

Create main queue:

```
awslocal sqs create-queue --queue-name image-processing-queue-santhoshi
```

Exit the container after creation.

---

# API Documentation

## Upload Image

### Endpoint

```
POST /images/upload
```

### Request

Multipart form data containing an image file.

Example:

```
curl -X POST http://localhost:5000/images/upload \
-F "image=@test.png"
```

### Response

```
HTTP 202 Accepted
```

```
{
  "image_id": "unique-image-id"
}
```

The image is stored in the **raw images bucket**, and a message is sent to the processing queue.

---

## Get Processed Image

### Endpoint

```
GET /images/processed/{image_id}
```

### Example

```
curl http://localhost:5000/images/processed/<image_id>
```

### Response

```
{
  "image_id": "unique-image-id",
  "url": "https://bucket-url/processed-image"
}
```

If the image has not yet been processed, the API returns:

```
404 Not Found
```

---

# Image Processing Behavior

Each uploaded image goes through the following steps:

1. Download raw image from S3
2. Resize image to a maximum dimension of **150 × 150 pixels**
3. Maintain the original **aspect ratio**
4. Apply the watermark text **“PropelHQ”**
5. Save the processed image as

```
{image_id}_thumbnail.png
```

6. Upload the processed image to the processed images bucket.

---

# Error Handling and Reliability

The system includes multiple reliability mechanisms:

### Input Validation

Invalid image formats return:

```
HTTP 400 Bad Request
```

### Missing Processed Images

```
HTTP 404 Not Found
```

### Worker Reliability

The worker implements:

* Retry logic for transient failures
* Exponential backoff
* Dead-Letter Queue support

Messages that repeatedly fail processing are routed to the **DLQ**.

### Idempotent Processing

The worker ensures that repeated message processing does not corrupt system state.

---

### Logging
Both services use structured logging to improve observability.

Logs include:

* Processing status
* Image IDs
* Error messages
* Queue operations

This helps with debugging and monitoring.

---
### Conclusion

This project demonstrates a scalable and event-driven backend architecture for asynchronous image processing using S3, SQS, and background workers. By decoupling the API and processing services, the system ensures reliability, fault tolerance, and efficient handling of image processing tasks. The containerized setup with Docker and LocalStack makes the system easy to deploy, test, and extend for real-world cloud applications.
