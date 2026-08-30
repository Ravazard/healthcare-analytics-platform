# Healthcare Analytics Platform

> A production-grade, end-to-end healthcare data platform built from scratch — demonstrating the full modern data engineering stack from raw SQL to cloud-managed infrastructure.

[![Python](https://img.shields.io/badge/Python-3.14-blue)](https://python.org)
[![MariaDB](https://img.shields.io/badge/MariaDB-10.6-orange)](https://mariadb.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue)](https://postgresql.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-blue)](https://docker.com)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-k3s-blue)](https://k3s.io)
[![Airflow](https://img.shields.io/badge/Airflow-2.9-green)](https://airflow.apache.org)
[![AWS](https://img.shields.io/badge/AWS-RDS%20%7C%20EC2-orange)](https://aws.amazon.com)

## What This Project Demonstrates

This platform was built to solve a real problem: a hospital needs to convert raw patient visit records into actionable analytics — risk scores, department performance, and clinical insights — automatically, reliably, and at scale.

Every component was built hands-on:
- **No tutorials followed** — architecture designed from scratch
- **Real infrastructure constraints overcome** — built a custom MySQL TCP client in pure Python stdlib when pip and Docker Hub were blocked on enterprise servers
- **Production patterns applied** — not just working code, but code that handles failures, retries, schema migrations, and monitoring

---

## Architecture

This platform is built in two phases, each provisioned with Terraform.

### Phase 1 — Core Analytics Platform

![Phase 1 — Core Analytics Platform](docs/phase1-architecture.png)

The core platform handles operational data ingestion, transformation, and analytics:

- **MariaDB primary/replica** — binary log replication with 0 seconds lag, full failover simulation completed
- **Polyglot ETL** — Apache Airflow orchestrates extraction from MariaDB + MongoDB, transforms with risk scoring, loads to PostgreSQL
- **Analytics warehouse** — PostgreSQL with star schema (fact_visits + 4 dimensions), patient_analytics, and pgvector embeddings
- **dbt transformations** — 5 models across staging → intermediate → marts, 8/8 tests passing
- **Observability** — Prometheus + Grafana 6-panel dashboard, 99.6% buffer pool hit rate, 882K+ connections tracked
- **Kubernetes** — StatefulSet, PVC, CronJob all deployed on k3s
- **Flyway migrations** — V1-V7 versioned schema migrations, idempotent proven
- **AWS RDS** — managed MariaDB with parameter groups, automated backups, PITR
- **CI/CD** — GitHub Actions pipeline: validate → test → migrate → build

---

### Phase 2 — Real-Time Streaming Pipeline

![Phase 2 — Real-Time Streaming Pipeline](docs/phase2-architecture.png)

The streaming layer captures every database change in real time:

- **Debezium 2.4** — reads MariaDB binary log via MySQL connector
- **Redpanda** — Kafka-compatible message queue using only 300MB RAM (vs 2GB for Confluent)
- **CDC operations captured**:
  - `op: r` — initial snapshot of all existing data
  - `op: c` — INSERT events in real time
  - `op: u` — UPDATE events with full before/after values
  - `op: d` — DELETE events
- **Latency** — < 3 seconds from MariaDB change to Kafka topic
- **S3 sink** — Kafka events land in S3 data lake
- **Athena** — serverless SQL queries on S3 (no database server needed)
- **Glue catalog** — auto-discovers schema from S3 files via crawler
- **Terraform** — all AWS resources (S3, Glue, Athena, IAM) provisioned as code

---

### Terraform Infrastructure as Code

All cloud resources are version-controlled and reproducible:

```
terraform/
├── data-lake/     # Phase 1: S3 buckets, Glue, Athena, IAM
└── streaming/     # Phase 2: Kafka sink S3, IAM roles, CloudWatch
```

```bash
# provision entire data lake
cd terraform/data-lake
terraform init && terraform apply

# provision streaming infrastructure
cd terraform/streaming
terraform init && terraform apply
```
## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Operational DB | MariaDB 10.6 | Patient records, visits, audit log |
| Document Store | MongoDB 6.0 | Clinical notes, lab results |
| Analytics DB | PostgreSQL 15 | Analytics warehouse, pgvector |
| ETL Orchestration | Apache Airflow 2.9 | DAG scheduling, retries, monitoring |
| Transformations | dbt 1.8 | SQL models, data quality tests |
| Migrations | Flyway 13 | Versioned schema migrations |
| Containerisation | Docker + Compose | Multi-container stack |
| Orchestration | Kubernetes (k3s) | StatefulSet, PVC, CronJob |
| Monitoring | Prometheus + Grafana | Real-time database metrics |
| Cloud DB | AWS RDS MariaDB | Managed cloud database |
| Vector Search | pgvector 0.8.6 | Clinical note similarity search |
| CI/CD | GitHub Actions + GitLab CI | Automated test/migrate/build/deploy |
| Infrastructure | AWS EC2 (Ubuntu 26.04) | Cloud deployment |

---

## Features

### ETL Pipeline
- **Polyglot extraction** — pulls from MariaDB (structured) and MongoDB (unstructured) in a single pipeline
- **Risk classification engine** — scores patients HIGH/MEDIUM/LOW based on visit frequency, cost spikes, and care gaps
- **Upsert pattern** — `ON DUPLICATE KEY UPDATE` ensures idempotent loads
- **Run logging** — every pipeline execution logged with row counts and duration
- **Pure Python fallback** — custom MySQL wire protocol TCP client (200 lines of stdlib) for environments without pip access

### Data Transformations (dbt)
- **5 models** across 3 layers: staging → intermediate → marts
- **8 data quality tests** — all passing
- **patient_risk_report** — joins segments with department performance
- **dept_performance_report** — revenue per patient, visits per patient

### Database Schema
- **6 tables** with foreign keys, constraints, and indexes
- **3 stored procedures** — patient history, department report, add visit
- **2 functions** — patient age calculation, risk level scoring
- **3 triggers** — before insert validation, after insert audit, after update audit
- **Full audit trail** — every visit change recorded with old/new values

### Schema Migrations (Flyway)
V1 — initial schema
V2 — audit log table
V3 — analytics table
V4 — ETL run log
V5 — performance indexes
V6 — monitoring user
V7 — risk level index
R — stored procedures (repeatable)
### Kubernetes Deployment
- **StatefulSet** — MariaDB with stable pod identity (mariadb-0)
- **PersistentVolumeClaim** — 5GB storage surviving pod deletion
- **CronJob** — ETL runs every minute, exits cleanly
- **Services** — ClusterIP (internal) + NodePort (external)
- **Secrets** — credentials encrypted in etcd
- **ConfigMap** — MariaDB config mounted as volume

### Monitoring
- **mysqld-exporter** scrapes MariaDB metrics every 15 seconds
- **Prometheus** stores 15 days of time series data
- **Grafana dashboard** with 6 panels imported via API
- **Real metrics**: 882,000+ connections tracked, 99.6% buffer pool hit rate

### Vector Search (pgvector)
- **384-dimension embeddings** stored in PostgreSQL
- **ivfflat index** for approximate nearest neighbor search
- **Cosine similarity** search on clinical notes
- Cardiac notes cluster with distance < 0.001, cross-specialty distance > 0.99

### AWS RDS
- **Parameter group** — custom slow_query_log, max_connections tuning
- **Automated backups** — daily to S3, 1-day retention
- **Point-in-time recovery** — restore to any second within retention window
- **CloudWatch monitoring** — CPU, connections, IOPS built-in
- **Read replica** — created and promoted during failover simulation

### MariaDB Replication
- Primary/replica setup with binary log (ROW format)
- Replication lag: 0 seconds during normal operation
- Full failover simulation: stopped primary → promoted replica → reversed roles

---

## Project Structure
healthcare-analytics-platform/
├── database/
│ ├── healthcare_db_complete.sql # complete schema + seed data
│ └── migrations/ # V1-V7 Flyway migrations + R repeatable
├── etl/
│ ├── pipeline.py # main ETL orchestrator
│ ├── extract.py # MariaDB extraction
│ ├── transform.py # risk calculation + enrichment
│ ├── load.py # PostgreSQL upsert
│ ├── pipeline_polyglot.py # MariaDB + MongoDB → PostgreSQL
│ ├── extract_polyglot.py # polyglot extraction
│ ├── transform_polyglot.py # MongoDB enrichment
│ ├── load_polyglot.py # PostgreSQL load with ON CONFLICT
│ ├── pgvector_demo.py # clinical note similarity search
│ ├── requirements.txt
│ └── Dockerfile
├── airflow/
│ └── dags/
│ └── healthcare_etl_dag.py # Airflow DAG (5 tasks, retries, schedule)
├── docker/
│ └── docker-compose.yml # full stack: ETL + monitoring (profiles)
├── kubernetes/
│ ├── namespace/namespace.yml
│ ├── mariadb/ # secret, configmap, pvc, statefulset, service
│ └── etl/ # deployment + cronjob
├── monitoring/
│ ├── prometheus/prometheus.yml
│ └── grafana/ # dashboard JSON + provisioning
└── cicd/
├── .github/workflows/ # GitHub Actions: validate→test→migrate→build
└── .gitlab-ci.yml # GitLab CI equivalent
---

## Quick Start

### Prerequisites
- Docker + Docker Compose
- Python 3.11+
- kubectl (for Kubernetes deployment)

### Local Setup

```bash
# clone
git clone https://github.com/Ravazard/healthcare-analytics-platform.git
cd healthcare-analytics-platform

# create network
docker network create healthcare-net

# start databases
docker run -d --name mariadb --network healthcare-net \
    -e MARIADB_ROOT_PASSWORD=adminpwd \
    -e MARIADB_DATABASE=healthcare_db \
    -p 3306:3306 mariadb:10.6.7

# load schema + seed data
docker exec -i mariadb mariadb -u root -padminpwd \
    < database/healthcare_db_complete.sql

# install dependencies
pip install pymysql pymongo psycopg2-binary

# run ETL pipeline
cd etl && python3 pipeline.py

# start full monitoring stack
cd ../docker
docker compose --profile monitoring up -d

# access Grafana (admin / healthcare123)
open http://localhost:3000
```

### Run Flyway Migrations

```bash
docker run --rm --network host \
    -v $(pwd)/database/migrations:/flyway/sql \
    flyway/flyway:latest \
    -url="jdbc:mariadb://127.0.0.1:3306/healthcare_db" \
    -user=root -password=adminpwd \
    -baselineOnMigrate=true migrate
```

### Deploy to Kubernetes

```bash
kubectl apply -f kubernetes/namespace/
kubectl apply -f kubernetes/mariadb/
kubectl apply -f kubernetes/etl/
kubectl get pods -n healthcare --watch
```

### Run dbt Models

```bash
docker run --rm --network host \
    -v $(pwd)/dbt:/usr/app/dbt \
    -v ~/.dbt:/root/.dbt \
    -w /usr/app/dbt \
    healthcare-dbt dbt run && dbt test
```

---

## Key Results

| Metric | Value |
|--------|-------|
| ETL pipeline runs | 9+ successful runs logged |
| dbt tests | 8/8 passing |
| Buffer pool hit rate | 99.6% |
| Total DB connections tracked | 882,000+ |
| Replication lag | 0 seconds |
| Flyway migrations | V1-V7 applied, idempotent proven |
| Kubernetes CronJob runs | 2+ successful completions |
| pgvector cosine similarity | <0.001 (same medical topic) |
| AWS RDS | Parameter groups + PITR backups configured |
| Airflow DAG runs | 2 successful, 5 tasks each |

---

## What I Learned

This project was built while working on enterprise servers with no internet access, blocked PyPI, and no Docker Hub. Key engineering decisions made under constraints:

- **Custom MySQL TCP client** — implemented MySQL wire protocol (authentication handshake, query execution, result parsing) in 200 lines of pure Python stdlib when pymysql was unavailable
- **DOCKER_BUILDKIT=0** — bypassed registry verification to use locally cached images
- **Custom bridge networks** — solved DNS resolution for container-to-container communication
- **SSH tunnelling** — bypassed corporate firewall blocking ports 3000/9090 by tunnelling through port 22

---

## Author

**Ravazard** — Database Engineer transitioning to Data Platform Engineer

- GitHub: [github.com/Ravazard](https://github.com/Ravazard)
- Project: Built over 3 months of focused learning (3-5 hrs/week)
- Stack progression: Basic SQL → Advanced SQL → ETL → Docker → Kubernetes → Cloud

---

## License

MIT License — feel free to use this as a reference for your own data platform projects.
