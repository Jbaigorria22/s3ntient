import json
import boto3
import logging
import os
import time
from openai import OpenAI
from botocore.exceptions import ClientError
from boto3.dynamodb.conditions import Key

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
ssm_client = boto3.client("ssm")

VECTORS_TABLE = os.environ["VECTORS_TABLE"]
SESSIONS_TABLE = os.environ["SESSIONS_TABLE"]
TOP_K = 5

def _get_openai_client():
    response = ssm_client.get_parameter(
        Name="/s3ntient/dev/openai-api-key",
        WithDecryption=True
    )
    return OpenAI(api_key=response["Parameter"]["Value"])

def lambda_handler(event, context):
    try:
        user_id = event["requestContext"]["authorizer"]["claims"]["sub"]
        body = json.loads(event.get("body", "{}"))
        question = body.get("question", "").strip()
        session_id = body.get("session_id", user_id)

        if not question:
            return _response(400, {"error": "question is required"})

        logger.info(json.dumps({
            "event": "query_received",
            "user_id": user_id,
            "session_id": session_id,
            "question_length": len(question)
        }))

        client = _get_openai_client()

        # 1. Embed la pregunta
        question_embedding = _generate_embedding(client, question)

        # 2. Buscar chunks similares
        s3_key = body.get("s3_key")
        relevant_chunks = _search_similar_chunks(user_id, question_embedding, s3_key)

        if not relevant_chunks:
            return _response(200, {
                "answer": "No processed documents found for your account. Please upload a PDF first.",
                "session_id": session_id,
                "sources": []
            })

        # 3. Construir contexto RAG
        context_text = "\n\n---\n\n".join([
            f"Fragment {i+1}:\n{chunk['text']}"
            for i, chunk in enumerate(relevant_chunks)
        ])

        # 4. Generar respuesta con GPT-4o-mini
        answer = _generate_answer(client, question, context_text)

        # 5. Guardar sesión
        _save_to_session(session_id, user_id, question, answer)

        logger.info(json.dumps({
            "event": "query_complete",
            "user_id": user_id,
            "chunks_used": len(relevant_chunks)
        }))

        return _response(200, {
            "answer": answer,
            "session_id": session_id,
            "sources": [c["s3_key"] for c in relevant_chunks]
        })

    except KeyError as e:
        logger.error(json.dumps({"event": "auth_error", "error": str(e)}))
        return _response(401, {"error": "Unauthorized"})

    except ClientError as e:
        logger.error(json.dumps({"event": "aws_error", "error": str(e)}))
        return _response(500, {"error": "Internal error"})

    except Exception as e:
        logger.error(json.dumps({"event": "unexpected_error", "error": str(e)}))
        return _response(500, {"error": "Internal error"})

def _generate_embedding(client, text):
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    return response.data[0].embedding

def _search_similar_chunks(user_id, query_embedding, s3_key=None):
    table = dynamodb.Table(VECTORS_TABLE)
    response = table.query(
        KeyConditionExpression=Key("user_id").eq(user_id)
    )
    items = response.get("Items", [])
    if not items:
        return []

    # Filtrar por archivo si se especifica
    if s3_key:
        items = [item for item in items if item.get("s3_key") == s3_key]

    if not items:
        return []

    scored = []
    for item in items:
        score = sum(float(a) * float(b) for a, b in zip(query_embedding, item["embedding"]))
        scored.append({
            "text": item["text"],
            "s3_key": item.get("s3_key", ""),
            "score": score
        })

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:TOP_K]

def _generate_answer(client, question, context):
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": "You are a helpful assistant that answers questions based exclusively on the provided context. If the answer is not in the context, clearly state that you cannot find that information in the available documents."
            },
            {
                "role": "user",
                "content": f"CONTEXT:\n{context}\n\nQUESTION:\n{question}"
            }
        ],
        max_tokens=1024,
        temperature=0.1
    )
    return response.choices[0].message.content

def _save_to_session(session_id, user_id, question, answer):
    table = dynamodb.Table(SESSIONS_TABLE)
    table.put_item(Item={
        "user_id": user_id,
        "session_id": f"{session_id}#{int(time.time())}",
        "question": question,
        "answer": answer,
        "timestamp": int(time.time()),
        "expires_at": int(time.time()) + (30 * 24 * 60 * 60)
    })

def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps(body)
    }