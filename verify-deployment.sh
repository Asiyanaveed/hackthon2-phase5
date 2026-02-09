#!/bin/bash
# Phase V: Deployment Verification Script

echo "🔍 Phase V Deployment Verification"
echo "==================================="
echo ""

# Check Kubernetes cluster
echo "1. Checking Kubernetes cluster..."
if kubectl cluster-info > /dev/null 2>&1; then
    echo "✅ Kubernetes cluster is accessible"
else
    echo "❌ Cannot connect to Kubernetes cluster"
    exit 1
fi

# Check Dapr installation
echo ""
echo "2. Checking Dapr installation..."
if dapr status -k > /dev/null 2>&1; then
    echo "✅ Dapr is installed"
    dapr status -k
else
    echo "❌ Dapr is not installed"
    exit 1
fi

# Check pods
echo ""
echo "3. Checking application pods..."
BACKEND_POD=$(kubectl get pods -l app=backend -o jsonpath='{.items[0].metadata.name}')
FRONTEND_POD=$(kubectl get pods -l app=frontend -o jsonpath='{.items[0].metadata.name}')

if [ -n "$BACKEND_POD" ]; then
    echo "✅ Backend pod: $BACKEND_POD"
    kubectl get pod $BACKEND_POD
else
    echo "❌ Backend pod not found"
fi

if [ -n "$FRONTEND_POD" ]; then
    echo "✅ Frontend pod: $FRONTEND_POD"
    kubectl get pod $FRONTEND_POD
else
    echo "❌ Frontend pod not found"
fi

# Check Dapr components
echo ""
echo "4. Checking Dapr components..."
COMPONENTS=$(kubectl get components -o name 2>/dev/null | wc -l)
if [ "$COMPONENTS" -gt 0 ]; then
    echo "✅ Found $COMPONENTS Dapr components:"
    kubectl get components
else
    echo "⚠️  No Dapr components found"
fi

# Check Kafka
echo ""
echo "5. Checking Kafka..."
KAFKA_POD=$(kubectl get pods -l strimzi.io/kind=Kafka -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
if [ -n "$KAFKA_POD" ]; then
    echo "✅ Kafka pod: $KAFKA_POD"
    kubectl get pod $KAFKA_POD
else
    echo "⚠️  Kafka pod not found (may be using external service)"
fi

# Check Redis
echo ""
echo "6. Checking Redis..."
REDIS_POD=$(kubectl get pods -l app.kubernetes.io/name=redis -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
if [ -n "$REDIS_POD" ]; then
    echo "✅ Redis pod: $REDIS_POD"
    kubectl get pod $REDIS_POD
else
    echo "⚠️  Redis pod not found (may be using external service)"
fi

# Check services
echo ""
echo "7. Checking services..."
kubectl get svc

# Check health endpoints
echo ""
echo "8. Checking application health..."
if [ -n "$BACKEND_POD" ]; then
    echo "Testing backend health endpoint..."
    kubectl exec $BACKEND_POD -c backend -- curl -f http://localhost:8000/health > /dev/null 2>&1
    if [ $? -eq 0 ]; then
        echo "✅ Backend health check passed"
    else
        echo "❌ Backend health check failed"
    fi
fi

# Test event publishing
echo ""
echo "9. Testing event infrastructure..."
if [ -n "$BACKEND_POD" ]; then
    echo "Checking Dapr sidecar connectivity..."
    kubectl exec $BACKEND_POD -c backend -- curl -f http://localhost:3500/v1.0/healthz > /dev/null 2>&1
    if [ $? -eq 0 ]; then
        echo "✅ Dapr sidecar is healthy"
    else
        echo "❌ Dapr sidecar health check failed"
    fi
fi

# Show recent logs
echo ""
echo "10. Recent backend logs:"
echo "========================"
kubectl logs $BACKEND_POD -c backend --tail=10 2>/dev/null || echo "No backend logs available"

echo ""
echo "11. Recent Dapr logs:"
echo "====================="
kubectl logs $BACKEND_POD -c daprd --tail=10 2>/dev/null || echo "No Dapr logs available"

# Summary
echo ""
echo "==================================="
echo "📊 Verification Summary"
echo "==================================="
echo ""
echo "✅ = Working correctly"
echo "⚠️  = Warning or not applicable"
echo "❌ = Failed or not found"
echo ""
echo "🎯 Next Steps:"
echo "1. Access frontend: minikube service todo-chatbot-frontend"
echo "2. View Dapr dashboard: dapr dashboard -k"
echo "3. Check logs: kubectl logs -l app=backend --all-containers -f"
echo "4. Test API: curl http://\$(minikube ip):30080/health"
