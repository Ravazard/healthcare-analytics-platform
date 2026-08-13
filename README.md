# Healthcare Analytics Platform

A production-grade, end-to-end healthcare data platform demonstrating modern data engineering practices across the full stack.

## Architecture
## Tech Stack

| Layer | Technology |
|-------|-----------|
| Operational DB | MariaDB 10.6 |
| Document Store | MongoDB 6.0 |
| Analytics DB | PostgreSQL 15 |
| ETL Orchestration | Apache Airflow 2.9 |
| Transformations | dbt 1.8 |
| Migrations | Flyway 13 |
| Containerisation | Docker + Docker Compose |
| Orchestration | Kubernetes (k3s) |
| Monitoring | Prometheus + Grafana |
| Cloud DB | AWS RDS MariaDB |
| Vector Search | pgvector 0.8.6 |
| CI/CD | GitHub Actions + GitLab CI |
| Infrastructure | AWS EC2 (Ubuntu 26.04) |

## Features

- **Polyglot ETL** — extracts from MariaDB and MongoDB, loads to PostgreSQL
- **Risk classification** — HIGH/MEDIUM/LOW patient risk engine
- **dbt models** — staging → intermediate → marts with 8 passing tests
- **Live monitoring** — 6-panel Grafana dashboard (buffer pool hit rate 99.6%)
- **Kubernetes deployment** — StatefulSet, PVC, CronJob, Services
- **Database migrations** — 7 Flyway versioned migrations, idempotent
- **Vector similarity search** — clinical note embeddings with pgvector
- **Star schema data warehouse** — fact_visits + 4 dimension tables
- **AWS RDS** — managed cloud database with parameter groups and automated backups
- **Airflow DAG** — scheduled ETL with retries, task dependencies, web UI
- **MariaDB replication** — primary/replica setup with failover simulation

## Project Structure
## Quick Start

```bash
# clone
git clone https://github.com/Ravazard/healthcare-analytics-platform.git
cd healthcare-analytics-platform

# start full stack
docker network create healthcare-net
docker compose -f docker/docker-compose.yml --profile monitoring up -d

# load schema
docker exec -i mariadb mariadb -u root -padminpwd < database/healthcare_db_complete.sql

# run ETL pipeline
cd etl && python3 pipeline.py

# run Flyway migrations
docker run --rm --network host \
    -v $(pwd)/database/migrations:/flyway/sql \
    flyway/flyway:latest \
    -url="jdbc:mariadb://127.0.0.1:3306/healthcare_db" \
    -user=root -password=adminpwd migrate

# access Grafana
open http://localhost:3000  # admin / healthcare123
```

## Key Results
## Author

Database Engineer → Data Platform Engineer  
Learning project: MariaDB/PostgreSQL → Modern Data Stack

## Key Results

| Metric | Value |
|--------|-------|
| ETL pipeline runs | 9+ successful runs logged |
| dbt tests | 8/8 passing |
| Buffer pool hit rate | 99.6% |
| Total DB connections | 882,000+ |
| Replication lag | 0 seconds |
| Flyway migrations | V1-V7 applied, idempotent |
| Kubernetes pods | StatefulSet + CronJob running |
| pgvector similarity | <0.001 cosine distance (same topic) |
| AWS RDS | Parameter groups + automated backups |
| Airflow DAG | 2 successful runs, 5 tasks each |

## Author

Database Engineer → Data Platform Engineer
Learning project: MariaDB/PostgreSQL → Modern Data Stack
