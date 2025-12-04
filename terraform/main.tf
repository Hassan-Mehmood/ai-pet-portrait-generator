# Main Terraform configuration file

terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.92"
    }
  }

  required_version = ">= 1.13.4"
}

data "aws_caller_identity" "current" {}

# Configure the AWS Provider
provider "aws" {
  region = var.AWS_REGION

  default_tags {
    tags = {
      Environment = var.ENVIRONMENT
      Project     = var.PROJECT_NAME
      ManagedBy   = "Terraform"
    }
  }
}

# ===============================
# S3 Bucket
# ===============================
resource "aws_s3_bucket" "moon_and_mut" {
  bucket = "${var.PROJECT_NAME}-${var.ENVIRONMENT}-s3"

  tags = {
    Name        = "${var.PROJECT_NAME}-${var.ENVIRONMENT}"
    Environment = var.ENVIRONMENT
    ManagedBy   = "Terraform"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "moon_and_mut" {
  bucket = aws_s3_bucket.moon_and_mut.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "moon_and_mut" {
  bucket = aws_s3_bucket.moon_and_mut.id

  block_public_acls       = false
  ignore_public_acls      = false
  block_public_policy     = false
  restrict_public_buckets = false
}

# No needed as of now, but can be added later
resource "aws_s3_bucket_cors_configuration" "moon_and_mut" {
  bucket = aws_s3_bucket.moon_and_mut.id

  cors_rule {
    allowed_headers = ["*"]
    allowed_methods = ["GET", "POST", "PUT", "HEAD"]
    allowed_origins = ["*"]  # Consider restricting to your Shopify domain
    expose_headers  = ["ETag", "x-amz-server-side-encryption", "x-amz-request-id", "x-amz-id-2"]
    max_age_seconds = 3000
  }
}

resource "aws_s3_bucket_policy" "moon_and_mut" {
  bucket = aws_s3_bucket.moon_and_mut.id

    depends_on = [
    aws_s3_bucket_public_access_block.moon_and_mut
  ]

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = "*"
        Action = [
          "s3:GetObject"
        ]
        Resource = "arn:aws:s3:::${aws_s3_bucket.moon_and_mut.bucket}/*"
      }
    ]
  })
}


# ===============================
# Elastic Container Registry
  # storing our docker images
# ===============================
resource "aws_ecr_repository" "moon_and_mut" {
  name                 = "${var.PROJECT_NAME}-ecr"
  image_tag_mutability = "MUTABLE"

  tags = {
    Name        = "${var.PROJECT_NAME}-${var.ENVIRONMENT}"
    Environment = var.ENVIRONMENT
    ManagedBy   = "Terraform"
  }
}

resource "aws_ecr_lifecycle_policy" "moon_and_mut" {
    repository = aws_ecr_repository.moon_and_mut.name

    policy = jsonencode({
        rules = [
        {
            rulePriority = 1
            description  = "Keep last 5 images"
            selection = {
                tagStatus   = "any"
                countType   = "imageCountMoreThan"
                countNumber = 5
            }
            action = {
                type = "expire"
                }
            }
        ]
    })
}

# ===============================
# Lambda Function
# ===============================
resource "aws_lambda_function" "moon_and_mut" {
  function_name = "${var.PROJECT_NAME}-lambda"
  role          = aws_iam_role.lambda.arn
  package_type  = "Image"
  image_uri     = "${aws_ecr_repository.moon_and_mut.repository_url}:latest"

  memory_size = 2048  # Increased for better CPU performance during image generation
  timeout     = 300   # 5 minutes - enough for background processing jobs

  architectures = ["x86_64"]

  environment {
    variables = {
      # Sensitive values from Terraform variables
      REPLICATE_API_TOKEN = var.REPLICATE_API_TOKEN
      SUPABASE_URL        = var.SUPABASE_URL
      SUPABASE_KEY        = var.SUPABASE_KEY
      DATABASE_URL        = var.DATABASE_URL
      ALLOWED_SHOP        = var.ALLOWED_SHOP
      UPSTASH_REDIS_REST_URL = var.UPSTASH_REDIS_REST_URL
      UPSTASH_REDIS_REST_TOKEN = var.UPSTASH_REDIS_REST_TOKEN
      S3_BUCKET_NAME = var.S3_BUCKET_NAME

      # Non-sensitive configuration values
      API_HOST            = var.API_HOST
      API_PORT            = var.API_PORT
      API_TITLE           = var.API_TITLE
      API_DESCRIPTION     = var.API_DESCRIPTION
      API_VERSION         = var.API_VERSION
      MAX_FILE_SIZE       = var.MAX_FILE_SIZE
      ALLOWED_EXTENSIONS  = var.ALLOWED_EXTENSIONS
      LOG_LEVEL           = var.LOG_LEVEL
      OUTPUT_DIR          = var.OUTPUT_DIR
      
      # Lambda async invocation configuration
      USE_LAMBDA_ASYNC_INVOCATION = "true"
      LAMBDA_FUNCTION_NAME        = "${var.PROJECT_NAME}-lambda"
    }
  }

  lifecycle {
    ignore_changes = [
      image_uri
    ]
  }

  logging_config {
    log_format = "Text"
  }

  depends_on = [aws_cloudwatch_log_group.moon_and_mut]

  tags = {
    Name        = "${var.PROJECT_NAME}-${var.ENVIRONMENT}"
    Environment = var.ENVIRONMENT
    ManagedBy   = "Terraform"
  }
}

resource "aws_iam_role" "lambda" {
  name = "${var.PROJECT_NAME}-${var.ENVIRONMENT}-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "lambda.amazonaws.com"
      }
    }]
  })
}

resource "aws_iam_role_policy_attachment" "lambda_basic" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "lambda_ecr" {
  name = "${var.PROJECT_NAME}-${var.ENVIRONMENT}-lambda-ecr-policy"
  role = aws_iam_role.lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "ecr:GetDownloadUrlForLayer",
          "ecr:BatchGetImage",
          "ecr:BatchCheckLayerAvailability"
        ]
        Resource = aws_ecr_repository.moon_and_mut.arn
      },
      {
        Effect = "Allow"
        Action = [
          "ecr:GetAuthorizationToken"
        ]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject"
        ]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "lambda:InvokeFunction"
        ]
        Resource = [aws_lambda_function.moon_and_mut.arn, "${aws_lambda_function.moon_and_mut.arn}:*"]
      }
    ]
  })
}



# ===============================
# CloudWatch Log Group
# ===============================

resource "aws_cloudwatch_log_group" "moon_and_mut" {
  name              = "/aws/lambda/${var.PROJECT_NAME}-lambda"
  retention_in_days = 7

  tags = {
    Application = "${var.PROJECT_NAME}-lambda"
    Environment = var.ENVIRONMENT
    Project     = var.PROJECT_NAME
    ManagedBy   = "Terraform"
  }
}

# Lambda Function URL (optional - for direct access)
resource "aws_lambda_function_url" "moon_and_mut" {
  function_name      = aws_lambda_function.moon_and_mut.function_name
  authorization_type = "NONE"

  cors {
    allow_credentials = true
    allow_origins     = ["*"]
    allow_methods     = ["*"]
    allow_headers     = ["*"]
    max_age           = 86400
  }
}

# ===============================
# API Gateway (optional - for custom domain, throttling, etc.)
# ===============================
resource "aws_apigatewayv2_api" "moon_and_mut" {
  name          = "${var.PROJECT_NAME}-${var.ENVIRONMENT}-api"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins = ["*"]
    allow_methods = ["*"]
    allow_headers = ["*"]
  }
}

resource "aws_apigatewayv2_integration" "moon_and_mut" {
  api_id           = aws_apigatewayv2_api.moon_and_mut.id
  integration_type = "AWS_PROXY"
  integration_uri  = aws_lambda_function.moon_and_mut.invoke_arn
}

resource "aws_apigatewayv2_route" "moon_and_mut" {
  api_id    = aws_apigatewayv2_api.moon_and_mut.id
  route_key = "$default"
  target    = "integrations/${aws_apigatewayv2_integration.moon_and_mut.id}"
}

resource "aws_apigatewayv2_stage" "moon_and_mut" {
  api_id      = aws_apigatewayv2_api.moon_and_mut.id
  name        = "$default"
  auto_deploy = true

  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.api_gateway.arn
    format = jsonencode({
      requestId      = "$context.requestId"
      ip             = "$context.identity.sourceIp"
      requestTime    = "$context.requestTime"
      httpMethod     = "$context.httpMethod"
      routeKey       = "$context.routeKey"
      status         = "$context.status"
      protocol       = "$context.protocol"
      responseLength = "$context.responseLength"
    })
  }
}

resource "aws_cloudwatch_log_group" "api_gateway" {
  name              = "/aws/apigateway/${var.PROJECT_NAME}-${var.ENVIRONMENT}"
  retention_in_days = 7
}

resource "aws_lambda_permission" "api_gateway" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.moon_and_mut.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.moon_and_mut.execution_arn}/*/*"
}


# ===============================
# CodeBuild IAM Role
# ===============================
resource "aws_iam_role" "codebuild" {
  name = "${var.PROJECT_NAME}-${var.ENVIRONMENT}-codebuild-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "codebuild.amazonaws.com"
      }
    }
    ]
  })
}

resource "aws_iam_role_policy" "codebuild" {
  name = "${var.PROJECT_NAME}-${var.ENVIRONMENT}-codebuild-policy"
  role = aws_iam_role.codebuild.name

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = [
          "arn:aws:logs:${var.AWS_REGION}:${data.aws_caller_identity.current.account_id}:log-group:/aws/codebuild/${var.PROJECT_NAME}-${var.ENVIRONMENT}",
          "arn:aws:logs:${var.AWS_REGION}:${data.aws_caller_identity.current.account_id}:log-group:/aws/codebuild/${var.PROJECT_NAME}-${var.ENVIRONMENT}:*"
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "ecr:GetAuthorizationToken",
          "ecr:BatchCheckLayerAvailability",
          "ecr:GetDownloadUrlForLayer",
          "ecr:BatchGetImage",
          "ecr:PutImage",
          "ecr:InitiateLayerUpload",
          "ecr:UploadLayerPart",
          "ecr:CompleteLayerUpload"
        ]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "codestar-connections:UseConnection",
          "codestar-connections:GetConnectionToken"

        ]
        Resource = var.GITHUB_CODE_STAR_CONNECTION_ARN
      },
      {
        Effect = "Allow"
        Action = [
          "lambda:UpdateFunctionCode",
          "lambda:GetFunction",
          "lambda:GetFunctionConfiguration"
        ]
        Resource = aws_lambda_function.moon_and_mut.arn
      }
    ]
  })
}

# ===============================
# CloudWatch Log Group for CodeBuild
# ===============================
resource "aws_cloudwatch_log_group" "codebuild" {
  name              = "/aws/codebuild/${var.PROJECT_NAME}-${var.ENVIRONMENT}"
  retention_in_days = 7
}

# ===============================
# CodeBuild Project
# ===============================
resource "aws_codebuild_project" "moon_and_mut" {
  name          = "${var.PROJECT_NAME}-${var.ENVIRONMENT}"
  description   = "Build and deploy ${var.PROJECT_NAME} FastAPI application"
  service_role  = aws_iam_role.codebuild.arn

  source_version = var.GITHUB_BRANCH

  artifacts {
    type = "NO_ARTIFACTS"
  }

  environment {
    compute_type                = "BUILD_GENERAL1_SMALL"
    image                      = "aws/codebuild/standard:7.0"
    type                       = "LINUX_CONTAINER"
    privileged_mode            = true
    image_pull_credentials_type = "CODEBUILD"

    environment_variable {
      name  = "AWS_ACCOUNT_ID"
      value = data.aws_caller_identity.current.account_id
    }

    environment_variable {
      name  = "AWS_REGION"
      value = var.AWS_REGION
    }

    environment_variable {
      name  = "ECR_REPOSITORY_URI"
      value = aws_ecr_repository.moon_and_mut.repository_url
    }

    environment_variable {
      name  = "LAMBDA_FUNCTION_NAME"
      value = aws_lambda_function.moon_and_mut.function_name
    }

    environment_variable {
      name  = "IMAGE_TAG"
      value = "latest"
    }
  }

  source {
    type            = "GITHUB"
    location        = var.GITHUB_REPO_URL
    git_clone_depth = 1
    buildspec       = "buildspec.yml"

    git_submodules_config {
      fetch_submodules = false
    }
  }

  logs_config {
    cloudwatch_logs {
      group_name  = aws_cloudwatch_log_group.codebuild.name
      stream_name = "build"
    }
  }

  tags = {
    Name        = "${var.PROJECT_NAME}-${var.ENVIRONMENT}"
    Environment = var.ENVIRONMENT
    ManagedBy   = "Terraform"
  }
}

# ===============================
# CodeBuild Webhook (GitHub Integration)
# ===============================
resource "aws_codebuild_webhook" "moon_and_mut" {
  project_name = aws_codebuild_project.moon_and_mut.name
  build_type   = "BUILD"

  filter_group {
    filter {
      type    = "EVENT"
      pattern = "PUSH"
    }

    filter {
      type    = "HEAD_REF"
      pattern = "^refs/heads/${var.GITHUB_BRANCH}$"
    }
  }
}