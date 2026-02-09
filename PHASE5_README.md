# Phase V: Event-Driven Architecture with Dapr & Cloud Deployment

## Overview

Phase V transforms the Todo application into a production-ready, event-driven microservices architecture with:

- **Event-Driven Architecture**: Dapr pub/sub with Kafka for asynchronous communication
- **Advanced Task Management**: Priorities, tags, search/filter, recurring tasks, and reminders
- **Scalable Infrastructure**: Kubernetes with autoscaling, health checks, and monitoring
- **Cloud Deployment**: Ready for AKS/GKE/OKE with CI/CD pipeline
- **Production Features**: Redis state management, distributed tracing, and observability

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend (Next.js)                    │
│                    Port 3000 / NodePort 30080                │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Backend API (FastAPI)                     │
│                         Port 8000                            │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              Dapr Sidecar (daprd)                    │   │
│  │  • Pub/Sub (Kafka)                                   │   │
│  │  • State Management (Redis)                          │   │
│  │  • Service Discovery                                  │   │
│  │  • Observability                                      │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
       │                  │                    │
       │                  │                    │
       ▼                  ▼                    ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  PostgreSQL  │  │    Kafka     │  │    Redis     │
│   (Neon)     │  │  (Redpanda)  │  │  (State)     │
└──────────────┘  └──────────────┘  └──────────────┘
```

## Features Implemented

### 1. Advanced Task Management

#### Priority Levels
- **Low**: Nice-to-have tasks
- **Medium**: Standard tasks (default)
- **High**: Important tasks
- **Urgent**: Critical tasks requiring immediate attention

#### Tags System
- Comma-separated tags for flexible categorization
- Tag-based filtering and search
- Examples: "work", "personal", "shopping", "urgent"

#### Due Dates & Reminders
- Set due dates for tasks
- Configure reminder times
- Automatic reminder notifications via events
- Cron-based reminder checking (every minute)

#### Recurring Tasks
- Support for predefined patterns: daily, weekly, monthly, yearly
- Custom cron expressions for advanced scheduling
- Automatic instance creation based on schedule
- Parent-child relationship for tracking recurring instances

#### Search & Filter
- Full-text search in title and description
- Filter by priority, tags, completion status
- Sort by created_at, updated_at, due_date, priority, title
- Get overdue and upcoming tasks

### 2. Event-Driven Architecture

#### Event Types
All CRUD operations publish events for asynchronous processing:

1. **task.created**: New task created
2. **task.updated**: Task modified
3. **task.completed**: Task marked as complete
4. **task.uncompleted**: Task marked as incomplete
5. **task.deleted**: Task removed
6. **task.reminder**: Reminder due for a task

#### Event Handlers
Event consumers can implement:
- Push notifications
- Analytics tracking
- Webhook triggers
- External system sync
- Audit logging

### 3. Infrastructure Components

#### Dapr Components

1. **Kafka Pub/Sub** (`kafka-pubsub`)
   - Message broker for event streaming
   - Consumer group: `todo-app-group`
   - Supports both local (Redpanda) and cloud (Confluent, Event Hubs)

2. **Redis State Store** (`statestore`)
   - Distributed state management
   - Actor state store support
   - Key prefix: `todo-app`

3. **Kubernetes Secrets** (`kubernetes-secrets`)
   - Secure credential management
   - Integration with K8s secrets

4. **Cron Binding** (`reminder-cron`)
   - Scheduled reminder checks
   - Runs every minute
   - Triggers `/reminders/check` endpoint

## API Endpoints

### Task Management (Existing)
```
GET    /tasks              - List all tasks
GET    /tasks/{id}         - Get task by ID
POST   /tasks              - Create new task
PUT    /tasks/{id}         - Update task
DELETE /tasks/{id}         - Delete task
POST   /tasks/{id}/toggle  - Toggle completion
```

### Phase V: New Endpoints

#### Search & Filter
```
GET /tasks/search
  ?query=string           # Text search
  ?priority=medium        # Filter by priority
  ?tags=work              # Filter by tags
  ?completed=false        # Filter by status
  ?sort_by=due_date       # Sort column
  ?sort_order=asc         # Sort order

GET /tasks/priority/{priority}  # Get tasks by priority
GET /tasks/tag/{tag}            # Get tasks by tag
GET /tasks/overdue              # Get overdue tasks
GET /tasks/upcoming?days=7      # Get upcoming tasks
```

#### Reminders
```
POST /reminders/check           # Check due reminders (Dapr cron)
GET  /reminders/upcoming?hours=24  # Get upcoming reminders
```

### Request/Response Examples

#### Create Task with Phase V Features
```json
POST /tasks
{
  "title": "Prepare presentation",
  "description": "Slides for client meeting",
  "priority": "high",
  "tags": "work,presentation,client",
  "due_date": "2024-02-15T14:00:00Z",
  "reminder_at": "2024-02-15T13:00:00Z",
  "recurring_pattern": null
}
```

#### Update Task
```json
PUT /tasks/123
{
  "priority": "urgent",
  "tags": "work,presentation,client,urgent",
  "due_date": "2024-02-15T10:00:00Z"
}
```

#### Search Tasks
```bash
GET /tasks/search?query=meeting&priority=high&sort_by=due_date&sort_order=asc
```

## Deployment

### Local Development with Docker Compose

1. **Install Prerequisites**
   ```bash
   # Install Dapr CLI
   wget -q https://raw.githubusercontent.com/dapr/cli/master/install/install.sh -O - | /bin/bash

   # Install Docker & Docker Compose
   # (See docker.com for installation)
   ```

2. **Start Services**
   ```bash
   # Start Kafka, Redis, and application with Dapr
   docker-compose -f docker-compose.dapr.yaml up -d

   # Check service status
   docker-compose -f docker-compose.dapr.yaml ps

   # View logs
   docker-compose -f docker-compose.dapr.yaml logs -f backend
   docker-compose -f docker-compose.dapr.yaml logs -f backend-dapr
   ```

3. **Test Event Publishing**
   ```bash
   # Create a task (will publish task.created event)
   curl -X POST http://localhost:8000/tasks \
     -H "Authorization: Bearer YOUR_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{
       "title": "Test Event Publishing",
       "priority": "high",
       "tags": "test"
     }'

   # Check Dapr logs to see event published
   docker logs <backend-dapr-container-id>
   ```

4. **Access Services**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - Dapr HTTP API: http://localhost:3500
   - Kafka UI: http://localhost:19092
   - Redis: localhost:6379

### Minikube Deployment

1. **Prerequisites**
   ```bash
   # Install Minikube
   # See https://minikube.sigs.k8s.io/docs/start/

   # Install Dapr CLI
   wget -q https://raw.githubusercontent.com/dapr/cli/master/install/install.sh -O - | /bin/bash

   # Install kubectl
   # See https://kubernetes.io/docs/tasks/tools/

   # Install Helm
   # See https://helm.sh/docs/intro/install/
   ```

2. **Run Deployment Script**
   ```bash
   chmod +x k8s/deploy-minikube-dapr.sh
   ./k8s/deploy-minikube-dapr.sh
   ```

   This script will:
   - Start Minikube (if not running)
   - Install Dapr on Kubernetes
   - Install Strimzi Kafka Operator
   - Create Kafka cluster
   - Install Redis
   - Build Docker images
   - Deploy application with Helm
   - Wait for all components to be ready

3. **Verify Deployment**
   ```bash
   # Check all pods
   kubectl get pods

   # Check Dapr components
   kubectl get components

   # Check services
   kubectl get svc

   # View backend logs
   kubectl logs -l app=backend -c backend

   # View Dapr sidecar logs
   kubectl logs -l app=backend -c daprd
   ```

4. **Access Application**
   ```bash
   # Get Minikube IP
   minikube ip

   # Frontend: http://<MINIKUBE_IP>:30080
   # Backend: http://<MINIKUBE_IP>:<BACKEND_NODEPORT>
   ```

### Cloud Deployment (AKS/GKE/OKE)

#### Prerequisites

1. **Azure Setup** (for AKS)
   ```bash
   # Install Azure CLI
   curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash

   # Login
   az login

   # Create resource group
   az group create --name todo-app-rg --location eastus

   # Create AKS cluster
   az aks create \
     --resource-group todo-app-rg \
     --name todo-app-cluster \
     --node-count 3 \
     --node-vm-size Standard_D2s_v3 \
     --enable-managed-identity \
     --generate-ssh-keys

   # Get credentials
   az aks get-credentials --resource-group todo-app-rg --name todo-app-cluster

   # Create container registry
   az acr create --resource-group todo-app-rg --name youracr --sku Standard

   # Enable admin access
   az acr update -n youracr --admin-enabled true

   # Get credentials
   az acr credential show --name youracr
   ```

2. **Install Dapr on AKS**
   ```bash
   dapr init --kubernetes --wait
   ```

3. **Install NGINX Ingress Controller**
   ```bash
   helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
   helm install nginx-ingress ingress-nginx/ingress-nginx \
     --namespace ingress-nginx \
     --create-namespace
   ```

4. **Install Cert-Manager** (for TLS)
   ```bash
   kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml
   ```

#### CI/CD Setup

1. **Configure GitHub Secrets**

   Go to your repository → Settings → Secrets and add:

   ```
   ACR_USERNAME=<your-acr-username>
   ACR_PASSWORD=<your-acr-password>
   AZURE_CREDENTIALS=<service-principal-json>
   AKS_CLUSTER_NAME=todo-app-cluster
   AKS_RESOURCE_GROUP=todo-app-rg
   DATABASE_URL=<your-neon-db-url>
   BETTER_AUTH_SECRET=<your-secret>
   OPENAI_API_KEY=<your-openai-key>
   ```

2. **Update Configuration**

   Edit `k8s/helm/values-cloud.yaml`:
   - Update `global.imageRegistry` with your ACR URL
   - Update `ingress.hosts` with your domain
   - Configure external Kafka and Redis endpoints if using managed services

3. **Deploy via GitHub Actions**

   ```bash
   # Push to main branch triggers deployment
   git push origin main
   ```

   The CI/CD pipeline will:
   - Build and test the application
   - Push images to ACR
   - Deploy to staging environment
   - Run smoke tests
   - Deploy to production (with manual approval)

4. **Manual Deployment**

   ```bash
   # Build and push images
   docker build -t youracr.azurecr.io/todo-backend:v1 -f Dockerfile.backend .
   docker build -t youracr.azurecr.io/todo-frontend:v1 -f Dockerfile.frontend ./frontend

   docker push youracr.azurecr.io/todo-backend:v1
   docker push youracr.azurecr.io/todo-frontend:v1

   # Deploy with Helm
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

## Database Migration

To apply Phase V schema changes to your database:

1. **Using psql** (Neon or local PostgreSQL)
   ```bash
   psql $DATABASE_URL -f src/database/migrations/001_add_phase5_fields.sql
   ```

2. **Using Python**
   ```python
   from sqlmodel import Session, text
   from src.db import engine

   with open('src/database/migrations/001_add_phase5_fields.sql') as f:
       migration_sql = f.read()

   with Session(engine) as session:
       for statement in migration_sql.split(';'):
           if statement.strip():
               session.exec(text(statement))
       session.commit()
   ```

3. **Automatic Migration** (using Alembic - future enhancement)
   ```bash
   alembic upgrade head
   ```

## Monitoring & Observability

### Dapr Dashboard
```bash
# Start Dapr dashboard
dapr dashboard -k

# Access at http://localhost:8080
```

### Kubernetes Dashboard
```bash
# Start proxy
kubectl proxy

# Access at http://localhost:8001/api/v1/namespaces/kubernetes-dashboard/services/https:kubernetes-dashboard:/proxy/
```

### Application Logs
```bash
# Backend application logs
kubectl logs -l app=backend -c backend -f

# Dapr sidecar logs
kubectl logs -l app=backend -c daprd -f

# All backend logs
kubectl logs -l app=backend --all-containers -f
```

### Metrics
```bash
# Pod metrics
kubectl top pods

# Node metrics
kubectl top nodes

# Dapr metrics (Prometheus format)
curl http://localhost:9090/metrics
```

## Testing

### Unit Tests
```bash
uv run pytest tests/ -v
```

### Integration Tests
```bash
# Start test environment
docker-compose -f docker-compose.dapr.yaml up -d

# Run integration tests
uv run pytest tests/integration/ -v

# Cleanup
docker-compose -f docker-compose.dapr.yaml down
```

### Load Testing
```bash
# Install k6
brew install k6  # or snap install k6

# Run load test
k6 run tests/load/tasks_api.js
```

## Troubleshooting

### Common Issues

1. **Dapr sidecar not starting**
   ```bash
   # Check Dapr installation
   dapr status -k

   # Reinstall if needed
   dapr uninstall -k
   dapr init -k
   ```

2. **Kafka connection issues**
   ```bash
   # Check Kafka pods
   kubectl get pods -l strimzi.io/kind=Kafka

   # Check Kafka logs
   kubectl logs <kafka-pod-name>

   # Test connectivity
   kubectl run kafka-test --rm -it --restart=Never \
     --image=docker.redpanda.com/redpandadata/redpanda:latest \
     -- rpk cluster info --brokers todo-kafka-kafka-bootstrap:9092
   ```

3. **Events not publishing**
   ```bash
   # Check Dapr pub/sub component
   kubectl get component kafka-pubsub -o yaml

   # Check Dapr logs for errors
   kubectl logs -l app=backend -c daprd | grep ERROR

   # Verify Kafka topics
   kubectl exec -it todo-kafka-kafka-0 -- bin/kafka-topics.sh \
     --bootstrap-server localhost:9092 --list
   ```

4. **Database migration errors**
   ```bash
   # Check current schema
   psql $DATABASE_URL -c "\d task"

   # Manually add missing columns
   psql $DATABASE_URL -c "ALTER TABLE task ADD COLUMN IF NOT EXISTS priority VARCHAR(20) DEFAULT 'medium';"
   ```

## Performance Considerations

### Scaling

1. **Horizontal Pod Autoscaling (HPA)**
   ```bash
   # HPA is configured in values-cloud.yaml
   # Scales based on CPU (70%) and memory (80%)

   # Check HPA status
   kubectl get hpa

   # Manually scale
   kubectl scale deployment todo-chatbot-backend --replicas=5
   ```

2. **Kafka Partitioning**
   - Increase Kafka topic partitions for higher throughput
   - Configure in Kafka cluster YAML or Strimzi topic resource

3. **Redis Clustering**
   - Use Redis cluster mode for distributed state
   - Configure in values-cloud.yaml with `redis.architecture: replication`

### Caching

- Add Redis caching layer for frequent queries
- Cache task lists by user
- Use Dapr state store for distributed caching

### Database Optimization

- Add indexes on frequently queried columns (already included in migration)
- Use connection pooling (SQLModel default)
- Consider read replicas for high read load

## Security Best Practices

1. **Secrets Management**
   - Never commit secrets to Git
   - Use Kubernetes secrets or Azure Key Vault
   - Rotate credentials regularly

2. **Network Policies**
   - Restrict pod-to-pod communication
   - Use network policies in production

3. **RBAC**
   - Configure role-based access control
   - Limit service account permissions

4. **TLS/SSL**
   - Enable TLS for ingress (configured in values-cloud.yaml)
   - Use cert-manager for automatic certificate management

## Future Enhancements

- [ ] Notification service (email, SMS, push)
- [ ] Webhook support for external integrations
- [ ] Task attachments and file uploads
- [ ] Task comments and collaboration
- [ ] Analytics dashboard
- [ ] Mobile app support
- [ ] GraphQL API
- [ ] Multi-tenancy support
- [ ] Advanced RBAC and permissions
- [ ] Task templates

## Support

For issues and questions:
- Check troubleshooting section
- Review Dapr documentation: https://docs.dapr.io
- Check Kubernetes documentation: https://kubernetes.io/docs
- Open an issue in the repository

## License

[Your License Here]
