#!/bin/bash
set -euo pipefail

RESOURCE_GROUP="indus-risk-model-rg"
LOCATION="centralindia"
ACR_NAME="indusriskacr$(openssl rand -hex 3)"
ENVIRONMENT="indus-risk-env"
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "=== Indus Tower Risk Model — Azure Deployment ==="
echo "Resource Group: $RESOURCE_GROUP"
echo "Location: $LOCATION"
echo "ACR: $ACR_NAME"
echo ""

# 1. Create Resource Group
echo ">>> Creating resource group..."
az group create --name $RESOURCE_GROUP --location $LOCATION --output none

# 2. Create Azure Container Registry
echo ">>> Creating container registry..."
az acr create --resource-group $RESOURCE_GROUP --name $ACR_NAME --sku Basic --admin-enabled true --output none

# 3. Login to ACR
echo ">>> Logging into ACR..."
az acr login --name $ACR_NAME

ACR_SERVER="$ACR_NAME.azurecr.io"
ACR_PASSWORD=$(az acr credential show --name $ACR_NAME --query "passwords[0].value" -o tsv)
ACR_USERNAME=$(az acr credential show --name $ACR_NAME --query "username" -o tsv)

# 4. Build and push backend image
echo ">>> Building backend image..."
docker build -t "$ACR_SERVER/indus-risk-api:latest" -f "$PROJECT_ROOT/api/Dockerfile" "$PROJECT_ROOT"
docker push "$ACR_SERVER/indus-risk-api:latest"

# 5. Create Container Apps Environment
echo ">>> Creating Container Apps environment..."
az containerapp env create \
  --name $ENVIRONMENT \
  --resource-group $RESOURCE_GROUP \
  --location $LOCATION \
  --output none

# 6. Deploy backend
echo ">>> Deploying backend..."
az containerapp create \
  --name indus-risk-api \
  --resource-group $RESOURCE_GROUP \
  --environment $ENVIRONMENT \
  --image "$ACR_SERVER/indus-risk-api:latest" \
  --target-port 8000 \
  --ingress external \
  --registry-server "$ACR_SERVER" \
  --registry-username "$ACR_USERNAME" \
  --registry-password "$ACR_PASSWORD" \
  --min-replicas 1 --max-replicas 3 \
  --cpu 1 --memory 2Gi \
  --output none

# 7. Get backend URL
API_FQDN=$(az containerapp show --name indus-risk-api --resource-group $RESOURCE_GROUP --query "properties.configuration.ingress.fqdn" -o tsv)
API_URL="https://$API_FQDN"
echo ">>> Backend deployed at: $API_URL"

# 8. Build frontend with backend URL baked in
echo ">>> Building frontend image with API_URL=$API_URL..."
docker build \
  --build-arg VITE_API_URL="$API_URL" \
  -t "$ACR_SERVER/indus-risk-frontend:latest" \
  -f "$PROJECT_ROOT/frontend/Dockerfile" \
  "$PROJECT_ROOT/frontend"
docker push "$ACR_SERVER/indus-risk-frontend:latest"

# 9. Deploy frontend
echo ">>> Deploying frontend..."
az containerapp create \
  --name indus-risk-frontend \
  --resource-group $RESOURCE_GROUP \
  --environment $ENVIRONMENT \
  --image "$ACR_SERVER/indus-risk-frontend:latest" \
  --target-port 80 \
  --ingress external \
  --registry-server "$ACR_SERVER" \
  --registry-username "$ACR_USERNAME" \
  --registry-password "$ACR_PASSWORD" \
  --min-replicas 1 --max-replicas 3 \
  --cpu 0.5 --memory 1Gi \
  --output none

# 10. Output URLs
FRONTEND_FQDN=$(az containerapp show --name indus-risk-frontend --resource-group $RESOURCE_GROUP --query "properties.configuration.ingress.fqdn" -o tsv)

echo ""
echo "============================================"
echo "  DEPLOYMENT COMPLETE"
echo "============================================"
echo "  Frontend: https://$FRONTEND_FQDN"
echo "  API:      $API_URL"
echo "  API Health: $API_URL/api/health"
echo "============================================"
echo ""
echo "Share the frontend URL with Indus Tower for review."
