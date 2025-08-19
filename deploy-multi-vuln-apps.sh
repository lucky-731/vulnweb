#!/bin/bash

# Script untuk deploy vulnerable web app ke 5 port berbeda di Kubernetes
# Author: Pentest Lab Automation
# Usage: ./deploy-multi-vuln-apps.sh

set -e

echo "=== Deploying Vulnerable Web Apps to 5 Ports ==="

# Build local SQLite image
echo "1. Building local SQLite image..."
docker build -t vulnerable-web-app:latest .

# Load image ke cluster (jika menggunakan kind/minikube)
echo "2. Loading image to cluster..."
docker save vulnerable-web-app:latest | sudo k3s ctr images import -


# Deploy ke Kubernetes
echo "3. Deploying to Kubernetes..."
kubectl apply -f k8s-multi-deploy.yaml

# Force deployments to use the local image repo
echo "3b. Setting image to vulnerable-web-app:latest..."
kubectl -n vulnerable-targets set image deployment/vulnerable-web-app-1 vuln-app=vulnerable-web-app:latest --record=true
kubectl -n vulnerable-targets set image deployment/vulnerable-web-app-2 vuln-app=vulnerable-web-app:latest --record=true
kubectl -n vulnerable-targets set image deployment/vulnerable-web-app-3 vuln-app=vulnerable-web-app:latest --record=true
kubectl -n vulnerable-targets set image deployment/vulnerable-web-app-4 vuln-app=vulnerable-web-app:latest --record=true
kubectl -n vulnerable-targets set image deployment/vulnerable-web-app-5 vuln-app=vulnerable-web-app:latest --record=true

# Ensure the image is never pulled (use local image)
echo "3c. Setting imagePullPolicy=Never..."
kubectl -n vulnerable-targets patch deployment vulnerable-web-app-1 --type='json' -p '[{"op":"replace","path":"/spec/template/spec/containers/0/imagePullPolicy","value":"Never"}]' || true
kubectl -n vulnerable-targets patch deployment vulnerable-web-app-2 --type='json' -p '[{"op":"replace","path":"/spec/template/spec/containers/0/imagePullPolicy","value":"Never"}]' || true
kubectl -n vulnerable-targets patch deployment vulnerable-web-app-3 --type='json' -p '[{"op":"replace","path":"/spec/template/spec/containers/0/imagePullPolicy","value":"Never"}]' || true
kubectl -n vulnerable-targets patch deployment vulnerable-web-app-4 --type='json' -p '[{"op":"replace","path":"/spec/template/spec/containers/0/imagePullPolicy","value":"Never"}]' || true
kubectl -n vulnerable-targets patch deployment vulnerable-web-app-5 --type='json' -p '[{"op":"replace","path":"/spec/template/spec/containers/0/imagePullPolicy","value":"Never"}]' || true

# Wait for deployments
echo "4. Waiting for deployments to be ready..."
kubectl wait --for=condition=available --timeout=300s deployment/vulnerable-web-app-1 -n vulnerable-targets
kubectl wait --for=condition=available --timeout=300s deployment/vulnerable-web-app-2 -n vulnerable-targets
kubectl wait --for=condition=available --timeout=300s deployment/vulnerable-web-app-3 -n vulnerable-targets
kubectl wait --for=condition=available --timeout=300s deployment/vulnerable-web-app-4 -n vulnerable-targets
kubectl wait --for=condition=available --timeout=300s deployment/vulnerable-web-app-5 -n vulnerable-targets

# Show deployment status
echo "5. Deployment Status:"
kubectl get pods -n vulnerable-targets -o wide
echo
kubectl get services -n vulnerable-targets
echo

# Get cluster info for access
if kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="ExternalIP")].address}' | grep -q .; then
    CLUSTER_IP=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="ExternalIP")].address}')
elif kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}' | grep -q .; then
    CLUSTER_IP=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
else
    CLUSTER_IP="localhost"
fi

echo "=== Access URLs ==="
echo "Vulnerable App 1: http://${CLUSTER_IP}:8080"
echo "Vulnerable App 2: http://${CLUSTER_IP}:8081"
echo "Vulnerable App 3: http://${CLUSTER_IP}:8082"
echo "Vulnerable App 4: http://${CLUSTER_IP}:8083"
echo "Vulnerable App 5: http://${CLUSTER_IP}:8084"
echo

echo "=== Internal Service URLs (for scanner tools) ==="
echo "App 1: http://vulnerable-web-app-1-svc.vulnerable-targets.svc.cluster.local:8080"
echo "App 2: http://vulnerable-web-app-2-svc.vulnerable-targets.svc.cluster.local:8081"
echo "App 3: http://vulnerable-web-app-3-svc.vulnerable-targets.svc.cluster.local:8082"
echo "App 4: http://vulnerable-web-app-4-svc.vulnerable-targets.svc.cluster.local:8083"
echo "App 5: http://vulnerable-web-app-5-svc.vulnerable-targets.svc.cluster.local:8084"
echo

echo "=== Pentest Lab Integration ==="
echo "Update your pentest lab targets with these URLs:"
echo "- Use internal service URLs for scanner pods"
echo "- Use external NodePort URLs for manual testing"
echo
echo "Deploy completed successfully!"

# Additional steps for VPS fix
echo ""
echo "=== VPS Fix Steps ==="
echo "If you encounter MySQL errors, run these commands:"
echo ""
echo "1. Stop all pods:"
echo "   kubectl delete pods -l app=vulnerable-web-app -n vulnerable-targets --grace-period=0 --force"
echo ""
echo "2. Verify image is local:"
echo "   kubectl get pods -n vulnerable-targets -o jsonpath='{range .items[*]}{.metadata.name}{\": \"}{.spec.containers[0].image}{\"\\n\"}{end}'"
echo ""
echo "3. Check for MySQL syntax:"
echo "   kubectl exec -n vulnerable-targets -it deploy/vulnerable-web-app-1 -- sh -c \"grep -n 'USE\\\\|mysql' /app/app.py || true\""
echo ""
echo "4. Test API endpoint:"
echo "   curl http://localhost:8080/api/debug"
echo ""
echo "5. Setup port forwarding:"
echo "   ./setup-port-forwarding.sh"
