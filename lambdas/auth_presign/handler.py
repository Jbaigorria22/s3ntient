import json
import boto3
import logging
import os
from botocore.exceptions import ClientError

# Configuración de logs estructurados para CloudWatch
logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3_client = boto3.client("s3")
BUCKET_NAME = os.environ["BUCKET_NAME"]
URL_EXPIRATION = int(os.environ.get("URL_EXPIRATION", "300"))


def lambda_handler(event, context):
    """
    Genera una URL pre-firmada de S3 para que el frontend
    suba un PDF directamente sin pasar por Lambda.
    """
    try:
        # Extraer user_id del token JWT validado por API Gateway
        user_id = event["requestContext"]["authorizer"]["claims"]["sub"]
        
        # Extraer nombre del archivo del body
        body = json.loads(event.get("body", "{}"))
        filename = body.get("filename")
        
        if not filename:
            return _response(400, {"error": "filename es requerido"})
        
        if not filename.lower().endswith(".pdf"):
            return _response(400, {"error": "Solo se permiten archivos PDF"})
        
        # El objeto en S3 vive bajo el prefijo del usuario
        # Esto garantiza aislamiento total entre usuarios
        s3_key = f"{user_id}/{filename}"
        
        logger.info(json.dumps({
            "event": "presign_requested",
            "user_id": user_id,
            "s3_key": s3_key
        }))
        
        # Generar URL pre-firmada — expira en 5 minutos
        presigned_url = s3_client.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": BUCKET_NAME,
                "Key": s3_key,
                "ContentType": "application/pdf"
            },
            ExpiresIn=URL_EXPIRATION
        )
        
        logger.info(json.dumps({
            "event": "presign_generated",
            "user_id": user_id,
            "s3_key": s3_key,
            "expires_in": URL_EXPIRATION
        }))
        
        return _response(200, {
            "upload_url": presigned_url,
            "s3_key": s3_key,
            "expires_in": URL_EXPIRATION
        })

    except KeyError as e:
        logger.error(json.dumps({
            "event": "auth_error",
            "error": f"Token inválido o campo faltante: {str(e)}"
        }))
        return _response(401, {"error": "No autorizado"})

    except ClientError as e:
        logger.error(json.dumps({
            "event": "s3_error",
            "error": str(e)
        }))
        return _response(500, {"error": "Error generando URL"})


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps(body)
    }

def list_documents_handler(event, context):
    """Lista los PDFs subidos por el usuario."""
    try:
        user_id = event["requestContext"]["authorizer"]["claims"]["sub"]

        response = s3_client.list_objects_v2(
            Bucket=BUCKET_NAME,
            Prefix=f"{user_id}/"
        )

        documents = []
        for obj in response.get("Contents", []):
            key = obj["Key"]
            filename = key.split("/")[-1]
            if filename.endswith(".pdf"):
                documents.append({
                    "s3_key": key,
                    "filename": filename,
                    "size": obj["Size"],
                    "uploaded_at": obj["LastModified"].isoformat()
                })

        return _response(200, {"documents": documents})

    except KeyError as e:
        return _response(401, {"error": "Unauthorized"})
    except ClientError as e:
        return _response(500, {"error": str(e)})