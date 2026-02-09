# Phase V Deployment Checklist

## Pre-Deployment

### 1. Environment Setup
- [ ] Python 3.13 installed
- [ ] uv package manager installed
- [ ] Docker & Docker Compose installed
- [ ] kubectl installed
- [ ] Helm installed
- [ ] Dapr CLI installed (for K8s deployment)

### 2. Credentials & Configuration
- [ ] `.env` file created with:
  - `DATABASE_URL` (Neon PostgreSQL)
  - `BETTER_AUTH_SECRET`
  - `OPENAI_API_KEY`
- [ ] Database accessible and tested
- [ ] OpenAI API key verified (optional)

### 3. Database Migration
- [ ] Backup existing database
- [ ] Run migration script:
  ```bash
  psql $DATABASE_URL -f src/database/migrations/001_add_phase5_fields.sql
  ```
- [ ] Verify new columns exist:
  ```bash
  psql $DATABASE_URL -c "\d task"
  ```
- [ ] Check indexes created

### 4. Dependencies
- [ ] Install Python dependencies:
  ```bash
  uv sync
  ```
- [ ] Verify Dapr packages installed:
  ```bash
  python -c "import dapr; print('Dapr OK')"
  ```

## Local Development Deployment

### Docker Compose with Dapr

- [ ] Review `docker-compose.dapr.yaml`
- [ ] Update environment variables if needed
- [ ] Start services:
  ```bash
  docker-compose -f docker-compose.dapr.yaml up -d
  ```
- [ ] Wait for all services to be healthy:
  ```bash
  docker-compose -f docker-compose.dapr.yaml ps
  ```
- [ ] Check logs:
  ```bash
  docker-compose -f docker-compose.dapr.yaml logs -f backend
  docker-compose -f docker-compose.dapr.yaml logs -f backend-dapr
  ```
- [ ] Test endpoints:
  - [ ] Frontend: http://localhost:3000
  - [ ] Backend health: http://localhost:8000/health
  - [ ] Dapr health: http://localhost:3500/v1.0/healthz
- [ ] Test event publishing:
  ```bash
  # Create a task and check Dapr logs for event
  curl -X POST http://localhost:8000/tasks \
    -H "Authorization: Bearer YOUR_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"title":"Test","priority":"high"}'
  ```
- [ ] Verify Kafka topics created:
  ```bash
  docker exec <kafka-container> rpk topic list
  ```

## Minikube Deployment

### Prerequisites
- [ ] Minikube installed
- [ ] Minikube started with sufficient resources:
  ```bash
  minikube start --memory=8192 --cpus=4
  ```
- [ ] kubectl configured for Minikube

### Deployment Steps
- [ ] Run deployment script:
  ```bash
  chmod +x k8s/deploy-minikube-dapr.sh
  ./k8s/deploy-minikube-dapr.sh
  ```
- [ ] Wait for script completion (5-10 minutes)
- [ ] Run verification script:
  ```bash
  chmod +x verify-deployment.sh
  ./verify-deployment.sh
  ```

### Verification
- [ ] Check all pods running:
  ```bash
  kubectl get pods
  ```
- [ ] Verify Dapr components:
  ```bash
  kubectl get components
  ```
- [ ] Check Dapr status:
  ```bash
  dapr status -k
  ```
- [ ] Test Kafka cluster:
  ```bash
  kubectl get kafka
  kubectl wait kafka/todo-kafka --for=condition=Ready --timeout=300s
  ```
- [ ] Test Redis:
  ```bash
  kubectl get pods -l app.kubernetes.io/name=redis
  ```
- [ ] Access application:
  ```bash
  minikube service todo-chatbot-frontend
  ```
- [ ] View Dapr dashboard:
  ```bash
  dapr dashboard -k
  ```
- [ ] Check backend logs:
  ```bash
  kubectl logs -l app=backend -c backend -f
  ```
- [ ] Check Dapr sidecar logs:
  ```bash
  kubectl logs -l app=backend -c daprd -f
  ```

## Cloud Deployment (AKS/GKE/OKE)

### Azure AKS Setup

#### 1. Azure Resources
- [ ] Azure CLI installed and logged in
- [ ] Create resource group:
  ```bash
  az group create --name todo-app-rg --location eastus
  ```
- [ ] Create AKS cluster:
  ```bash
  az aks create \
    --resource-group todo-app-rg \
    --name todo-app-cluster \
    --node-count 3 \
    --node-vm-size Standard_D2s_v3 \
    --enable-managed-identity \
    --generate-ssh-keys
  ```
- [ ] Get credentials:
  ```bash
  az aks get-credentials --resource-group todo-app-rg --name todo-app-cluster
  ```
- [ ] Verify connection:
  ```bash
  kubectl cluster-info
  ```

#### 2. Container Registry
- [ ] Create ACR:
  ```bash
  az acr create --resource-group todo-app-rg --name youracr --sku Standard
  ```
- [ ] Enable admin access:
  ```bash
  az acr update -n youracr --admin-enabled true
  ```
- [ ] Get credentials:
  ```bash
  az acr credential show --name youracr
  ```
- [ ] Login to ACR:
  ```bash
  az acr login --name youracr
  ```

#### 3. Infrastructure Components
- [ ] Install Dapr on AKS:
  ```bash
  dapr init --kubernetes --wait
  ```
- [ ] Install NGINX Ingress:
  ```bash
  helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
  helm install nginx-ingress ingress-nginx/ingress-nginx \
    --namespace ingress-nginx --create-namespace
  ```
- [ ] Install Cert-Manager:
  ```bash
  kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml
  ```
- [ ] Verify installations:
  ```bash
  dapr status -k
  kubectl get pods -n ingress-nginx
  kubectl get pods -n cert-manager
  ```

#### 4. Managed Services (Optional)
- [ ] Provision Azure Cache for Redis
- [ ] Provision Azure Event Hubs (or Confluent Cloud)
- [ ] Update `values-cloud.yaml` with endpoints
- [ ] Create Kubernetes secrets for credentials

### GitHub Actions CI/CD

#### 1. Configure Secrets
Go to GitHub repo → Settings → Secrets and add:

- [ ] `ACR_USERNAME` - ACR username
- [ ] `ACR_PASSWORD` - ACR password
- [ ] `AZURE_CREDENTIALS` - Service principal JSON
- [ ] `AKS_CLUSTER_NAME` - Cluster name
- [ ] `AKS_RESOURCE_GROUP` - Resource group name
- [ ] `DATABASE_URL` - Neon database URL
- [ ] `BETTER_AUTH_SECRET` - Auth secret
- [ ] `OPENAI_API_KEY` - OpenAI key

#### 2. Create Service Principal
```bash
az ad sp create-for-rbac \
  --name "todo-app-github-actions" \
  --role contributor \
  --scopes /subscriptions/{subscription-id}/resourceGroups/todo-app-rg \
  --sdk-auth
```
- [ ] Copy JSON output to `AZURE_CREDENTIALS` secret

#### 3. Update Configuration
- [ ] Edit `k8s/helm/values-cloud.yaml`:
  - [ ] Update `global.imageRegistry`
  - [ ] Update `ingress.hosts`
  - [ ] Configure external Kafka/Redis if using managed
- [ ] Edit `.github/workflows/deploy.yml`:
  - [ ] Update `REGISTRY` env variable
  - [ ] Verify deployment namespaces

#### 4. Deploy
- [ ] Push to main branch:
  ```bash
  git push origin main
  ```
- [ ] Monitor GitHub Actions workflow
- [ ] Verify staging deployment
- [ ] Approve production deployment (if configured)

### Manual Cloud Deployment

#### 1. Build and Push Images
```bash
docker build -t youracr.azurecr.io/todo-backend:v1 -f Dockerfile.backend .
docker build -t youracr.azurecr.io/todo-frontend:v1 -f Dockerfile.frontend ./frontend

docker push youracr.azurecr.io/todo-backend:v1
docker push youracr.azurecr.io/todo-frontend:v1
```
- [ ] Backend image pushed
- [ ] Frontend image pushed
- [ ] Verify in ACR:
  ```bash
  az acr repository list --name youracr
  ```

#### 2. Create Secrets
```bash
kubectl create namespace production

kubectl create secret generic todo-secrets \
  --from-literal=DATABASE_URL=$DATABASE_URL \
  --from-literal=BETTER_AUTH_SECRET=$BETTER_AUTH_SECRET \
  --from-literal=OPENAI_API_KEY=$OPENAI_API_KEY \
  --namespace production
```
- [ ] Secrets created
- [ ] Verify:
  ```bash
  kubectl get secrets -n production
  ```

#### 3. Deploy with Helm
```bash
helm upgrade --install todo-chatbot k8s/helm \
  --namespace production \
  --create-namespace \
  -f k8s/helm/values.yaml \
  -f k8s/helm/values-cloud.yaml \
  --set backend.image.tag=v1 \
  --set frontend.image.tag=v1 \
  --set global.imageRegistry=youracr.azurecr.io/ \
  --wait --timeout 15m
```
- [ ] Deployment successful
- [ ] Check pods:
  ```bash
  kubectl get pods -n production
  ```
- [ ] Check services:
  ```bash
  kubectl get svc -n production
  ```
- [ ] Check ingress:
  ```bash
  kubectl get ingress -n production
  ```

#### 4. Configure DNS
- [ ] Get ingress IP:
  ```bash
  kubectl get ingress -n production
  ```
- [ ] Create DNS A record pointing to ingress IP
- [ ] Wait for DNS propagation
- [ ] Verify domain resolves

#### 5. Enable TLS
- [ ] Create ClusterIssuer for Let's Encrypt
- [ ] Annotate ingress with cert-manager
- [ ] Verify certificate issued:
  ```bash
  kubectl get certificate -n production
  ```
- [ ] Test HTTPS access

## Post-Deployment Verification

### Functional Tests
- [ ] Access frontend via browser
- [ ] Login/signup works
- [ ] Create task with priority and tags
- [ ] Search tasks
- [ ] Filter by priority
- [ ] Filter by tags
- [ ] Set due date
- [ ] Set reminder
- [ ] Create recurring task
- [ ] Mark task complete
- [ ] Delete task

### Event System Tests
- [ ] Check Dapr components:
  ```bash
  kubectl get components -n production
  ```
- [ ] Create task and verify event in logs:
  ```bash
  kubectl logs -l app=backend -c daprd -n production | grep "task.created"
  ```
- [ ] Test reminder check endpoint:
  ```bash
  curl -X POST https://yourdomain.com/reminders/check
  ```

### Performance Tests
- [ ] API response time < 200ms
- [ ] Frontend loads < 2 seconds
- [ ] Database queries < 50ms
- [ ] Run load test (k6 or similar)

### Monitoring & Observability
- [ ] Dapr dashboard accessible
- [ ] Kubernetes dashboard accessible
- [ ] Prometheus metrics endpoint working
- [ ] Logs streaming properly
- [ ] Alerts configured (if applicable)

### Security Checks
- [ ] TLS/HTTPS enabled
- [ ] Secrets not exposed in logs
- [ ] RBAC configured
- [ ] Network policies applied (if configured)
- [ ] Pod security policies enforced

### Scalability Tests
- [ ] HPA configured and working:
  ```bash
  kubectl get hpa -n production
  ```
- [ ] Generate load and verify scaling
- [ ] Verify scale-down after load reduces

## Rollback Plan

### If Deployment Fails

#### Docker Compose
```bash
docker-compose -f docker-compose.dapr.yaml down
# Fix issues
docker-compose -f docker-compose.dapr.yaml up -d
```

#### Minikube
```bash
# Rollback Helm release
helm rollback todo-chatbot -n default

# Or delete and redeploy
helm uninstall todo-chatbot
# Fix issues
./k8s/deploy-minikube-dapr.sh
```

#### Cloud (AKS)
```bash
# Rollback to previous version
helm rollback todo-chatbot -n production

# Or deploy specific version
helm upgrade --install todo-chatbot k8s/helm \
  --namespace production \
  --set backend.image.tag=previous-version \
  --set frontend.image.tag=previous-version
```

### Database Rollback
If migration causes issues:
```sql
-- Rollback migration (remove Phase V fields)
ALTER TABLE task DROP COLUMN IF EXISTS priority;
ALTER TABLE task DROP COLUMN IF EXISTS tags;
ALTER TABLE task DROP COLUMN IF EXISTS due_date;
ALTER TABLE task DROP COLUMN IF EXISTS reminder_at;
ALTER TABLE task DROP COLUMN IF EXISTS recurring_pattern;
ALTER TABLE task DROP COLUMN IF EXISTS parent_task_id;
```

## Troubleshooting

### Common Issues

- [ ] Dapr sidecar not starting
  - Check Dapr installation: `dapr status -k`
  - Check pod annotations
  - Check Dapr logs: `kubectl logs -l app=backend -c daprd`

- [ ] Kafka connection issues
  - Verify Kafka pod running
  - Check Kafka logs
  - Test connectivity from backend pod

- [ ] Redis connection issues
  - Verify Redis pod running
  - Check Redis logs
  - Test connectivity: `redis-cli ping`

- [ ] Events not publishing
  - Check Dapr component configuration
  - Verify Kafka topics exist
  - Check application logs for errors

- [ ] Database migration errors
  - Verify DATABASE_URL is correct
  - Check PostgreSQL version compatibility
  - Manually add columns if needed

- [ ] Image pull errors
  - Verify ACR credentials
  - Check image tags
  - Verify imagePullSecrets configured

## Success Criteria

- [ ] All pods in Running state
- [ ] All health checks passing
- [ ] Frontend accessible via browser
- [ ] API endpoints responding
- [ ] Events publishing to Kafka
- [ ] Reminders triggering on schedule
- [ ] Autoscaling working
- [ ] Monitoring dashboards showing data
- [ ] No errors in logs
- [ ] Performance targets met

## Sign-Off

- [ ] Development environment tested
- [ ] Staging environment tested
- [ ] Production deployment successful
- [ ] Documentation reviewed
- [ ] Team trained on new features
- [ ] Runbook created for operations
- [ ] Monitoring alerts configured
- [ ] Backup and recovery tested

---

**Deployment Date:** _______________

**Deployed By:** _______________

**Approved By:** _______________

**Notes:**
