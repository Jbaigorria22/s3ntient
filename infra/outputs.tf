# ============================================================
# S3ntient — outputs.tf
# Valores importantes para usar en el frontend
# ============================================================


output "api_url" {
  description = "URL base de la API con CORS"
  value       = aws_api_gateway_stage.cors.invoke_url
}

output "cognito_user_pool_id" {
  description = "ID del User Pool de Cognito"
  value       = aws_cognito_user_pool.main.id
}

output "cognito_client_id" {
  description = "Client ID para el frontend"
  value       = aws_cognito_user_pool_client.web.id
}

output "s3_bucket_name" {
  description = "Nombre del bucket S3"
  value       = aws_s3_bucket.documents.id
}


output "frontend_bucket" {
  description = "Bucket S3 del frontend"
  value       = aws_s3_bucket.frontend.id
}

output "cloudfront_url" {
  description = "URL pública del frontend"
  value       = "https://${aws_cloudfront_distribution.frontend.domain_name}"
}