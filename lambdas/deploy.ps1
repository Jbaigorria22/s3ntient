# S3ntient — script de deploy de imagen Docker
# Uso: .\deploy.ps1

$ACCOUNT_ID = "720412502759"
$REGION = "us-east-1"
$REPO = "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/s3ntient-lambdas-dev"

Write-Host "Buildeando imagen..." -ForegroundColor Cyan
docker build --platform linux/amd64 --provenance=false -t s3ntient-lambdas:latest .

Write-Host "Taggeando imagen..." -ForegroundColor Cyan
docker tag s3ntient-lambdas:latest "$REPO:latest"

Write-Host "Autenticando en ECR..." -ForegroundColor Cyan
$password = aws ecr get-login-password --region $REGION --profile s3ntient
docker login --username AWS --password "$password" "$ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com"

Write-Host "Pusheando imagen..." -ForegroundColor Cyan
docker push "$REPO:latest"

Write-Host "Actualizando Lambdas..." -ForegroundColor Cyan
aws lambda update-function-code --function-name s3ntient-auth-presign-dev --image-uri "$REPO:latest" --profile s3ntient | Out-Null
aws lambda update-function-code --function-name s3ntient-proc-document-dev --image-uri "$REPO:latest" --profile s3ntient | Out-Null
aws lambda update-function-code --function-name s3ntient-query-handler-dev --image-uri "$REPO:latest" --profile s3ntient | Out-Null

Write-Host "Deploy completo!" -ForegroundColor Green