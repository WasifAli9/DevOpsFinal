#!/bin/bash
set -e

sudo usermod -aG docker jenkins
sudo mkdir -p /var/lib/jenkins/.kube /var/lib/jenkins/.minikube /var/lib/jenkins/.docker
sudo cp -r /home/ubuntu/.kube/. /var/lib/jenkins/.kube/
sudo cp -r /home/ubuntu/.minikube/. /var/lib/jenkins/.minikube/
sudo cp /home/ubuntu/.docker/config.json /var/lib/jenkins/.docker/config.json
sudo sed -i 's|/home/ubuntu|/var/lib/jenkins|g' /var/lib/jenkins/.kube/config
sudo chown -R jenkins:jenkins /var/lib/jenkins/.kube /var/lib/jenkins/.minikube /var/lib/jenkins/.docker
sudo chmod 600 /var/lib/jenkins/.kube/config /var/lib/jenkins/.docker/config.json

# Give Jenkins permission to talk to the Docker socket used by Minikube.
sudo chmod 666 /var/run/docker.sock || true

minikube addons enable metrics-server || true

# Create credentials and pipeline job through the local Jenkins script console.
CRUMB=$(curl -s -u admin:CampusMartLab2026 'http://127.0.0.1:8080/crumbIssuer/api/xml?xpath=concat(//crumbRequestField,":",//crumb)')
curl -s -u admin:CampusMartLab2026 -H "$CRUMB" --data-urlencode "script=$(cat /tmp/create-jenkins-job.groovy)" http://127.0.0.1:8080/scriptText
echo
sudo -u jenkins kubectl get nodes
