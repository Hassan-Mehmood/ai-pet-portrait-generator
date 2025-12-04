variable "AWS_REGION" {
  description = "AWS region where resources will be created"
  type        = string
  default     = "us-east-2"
}

variable "ENVIRONMENT" {
  description = "Environment name (e.g., dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "PROJECT_NAME" {
  description = "Project name used for resource naming"
  type        = string
  default     = "moon-and-mut"
}

variable "GITHUB_REPO_URL" {
  description = "GitHub repository URL"
  type        = string
  default     = ""
}
  
variable "GITHUB_BRANCH" {
  description = "GitHub branch to monitor for changes"
  type        = string
  default     = "main"
}

# ===============================
# Sensitive Environment Variables (passed directly to Lambda)
# ===============================
variable "REPLICATE_API_TOKEN" {
  description = "Replicate API Token for image generation"
  type        = string
  sensitive   = true
}

variable "SUPABASE_URL" {
  description = "Supabase project URL"
  type        = string
  sensitive   = true
}

variable "SUPABASE_KEY" {
  description = "Supabase API Key"
  type        = string
  sensitive   = true
}

variable "DATABASE_URL" {
  description = "Database connection URL"
  type        = string
  sensitive   = true
}

variable "ALLOWED_SHOP" {
  description = "Allowed Shopify shop domain"
  type        = string
}

# ===============================
# Application Configuration (non-sensitive)
# ===============================
variable "API_HOST" {
  description = "API host address"
  type        = string
  default     = "0.0.0.0"
}

variable "API_PORT" {
  description = "API port number"
  type        = string
  default     = "7999"
}

variable "API_TITLE" {
  description = "API title"
  type        = string
  default     = ""
}

variable "API_DESCRIPTION" {
  description = "API description"
  type        = string
  default     = "API for generating and editing images using Seedream 4.0"
}

variable "API_VERSION" {
  description = "API version"
  type        = string
  default     = "1.0.0"
}


variable "MAX_FILE_SIZE" {
  description = "Maximum file upload size in bytes"
  type        = string
  default     = "10485760"
}

variable "ALLOWED_EXTENSIONS" {
  description = "Allowed file extensions (comma-separated)"
  type        = string
  default     = "jpg,jpeg,png,bmp,tiff,webp"
}

variable "LOG_LEVEL" {
  description = "Application log level"
  type        = string
  default     = "INFO"
}

variable "OUTPUT_DIR" {
  description = "Output directory for generated files"
  type        = string
  default     = "outputs"
}


variable "UPSTASH_REDIS_REST_URL" {
  description = "Upstash Redis REST URL"
  type        = string
  sensitive   = true
}

variable "UPSTASH_REDIS_REST_TOKEN" {
  description = "Upstash Redis REST Token"
  type        = string
  sensitive   = true
}

variable "GITHUB_CODE_STAR_CONNECTION_ARN" {
  description = "GitHub CodeStar Connection ARN"
  type        = string
}


variable "S3_BUCKET_NAME" {
  description = "S3 bucket name"
  type        = string
}