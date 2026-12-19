# CampusMart DevOps Lab

This repo has a small campus store app and the DevOps files used to build, test, deploy, and monitor it.

## What is inside

- `frontend` - web pages for login, products, and orders
- `user-service` - register and login
- `catalog-service` - product list and stock
- `order-service` - place orders (talks to user and catalog services)
- PostgreSQL - stores users, products, and orders
- `Jenkinsfile` - CI/CD pipeline
- `k8s` - Kubernetes YAML files
- `monitoring` - Prometheus and Grafana files
- `tests/selenium` - functional tests
- `loadtest` - Locust load script

## Local run with Docker

```bash
docker compose up --build
```

Open http://localhost:8081

Demo login:
- username: `student`
- password: `student123`
