pipeline {
    agent any

    triggers {
        githubPush()
    }

    environment {
        IMAGE_TAG = "${BUILD_NUMBER}"
        COMPOSE_PROJECT_NAME = "campusmart"
    }

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    stages {
        stage('Code Fetch') {
            steps {
                checkout scm
                script {
                    env.GIT_COMMIT_SHORT = sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
                    env.GIT_BRANCH_NAME = (env.GIT_BRANCH ?: env.BRANCH_NAME ?: 'main').replace('origin/', '')
                    env.GIT_REPO_URL = sh(script: 'git config --get remote.origin.url', returnStdout: true).trim()
                }
                echo "Repository : ${env.GIT_REPO_URL}"
                echo "Branch     : ${env.GIT_BRANCH_NAME}"
                echo "Commit     : ${env.GIT_COMMIT_SHORT}"
                echo "Checkout   : SUCCESS"
            }
        }

        stage('Code Build') {
            agent {
                docker {
                    image 'python:3.11'
                    reuseNode true
                    args '-u root'
                }
            }
            steps {
                sh '''
                    python --version
                    pip install --upgrade pip
                    pip install -r user-service/requirements.txt
                    pip install -r catalog-service/requirements.txt
                    pip install -r order-service/requirements.txt
                    python -m py_compile user-service/app.py user-service/db.py
                    python -m py_compile catalog-service/app.py catalog-service/db.py
                    python -m py_compile order-service/app.py order-service/db.py
                    echo "Build completed for all microservices"
                '''
            }
        }

        stage('Code Unit Testing') {
            agent {
                docker {
                    image 'python:3.11'
                    reuseNode true
                    args '-u root'
                }
            }
            steps {
                sh '''
                    pip install -r user-service/requirements.txt
                    pip install -r catalog-service/requirements.txt
                    pip install -r order-service/requirements.txt
                    mkdir -p reports
                    chmod 777 reports
                    pytest user-service/tests --junitxml=reports/user-service-tests.xml
                    pytest catalog-service/tests --junitxml=reports/catalog-service-tests.xml
                    pytest order-service/tests --junitxml=reports/order-service-tests.xml
                '''
            }
            post {
                always {
                    junit 'reports/*-tests.xml'
                }
            }
        }

        stage('Docker Image Creation') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DH_USER', passwordVariable: 'DH_PASS')]) {
                    sh '''
                        echo "$DH_PASS" | docker login -u "$DH_USER" --password-stdin
                        docker build -t $DH_USER/campusmart-user:$IMAGE_TAG -t $DH_USER/campusmart-user:latest ./user-service
                        docker build -t $DH_USER/campusmart-catalog:$IMAGE_TAG -t $DH_USER/campusmart-catalog:latest ./catalog-service
                        docker build -t $DH_USER/campusmart-order:$IMAGE_TAG -t $DH_USER/campusmart-order:latest ./order-service
                        docker build -t $DH_USER/campusmart-frontend:$IMAGE_TAG -t $DH_USER/campusmart-frontend:latest ./frontend
                        docker push $DH_USER/campusmart-user:$IMAGE_TAG
                        docker push $DH_USER/campusmart-user:latest
                        docker push $DH_USER/campusmart-catalog:$IMAGE_TAG
                        docker push $DH_USER/campusmart-catalog:latest
                        docker push $DH_USER/campusmart-order:$IMAGE_TAG
                        docker push $DH_USER/campusmart-order:latest
                        docker push $DH_USER/campusmart-frontend:$IMAGE_TAG
                        docker push $DH_USER/campusmart-frontend:latest
                    '''
                }
            }
        }

        stage('Functional Testing') {
            steps {
                sh '''
                    docker compose down -v || true
                    docker compose up -d --build
                    echo "Waiting for the application to start..."
                    for i in 1 2 3 4 5 6 7 8 9 10; do
                        if curl -fsS http://localhost:8081/health; then
                            break
                        fi
                        sleep 5
                    done
                    python3 -m pip install --user -r tests/selenium/requirements.txt
                    mkdir -p screenshots reports
                    chmod 777 screenshots reports || true
                    export PATH="$PATH:/var/lib/jenkins/.local/bin"
                    unset CHROME_BIN || true
                    BASE_URL=http://localhost:8081 SCREENSHOT_DIR=screenshots python3 -m pytest tests/selenium --junitxml=/tmp/selenium-tests.xml
                    cp /tmp/selenium-tests.xml reports/selenium-tests.xml
                '''
            }
            post {
                always {
                    junit 'reports/selenium-tests.xml'
                    archiveArtifacts artifacts: 'screenshots/*.png', allowEmptyArchive: true
                    sh 'docker compose down -v || true'
                }
            }
        }

        stage('Kubernetes Deployment') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DH_USER', passwordVariable: 'DH_PASS')]) {
                    sh '''
                        if ! kubectl get nodes | grep -q Ready; then
                            minikube start --driver=docker --memory=900mb --cpus=2 --force
                        fi
                        kubectl get nodes
                        minikube addons enable metrics-server || true
                        kubectl rollout status deployment/metrics-server -n kube-system --timeout=180s || true
                        kubectl apply -f k8s/namespace.yaml
                        kubectl apply -f k8s/postgres.yaml
                        kubectl wait --for=condition=available --timeout=180s deployment/postgres -n campusmart

                        for f in k8s/user-service.yaml k8s/catalog-service.yaml k8s/order-service.yaml k8s/frontend.yaml; do
                            sed "s|DOCKERHUB_USER|$DH_USER|g; s|IMAGE_TAG|$IMAGE_TAG|g" "$f" | kubectl apply -f -
                        done

                        kubectl rollout status deployment/user-service -n campusmart --timeout=300s
                        kubectl rollout status deployment/catalog-service -n campusmart --timeout=300s
                        kubectl rollout status deployment/order-service -n campusmart --timeout=300s
                        kubectl rollout status deployment/frontend -n campusmart --timeout=300s

                        kubectl get pods,svc,pvc,hpa -n campusmart
                        minikube service frontend -n campusmart --url || true
                    '''
                }
            }
        }

        stage('Prometheus / Grafana') {
            steps {
                sh '''
                    kubectl apply -f monitoring/prometheus.yaml
                    kubectl create configmap grafana-dashboards --from-file=campusmart.json=monitoring/grafana-dashboard.json -n monitoring --dry-run=client -o yaml | kubectl apply -f -
                    kubectl rollout status deployment/prometheus -n monitoring --timeout=360s
                    kubectl rollout status deployment/grafana -n monitoring --timeout=360s
                    kubectl rollout status deployment/kube-state-metrics -n monitoring --timeout=360s
                    kubectl get pods -n monitoring
                '''
            }
        }

        stage('Scaling and Recovery') {
            steps {
                sh '''
                    python3 -m venv /tmp/campusmart-locust
                    /tmp/campusmart-locust/bin/pip install locust
                    export PATH="/tmp/campusmart-locust/bin:$PATH"
                    chmod +x scripts/k8s-demo.sh
                    bash scripts/k8s-demo.sh
                '''
            }
            post {
                always {
                    archiveArtifacts artifacts: 'reports/*', allowEmptyArchive: true
                }
            }
        }

        stage('Cleanup') {
            steps {
                echo "Waiting 12 minutes so the application and monitoring can be checked..."
                sleep time: 12, unit: 'MINUTES'
                sh '''
                    docker compose down -v || true
                    docker ps -aq --filter "name=campusmart" | xargs -r docker rm -f
                    docker images --format "{{.Repository}}:{{.Tag}}" | grep campusmart | xargs -r docker rmi -f || true
                    kubectl delete namespace campusmart --ignore-not-found=true
                    kubectl delete namespace monitoring --ignore-not-found=true
                    kubectl delete pv postgres-pv --ignore-not-found=true
                '''
            }
        }
    }

    post {
        failure {
            echo "Pipeline failed. Later stages were stopped."
            sh 'docker compose down -v || true'
        }
    }
}
