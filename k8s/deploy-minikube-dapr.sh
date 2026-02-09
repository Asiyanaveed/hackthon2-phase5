#!/bin/bash
set -e

echo "🚀 Phase V: Deploying Todo App with Dapr to Minikube"
echo "======================================================"

# Check if Minikube is running
if ! minikube status > /dev/null 2>&1; then
    echo "Starting Minikube..."
    minikube start --memory=8192 --cpus=4
fi

# Install Dapr on Kubernetes
echo ""
echo "📦 Installing Dapr..."
if ! dapr status -k > /dev/null 2>&1; then
    dapr init --kubernetes --wait
    echo "✅ Dapr installed successfully"
else
    echo "✅ Dapr already installed"
fi

# Install Strimzi Kafka Operator
echo ""
echo "📦 Installing Strimzi Kafka Operator..."
kubectl create namespace kafka || true
kubectl apply -f 'https://strimzi.io/install/latest?namespace=kafka' -n kafka

echo "Waiting for Strimzi operator to be ready..."
kubectl wait --for=condition=Ready pod -l name=strimzi-cluster-operator -n kafka --timeout=300s

# Create Kafka cluster
echo ""
echo "📦 Creating Kafka cluster..."
kubectl apply -f k8s/kafka-cluster.yaml

echo "Waiting for Kafka cluster to be ready..."
kubectl wait kafka/todo-kafka --for=condition=Ready --timeout=600s

# Install Redis using Helm
echo ""
echo "📦 Installing Redis..."
helm repo add bitnami https://charts.bitnami.com/bitnami || true
helm repo update

if ! helm list | grep -q redis; then
    helm install redis bitnami/redis \
        --set auth.enabled=false \
        --set architecture=standalone \
        --set master.persistence.enabled=false
else
    echo "✅ Redis already installed"
fi

echo "Waiting for Redis to be ready..."
kubectl wait --for=condition=Ready pod -l app.kubernetes.io/name=redis --timeout=300s

# Build Docker images
echo ""
echo "🔨 Building Docker images..."
eval $(minikube docker-env)

docker build -t todo-backend:phase5 -f Dockerfile.backend .
docker build -t todo-frontend:phase5 -f Dockerfile.frontend ./frontend

# Deploy application with Helm
echo ""
echo "📦 Deploying application..."
helm upgrade --install todo-chatbot k8s/helm \
    --values k8s/helm/values.yaml \
    --values k8s/helm/values-minikube.yaml \
    --values k8s/helm/values-secrets.yaml \
    --set backend.image.tag=phase5 \
    --set frontend.image.tag=phase5 \
    --set dapr.enabled=true \
    --wait \
    --timeout 10m

# Wait for deployments
echo ""
echo "⏳ Waiting for deployments to be ready..."
kubectl wait --for=condition=Available deployment/todo-chatbot-backend --timeout=300s
kubectl wait --for=condition=Available deployment/todo-chatbot-frontend --timeout=300s

# Show status
echo ""
echo "✅ Deployment complete!"
echo ""
echo "📊 Cluster Status:"
echo "=================="
kubectl get pods
echo ""
echo "🔗 Access URLs:"
echo "==============="
echo "Frontend: http://$(minikube ip):30080"
echo "Backend: http://$(minikube ip):$(kubectl get svc todo-chatbot-backend -o jsonpath='{.spec.ports[0].nodePort}')"
echo ""
echo "🔍 Dapr Components:"
echo "==================="
kubectl get components
echo ""
echo "📝 View logs:"
echo "============="
echo "Backend: kubectl logs -l app=backend -c backend"
echo "Dapr sidecar: kubectl logs -l app=backend -c daprd"
echo ""
echo "🎉 Phase V deployment successful!"
