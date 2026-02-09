# Phase V Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Option 1: Local Development (Docker Compose)

```bash
# 1. Install dependencies
uv sync

# 2. Set up environment
cp .env.example .env
# Edit .env with your DATABASE_URL, BETTER_AUTH_SECRET, OPENAI_API_KEY

# 3. Apply database migration
psql $DATABASE_URL -f src/database/migrations/001_add_phase5_fields.sql

# 4. Start all services with Dapr
docker-compose -f docker-compose.dapr.yaml up -d

# 5. Access the application
# Frontend: http://localhost:3000
# Backend: http://localhost:8000
# Dapr: http://localhost:3500
```

### Option 2: Minikube (Kubernetes)

```bash
# 1. Start Minikube
minikube start --memory=8192 --cpus=4

# 2. Run automated deployment
chmod +x k8s/deploy-minikube-dapr.sh
./k8s/deploy-minikube-dapr.sh

# 3. Wait for deployment (5-10 minutes)

# 4. Access the application
minikube service todo-chatbot-frontend
```

### Option 3: Cloud (AKS/GKE/OKE)

```bash
# 1. Configure GitHub secrets (see DEPLOYMENT_CHECKLIST.md)

# 2. Push to main branch
git push origin main

# 3. Monitor GitHub Actions

# 4. Access via your domain
https://todo-app.yourdomain.com
```

## 📋 What's New in Phase V?

### Advanced Task Features
✅ **Priorities**: Low, Medium, High, Urgent
✅ **Tags**: Flexible categorization
✅ **Due Dates**: Set deadlines
✅ **Reminders**: Get notified
✅ **Recurring Tasks**: Daily, weekly, monthly, custom cron
✅ **Search & Filter**: Advanced queries

### Infrastructure
✅ **Event-Driven**: Kafka/Redpanda for async communication
✅ **Dapr Integration**: Service mesh with pub/sub, state, secrets
✅ **Redis**: Distributed state management
✅ **Autoscaling**: HPA for dynamic scaling
✅ **CI/CD**: Automated GitHub Actions pipeline

### New API Endpoints
```bash
# Search tasks
GET /tasks/search?query=meeting&priority=high&tags=work

# Filter by priority
GET /tasks/priority/urgent

# Get overdue tasks
GET /tasks/overdue

# Get upcoming tasks (next 7 days)
GET /tasks/upcoming?days=7
```

## 🧪 Try It Out

### Create a High Priority Task
```bash
curl -X POST http://localhost:8000/tasks \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Important Meeting",
    "description": "Quarterly review",
    "priority": "high",
    "tags": "work,meeting,quarterly",
    "due_date": "2024-02-15T14:00:00Z",
    "reminder_at": "2024-02-15T13:00:00Z"
  }'
```

### Create a Recurring Task
```bash
curl -X POST http://localhost:8000/tasks \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Daily Standup",
    "description": "Team sync meeting",
    "priority": "medium",
    "tags": "work,standup,daily",
    "recurring_pattern": "daily"
  }'
```

### Search Tasks
```bash
curl "http://localhost:8000/tasks/search?query=meeting&priority=high" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 📖 Documentation

- **Full Guide**: [PHASE5_README.md](PHASE5_README.md)
- **Implementation Details**: [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)
- **Deployment Checklist**: [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md)

## 🔍 Verify Deployment

```bash
# Run verification script
chmod +x verify-deployment.sh
./verify-deployment.sh
```

## 🐛 Troubleshooting

### Dapr Not Working?
```bash
# Check Dapr installation
dapr status -k

# Reinstall if needed
dapr uninstall -k
dapr init -k
```

### Kafka Connection Issues?
```bash
# Check Kafka pods
kubectl get pods -l strimzi.io/kind=Kafka

# Check logs
kubectl logs -l app=backend -c daprd | grep kafka
```

### Events Not Publishing?
```bash
# Check Dapr components
kubectl get components

# Check backend logs
kubectl logs -l app=backend -c backend | grep event

# Check Dapr logs
kubectl logs -l app=backend -c daprd | grep publish
```

## 📊 Monitor Your Application

### Dapr Dashboard
```bash
dapr dashboard -k
# Access at http://localhost:8080
```

### View Logs
```bash
# Backend logs
kubectl logs -l app=backend -c backend -f

# Dapr sidecar logs
kubectl logs -l app=backend -c daprd -f

# All logs
kubectl logs -l app=backend --all-containers -f
```

### Check Metrics
```bash
# Pod resource usage
kubectl top pods

# Node resource usage
kubectl top nodes
```

## 🎯 Next Steps

1. **Customize**: Update configuration in `values.yaml`
2. **Scale**: Adjust replica counts and autoscaling
3. **Monitor**: Set up Prometheus and Grafana
4. **Extend**: Add notification service, webhooks, etc.
5. **Deploy**: Push to production with CI/CD

## 💡 Tips

- Use `docker-compose.dapr.yaml` for local development
- Use Minikube for testing Kubernetes features
- Use cloud deployment for production
- Check logs frequently during initial setup
- Use Dapr dashboard to monitor components
- Test event publishing after each deployment

## 🆘 Need Help?

- Check [PHASE5_README.md](PHASE5_README.md) for detailed documentation
- Review [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md) for step-by-step guide
- Check Dapr docs: https://docs.dapr.io
- Check Kubernetes docs: https://kubernetes.io/docs

## 🎉 Success!

Your Phase V Todo application is now running with:
- ✅ Event-driven architecture
- ✅ Advanced task management
- ✅ Scalable infrastructure
- ✅ Production-ready deployment

**Happy coding!** 🚀
