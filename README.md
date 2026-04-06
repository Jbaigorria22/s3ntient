# S3ntient 👁️ — AI-Powered Document Assistant

<div align="center">

![AWS](https://img.shields.io/badge/AWS-232F3E?style=for-the-badge&logo=amazon-aws&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-7B42BC?style=for-the-badge&logo=terraform&logoColor=white)
![Python](https://img.shields.io/badge/Python_3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-412991?style=for-the-badge&logo=openai&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)

**Upload any PDF. Ask anything. Get answers grounded in your documents.**

[**🚀 Live Demo**](https://d2uq847i13fd7d.cloudfront.net)

</div>

---

## What is S3ntient?

S3ntient is a production-grade **multi-user RAG (Retrieval Augmented Generation)** application deployed entirely on AWS. It lets you upload PDF documents and ask natural language questions about their content — answers are always based exclusively on what's in your files, never hallucinated.

Built as hands-on preparation for the **AWS SAA-C03 certification**, with a real multi-user architecture, Infrastructure as Code, and zero fixed monthly costs.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        INGESTION FLOW                       │
│                                                             │
│  User → API Gateway → auth-presign λ → S3 pre-signed URL   │
│                              ↓                              │
│                         S3 bucket                           │
│                              ↓ s3:ObjectCreated             │
│                           SQS queue                         │
│                              ↓ trigger                      │
│               proc-document λ → OpenAI Embeddings           │
│                              ↓                              │
│                     DynamoDB (vectors)                      │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                         QUERY FLOW                          │
│                                                             │
│  User → API Gateway (JWT) → query-handler λ                 │
│                              ↓                              │
│                   OpenAI Embed question                     │
│                              ↓                              │
│              Cosine similarity → DynamoDB top-5             │
│                              ↓                              │
│                  GPT-4o-mini (RAG prompt)                   │
│                              ↓                              │
│                     Response to user                        │
└─────────────────────────────────────────────────────────────┘
```

---

## AWS Services

| Service | Role |
|---|---|
| **S3** | Private document storage — SSE-S3 encryption, per-user prefixes |
| **SQS + DLQ** | Async decoupling — avoids Lambda timeouts on large PDFs |
| **Lambda (Docker)** | 3 serverless functions packaged as `linux/amd64` container images |
| **DynamoDB** | Vector store + session history — on-demand billing, TTL |
| **Cognito** | Email/password auth — JWT tokens, email verification, password reset |
| **API Gateway** | REST API with Cognito JWT authorizer — CORS configured |
| **CloudFront** | CDN over HTTPS — Origin Access Control, no public S3 |
| **ECR** | Container registry — lifecycle policy keeps only `latest` |
| **SSM Parameter Store** | Secure secret storage — OpenAI API key as SecureString |

---

## Security Design

- 🔐 **Multi-user isolation** — every S3 object and DynamoDB item is namespaced by Cognito `sub`
- 🛡️ **Least Privilege IAM** — each Lambda has its own role with minimal permissions, no wildcards
- 🔒 **No public buckets** — S3 upload via pre-signed URLs (5 min expiry), read via CloudFront OAC
- 🔑 **Encryption at rest** — SSE-S3 on all buckets, DynamoDB encrypted by default
- 🗝️ **Zero secrets in code** — API keys stored in SSM Parameter Store, retrieved at runtime

---

## How RAG Works Here

**1. Ingestion**
The PDF is downloaded from S3, parsed with PyPDF2, and split into ~500-word chunks with 50-word overlap. Each chunk is embedded with `text-embedding-3-small` (1536 dimensions) and stored in DynamoDB as `Decimal` values alongside the original text.

**2. Query**
The user's question is embedded with the same model. Cosine similarity is computed in Lambda memory against all user vectors. The top-5 most relevant chunks are assembled into a RAG prompt and sent to `gpt-4o-mini` with `temperature=0.1`.

---

## Well-Architected Framework Alignment

| Pillar | Implementation |
|---|---|
| **Security** | Cognito JWT, IAM least privilege, private S3, encrypted storage |
| **Reliability** | SQS DLQ (maxReceiveCount=3), async processing, on-demand scaling |
| **Cost Optimization** | 100% serverless, Free Tier compliant (except OpenAI API calls) |
| **Performance** | CloudFront CDN, Lambda Docker layer caching, normalized vectors |
| **Operational Excellence** | Structured JSON logs in CloudWatch, IaC with Terraform |

---

## Tech Stack

```
Infrastructure:   Terraform ~> 5.0
Runtime:          Python 3.11 on AWS Lambda (Docker image)
AI Models:        OpenAI text-embedding-3-small + GPT-4o-mini
PDF Parsing:      PyPDF2 3.0.1
Frontend:         Vanilla HTML/CSS/JS + Amazon Cognito Identity JS v6
```

---

## Project Structure

```
s3ntient/
├── infra/
│   ├── main.tf          # All AWS resources (S3, SQS, DynamoDB, Cognito,
│   │                    # API Gateway, Lambda, CloudFront, IAM, ECR)
│   ├── variables.tf     # Input variables
│   └── outputs.tf       # API URL, CloudFront URL, Cognito IDs
├── lambdas/
│   ├── Dockerfile       # linux/amd64, Python 3.11 Lambda base image
│   ├── requirements.txt
│   ├── auth_presign/
│   │   └── handler.py   # Generates S3 pre-signed URLs + lists documents
│   ├── proc_document/
│   │   └── handler.py   # PDF chunking + OpenAI embeddings → DynamoDB
│   └── query_handler/
│       └── handler.py   # Cosine search + GPT-4o-mini RAG response
└── frontend/
    └── index.html       # Single-file SPA — auth, upload, chat UI
```

---

## Deploy

**Prerequisites:** AWS CLI, Terraform, Docker Desktop

```bash
# 1. Configure AWS credentials
aws configure --profile s3ntient

# 2. Deploy infrastructure
cd infra
terraform init
terraform apply

# 3. Build and push Lambda image
cd ../lambdas
docker build --platform linux/amd64 --provenance=false -t s3ntient-lambdas:latest .
# tag + push to ECR (see deploy.ps1)

# 4. Deploy frontend
aws s3 cp frontend/index.html s3://<frontend-bucket>/index.html
aws cloudfront create-invalidation --distribution-id <dist-id> --paths "/*"
```

---

<div align="center">

Made with ☁️ by [Joaquín Baigorria](https://github.com/Jbaigorria22)

*AWS SAA-C03 hands-on preparation project*

</div>