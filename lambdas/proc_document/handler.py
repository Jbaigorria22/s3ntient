import json
import boto3
import logging
import os
import io
import uuid
from openai import OpenAI
from botocore.exceptions import ClientError
from decimal import Decimal

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3_client = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
ssm_client = boto3.client("ssm")

BUCKET_NAME = os.environ["BUCKET_NAME"]
VECTORS_TABLE = os.environ["VECTORS_TABLE"]
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

def _get_openai_client():
    response = ssm_client.get_parameter(
        Name="/s3ntient/dev/openai-api-key",
        WithDecryption=True
    )
    return OpenAI(api_key=response["Parameter"]["Value"])

def lambda_handler(event, context):
    table = dynamodb.Table(VECTORS_TABLE)
    for record in event["Records"]:
        try:
            _process_sqs_record(record, table)
        except Exception as e:
            logger.error(json.dumps({
                "event": "record_failed",
                "error": str(e)
            }))
            raise
    return {"statusCode": 200, "body": "OK"}

def _process_sqs_record(record, table):
    body = json.loads(record["body"])
    s3_event = json.loads(body["Message"]) if "Message" in body else body

    for s3_record in s3_event.get("Records", []):
        bucket = s3_record["s3"]["bucket"]["name"]
        from urllib.parse import unquote_plus
        key = unquote_plus(s3_record["s3"]["object"]["key"])
        user_id = key.split("/")[0]

        logger.info(json.dumps({
            "event": "processing_started",
            "user_id": user_id,
            "s3_key": key
        }))

        pdf_text = _download_and_extract_text(bucket, key)

        if not pdf_text.strip():
            logger.warning(json.dumps({"event": "empty_pdf", "s3_key": key}))
            return

        chunks = _chunk_text(pdf_text, CHUNK_SIZE, CHUNK_OVERLAP)

        logger.info(json.dumps({
            "event": "chunks_created",
            "user_id": user_id,
            "total_chunks": len(chunks)
        }))

        client = _get_openai_client()

        for i, chunk_text in enumerate(chunks):
            embedding = _generate_embedding(client, chunk_text)
            table.put_item(Item={
                "user_id": user_id,
                "chunk_id": str(uuid.uuid4()),
                "text": chunk_text,
                "embedding": embedding,
                "s3_key": key,
                "chunk_index": i
            })

        logger.info(json.dumps({
            "event": "processing_complete",
            "user_id": user_id,
            "chunks_stored": len(chunks)
        }))

def _download_and_extract_text(bucket, key):
    import PyPDF2
    response = s3_client.get_object(Bucket=bucket, Key=key)
    pdf_bytes = response["Body"].read()
    reader = PyPDF2.PdfReader(io.BytesIO(pdf_bytes))
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text

def _chunk_text(text, chunk_size, overlap):
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        start += chunk_size - overlap
    return chunks

def _generate_embedding(client, text):
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    # DynamoDB no acepta float — convertir a Decimal
    return [Decimal(str(x)) for x in response.data[0].embedding]