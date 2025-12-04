<div align="center">

# 🐾 AI Pet Portrait Generator

**Transform your pet photos into stunning themed portraits using AI**

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.119-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![AWS Lambda](https://img.shields.io/badge/AWS-Lambda-FF9900?logo=awslambda&logoColor=white)](https://aws.amazon.com/lambda/)
[![Terraform](https://img.shields.io/badge/Terraform-IaC-7B42BC?logo=terraform&logoColor=white)](https://terraform.io)

</div>

---

## Overview

A serverless API that transforms pet photos into beautifully styled portraits using cutting-edge AI models. Upload a photo of your pet and receive multiple AI-generated variations across different themes — from festive holiday styles to cozy lifestyle portraits.

Built with performance in mind, the system processes multiple image variations concurrently and supports both synchronous and asynchronous generation modes to handle varying workloads.

## ✨ Features

| Feature | Description |
|---------|-------------|
| **🎨 Themed Transformations** | Valentine's Day, Christmas, Hanukkah, and Cozy lifestyle themes |
| **⚡ Concurrent Processing** | Generate multiple variations simultaneously for faster results |
| **🔄 Async Job Queue** | Background processing with real-time status polling for long-running jobs |
| **🛡️ Rate Limiting** | Built-in daily request limits with Redis-backed tracking |
| **☁️ Serverless Architecture** | Auto-scaling AWS Lambda deployment with zero server management |
| **🔗 Shopify Integration** | Ready-to-use proxy endpoints for Shopify storefront apps |

## 🏗️ Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Client App    │────▶│   API Gateway    │────▶│   AWS Lambda    │
│   (Shopify)     │     │                  │     │   (FastAPI)     │
└─────────────────┘     └──────────────────┘     └────────┬────────┘
                                                          │
                    ┌─────────────────────────────────────┼─────────────────────────────────────┐
                    │                                     │                                     │
                    ▼                                     ▼                                     ▼
          ┌─────────────────┐               ┌─────────────────────┐               ┌─────────────────┐
          │   Amazon S3     │               │   Replicate API     │               │  Upstash Redis  │
          │  (Image Store)  │               │  (AI Generation)    │               │   (Caching)     │
          └─────────────────┘               └─────────────────────┘               └─────────────────┘
```

### Deployment Pipeline

```
Code Push  ──▶  AWS CodeBuild  ──▶  Amazon ECR  ──▶  Lambda Update
                 (Docker)           (Registry)       (Auto-deploy)
```

## 🛠️ Technology Stack

### Backend & Runtime
- **[FastAPI](https://fastapi.tiangolo.com/)** — High-performance async Python web framework
- **[Mangum](https://mangum.io/)** — ASGI adapter for AWS Lambda
- **[Pydantic](https://docs.pydantic.dev/)** — Data validation and settings management
- **[SQLAlchemy](https://www.sqlalchemy.org/)** + **[Alembic](https://alembic.sqlalchemy.org/)** — ORM and database migrations

### AI & Image Processing
- **[Replicate](https://replicate.com/)** — AI model hosting (Seedream 4, Nano-Banana)
- **[Pillow](https://pillow.readthedocs.io/)** — Image processing utilities

### Cloud Infrastructure
- **[AWS Lambda](https://aws.amazon.com/lambda/)** — Serverless compute
- **[Amazon S3](https://aws.amazon.com/s3/)** — Object storage for images
- **[Amazon ECR](https://aws.amazon.com/ecr/)** — Container registry
- **[AWS CodeBuild](https://aws.amazon.com/codebuild/)** — CI/CD pipeline

### Caching & Database
- **[Upstash Redis](https://upstash.com/)** — Serverless Redis for rate limiting and job queues
- **[PostgreSQL](https://www.postgresql.org/)** — Relational database for metadata

### Infrastructure as Code
- **[Terraform](https://www.terraform.io/)** — Infrastructure provisioning and management


## 🚀 Getting Started

### Prerequisites

- Python 3.13+
- [uv](https://docs.astral.sh/uv/) package manager
- AWS account (for deployment)
- Replicate API account

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/Hassan-Mehmood/AI-Image-generator.git
   cd AI-Image-generator
   ```

2. **Install dependencies**
   ```bash
   uv sync
   ```

3. **Activate virtual environment**

   **Windows:**
   ```powershell
   .\.venv\Scripts\activate
   ```

   **macOS/Linux:**
   ```bash
   source .venv/bin/activate
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   ```

   Edit `.env` with your credentials:
   ```ini
   # AI Generation
   REPLICATE_API_TOKEN=r8_xxxxxxxxxxxxxxxxxxxxx

   # Shopify Integration
   ALLOWED_SHOP=your-shop.myshopify.com

   # Redis (Rate Limiting)
   UPSTASH_REDIS_REST_URL=https://xxx.upstash.io
   UPSTASH_REDIS_REST_TOKEN=AxxxxxxxxxxxxxxxxxxxxxxxxxxxxQ==

   # AWS Storage
   S3_BUCKET_NAME=your-bucket-name

   # Lambda Configuration
   USE_LAMBDA_ASYNC_INVOCATION=true
   LAMBDA_FUNCTION_NAME=YourLambdaFunction
   ```

### Running Locally

```bash
uv run main.py
```

The API will be available at `http://localhost:7999`

## ☁️ Deployment

### Infrastructure Setup

1. **Initialize Terraform**
   ```bash
   cd terraform
   terraform init
   ```

2. **Review and apply changes**
   ```bash
   terraform plan
   terraform apply
   ```

### CI/CD Pipeline

The project includes a `buildspec.yml` for AWS CodeBuild that automatically:
1. Builds the Docker image
2. Pushes to Amazon ECR
3. Updates the Lambda function

## 📁 Project Structure

```
├── main.py                 # Lambda handler & FastAPI entry point
├── src/
│   ├── __init__.py         # App initialization & middleware
│   ├── config.py           # Environment configuration
│   ├── agent/
│   │   └── ImageGenerator.py   # Replicate API integration
│   ├── database/
│   │   ├── database.py     # Database connection
│   │   ├── db_models.py    # SQLAlchemy models
│   │   └── redis.py        # Redis client
│   ├── routers/
│   │   └── shopify_router.py   # API endpoints
│   ├── types/
│   │   └── models.py       # Pydantic schemas
│   └── utils/
│       ├── cache.py        # Rate limiting & job management
│       ├── constants.py    # Theme definitions
│       ├── functions.py    # Core generation logic
│       └── s3.py           # S3 upload utilities
├── migrations/             # Alembic database migrations
├── terraform/              # Infrastructure as Code
├── Dockerfile              # Lambda container image
├── pyproject.toml          # Dependencies & project metadata
└── buildspec.yml           # AWS CodeBuild configuration
```

## 🔑 Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `REPLICATE_API_TOKEN` | ✅ | API token from [Replicate](https://replicate.com/account/api-tokens) |
| `ALLOWED_SHOP` | ✅ | Authorized Shopify store domain |
| `S3_BUCKET_NAME` | ✅ | S3 bucket for image storage |
| `UPSTASH_REDIS_REST_URL` | ⚠️ | Redis URL (optional, disables rate limiting if not set) |
| `UPSTASH_REDIS_REST_TOKEN` | ⚠️ | Redis authentication token |
| `LAMBDA_FUNCTION_NAME` | ⚠️ | Lambda function name for async invocation |
| `USE_LAMBDA_ASYNC_INVOCATION` | ⚠️ | Enable/disable async processing (`true`/`false`) |
| `DATABASE_URL` | ⚠️ | PostgreSQL connection string |


## 👤 Author

**Hassan Mehmood** — Lead Developer

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/hassanmehmoodd)


---

<div align="center">

**Built with ❤️ using FastAPI and AWS**

</div>
