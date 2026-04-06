# S3ntient — AI-Powered Document Assistant

A production-grade, multi-user RAG (Retrieval Augmented Generation) application deployed on AWS. Upload any PDF and ask questions about its content in natural language.

**Live demo:** https://d2uq847i13fd7d.cloudfront.net

---

## Architecture

![Architecture](https://i.imgur.com/placeholder.png)

### AWS Services Used

| Service | Purpose |
|---|---|
| **S3** | Private document storage with SSE-S3 encryption |
| **SQS + DLQ** | Async decoupling of upload and processing pipeline |
| **Lambda (Docker)** | 3 serverless functions packaged as container images |
| **DynamoDB** | Vector store + session history (on-demand billing) |
| **Cognito** | Multi-user authentication with JWT tokens |
| **API Gateway** | REST API with Cognito authorizer |
| **CloudFront** | CDN serving the frontend over HTTPS |
| **ECR** | Container registry for Lambda images |
| **SSM Parameter Store** | Secure secret management (OpenAI API key) |

---

## How It Works

### Document Ingestion (Async)
1. User uploads a PDF → stored in private S3 bucket
2. S3 triggers SQS message
3. Lambda reads the PDF, chunks the text (~500 words per chunk)
4. Each chunk is embedded via **OpenAI text-embedding-3-small**
5. Vectors stored in DynamoDB with user isolation

### Query Flow (Sync)
1. User submits a question → API Gateway validates JWT
2. Question is embedded with the same model
3. Cosine similarity search against user's vectors in DynamoDB
4. Top-5 relevant chunks sent as context to **GPT-4o-mini**
5. Response returned to the user

---

## Security

- **Multi-user isolation:** Each user's data is namespaced by Cognito `sub` in S3 and DynamoDB
- **Least Privilege IAM:** Each Lambda has its own role with minimal permissions
- **No public buckets:** S3 access only via pre-signed URLs (5 min expiry)
- **Encryption at rest:** SSE-S3 on all buckets
- **Secrets management:** API keys stored in SSM Parameter Store, never in code

---

## Tech Stack

- **IaC:** Terraform
- **Runtime:** Python 3.11 on AWS Lambda (Docker image)
- **AI:** OpenAI API (text-embedding-3-small + GPT-4o-mini)
- **Frontend:** Vanilla HTML/CSS/JS with Amazon Cognito Identity JS

---

## AWS Well-Architected Framework Alignment

- **Security:** Cognito auth, IAM least privilege, private S3, encrypted storage
- **Reliability:** SQS Dead Letter Queue, async processing, on-demand DynamoDB
- **Cost Optimization:** 100% serverless, Free Tier compliant (except OpenAI API)
- **Performance:** CloudFront CDN, Lambda cold start optimization with Docker layers

---

## Project Structure