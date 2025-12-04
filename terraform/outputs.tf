# ===============================
# Outputs
# ===============================

output "ecr_repository_url" {
  description = "ECR Repository URL"
  value       = aws_ecr_repository.moon_and_mut.repository_url
}

output "ecr_repository_name" {
  description = "ECR Repository Name"
  value       = aws_ecr_repository.moon_and_mut.name
}

output "webhook_url" {
  description = "CodeBuild Webhook URL"
  value       = aws_codebuild_webhook.moon_and_mut.payload_url
}

output "lambda_function_name" {
  description = "Lambda Function Name"
  value       = aws_lambda_function.moon_and_mut.function_name
}

output "lambda_function_arn" {
  description = "Lambda Function ARN"
  value       = aws_lambda_function.moon_and_mut.arn
}

output "lambda_function_url" {
  description = "Lambda Function URL (direct access)"
  value       = aws_lambda_function_url.moon_and_mut.function_url
}

output "api_gateway_url" {
  description = "API Gateway HTTP API URL"
  value       = aws_apigatewayv2_stage.moon_and_mut.invoke_url
}

output "codebuild_project_name" {
  description = "CodeBuild Project Name"
  value       = aws_codebuild_project.moon_and_mut.name
}

output "s3_bucket_name" {
  description = "The name of the S3 bucket"
  value       = aws_s3_bucket.moon_and_mut.bucket
}

output "s3_bucket_url" {
  description = "The S3 bucket URL (useful for CLI or SDK access)"
  value       = "s3://${aws_s3_bucket.moon_and_mut.bucket}"
}


output "codebuild_webhook_url" {
  description = "CodeBuild Webhook URL"
  value       = aws_codebuild_webhook.moon_and_mut.payload_url
}

output "deployment_info" {
  description = "Deployment information"
  value = {
    instructions = <<-EOT
      🚀 CI/CD Pipeline Setup Complete!
      
      Next Steps:
      1. Push your code to GitHub ${var.GITHUB_BRANCH} branch
      2. CodeBuild will automatically:
         - Build your Docker image
         - Push to ECR
         - Update Lambda function
      
      Monitor builds:
        aws codebuild list-builds-for-project --project-name ${aws_codebuild_project.moon_and_mut.name}
        aws logs tail /aws/codebuild/${aws_codebuild_project.moon_and_mut.name} --follow
      
      Test your API:
        curl ${aws_lambda_function_url.moon_and_mut.function_url}
        curl ${aws_apigatewayv2_stage.moon_and_mut.invoke_url}
    EOT
    
    ecr_url            = aws_ecr_repository.moon_and_mut.repository_url
    lambda_name        = aws_lambda_function.moon_and_mut.function_name
    codebuild_project  = aws_codebuild_project.moon_and_mut.name
    api_url            = aws_apigatewayv2_stage.moon_and_mut.invoke_url
    lambda_url         = aws_lambda_function_url.moon_and_mut.function_url
  }
}