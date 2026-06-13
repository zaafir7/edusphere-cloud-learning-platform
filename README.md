# EduSphere – Docker Proof of Concept

**Module:** Virtualisation & Cloud Computing (6503SEPA)  
**Version:** 1.0  

---

## Overview

This is a 3-tier, container-based Proof of Concept for the **EduSphere Cloud Learning Resource Manager**. It demonstrates the core application logic (student authentication → resource delivery → access logging) running inside Docker containers with elementary High Availability at every tier.

```
Browser ──► Nginx LB (x2) ──► Flask App (x2) ──► PostgreSQL (x2)
           [Tier 1: Edge]    [Tier 2: Web/App]   [Tier 3: Data]
```

---

## Prerequisites

Before starting, install the following:

| Tool | Version | Download |
|------|---------|----------|
| Docker Desktop | 4.x+ | https://www.docker.com/products/docker-desktop |
| WSL 2 (Windows only) | 2.x | Enable via PowerShell: `wsl --install` |

> **Windows users:** Enable WSL 2 integration in Docker Desktop → Settings → Resources → WSL Integration.

---

## Directory Structure

```
docker-poc/
├── docker-compose.yaml       ← Single file to start everything
├── nginx/
│   ├── Dockerfile            ← Builds Nginx load balancer image
│   └── nginx.conf            ← Upstream config (round-robin, health probes)
├── webapp/
│   ├── Dockerfile            ← Builds Flask app image
│   ├── app.py                ← Flask application (all endpoints)
│   └── requirements.txt      ← Python dependencies
└── db-init/
    └── 01_init.sql           ← Creates tables + seeds demo student data
```

---

## How to Start the Solution

Open a terminal in the `docker-poc/` directory and run:

```bash
docker compose up --build -d
```

**What this does:**
1. Builds the Nginx and Flask container images
2. Starts **6 containers** in the correct dependency order:
   - `postgres_primary` and `postgres_replica` (database tier)
   - `webapp_1` and `webapp_2` (application tier — wait for DB to be healthy)
   - `nginx_lb_1` and `nginx_lb_2` (load balancer tier — wait for apps)
3. Seeds the database with demo student records

Wait approximately **20–30 seconds** for all health checks to pass. Then check status:

```bash
docker compose ps
```

All containers should show `healthy` or `running`.

---

## How to Test the Solution

### Test 1 – Access the Web Application

Open your browser and go to:

- **Load Balancer 1:** http://localhost:8080
- **Load Balancer 2:** http://localhost:8081

You should see the EduSphere login page.

### Test 2 – Log in with a Demo Student

Use these credentials (seeded by `db-init/01_init.sql`):

| Student ID | Course Code | Name |
|-----------|-------------|------|
| `12345678` | `6503SEPA`  | Alice Johnson |
| `87654321` | `6503SEPA`  | Bob Smith |
| `12345678` | `5401COMP`  | Alice Johnson |
| `99887766` | `6503SEPA`  | David Lee |

After logging in, click **Download Resources ZIP** to trigger a file download.

### Test 3 – View Access Logs

Visit http://localhost:8080/logs to see a table of all recorded access events, including which container instance served each request.

### Test 4 – Health Check Endpoint

```bash
curl http://localhost:8080/health
# Expected: {"db_connected": true, "instance": "webapp_1", "status": "ok"}
```

### Test 5 – High Availability (Kill a Container)

**App tier HA – kill one webapp:**
```bash
docker stop webapp_1
```
The application continues to work — refresh http://localhost:8080 and requests are served entirely by `webapp_2`. The `/logs` endpoint will show only `webapp_2` in the `served_by` column.

Restore it:
```bash
docker start webapp_1
```

**LB tier HA – kill one load balancer:**
```bash
docker stop nginx_lb_1
```
Port 8080 goes down, but the application is still fully accessible on http://localhost:8081.

Restore it:
```bash
docker start nginx_lb_1
```

**DB tier HA – kill the primary database:**
```bash
docker stop postgres_primary
```
> ⚠️ Note: In this PoC, the replica is a warm standby but does not automatically promote. The app will return a 503 on `/health` until the primary is restored. In production, Patroni or Azure PostgreSQL Flexible Server handles automatic failover transparently.

Restore it:
```bash
docker start postgres_primary
```

### Test 6 – Load Balancing in Action

Open two browser tabs pointing to http://localhost:8080/health and refresh several times. Notice the `instance` field alternates between `webapp_1` and `webapp_2`, confirming round-robin load balancing is working.

---

## How to Stop the Solution

```bash
docker compose down
```

To also delete the database volumes (fresh start next time):
```bash
docker compose down -v
```

---

## Viewing Logs

```bash
# All containers
docker compose logs -f

# Specific container
docker compose logs -f webapp_1
docker compose logs -f nginx_lb_1
docker compose logs -f postgres_primary
```

---

## Functioning Components

| Feature | Status | Notes |
|---------|--------|-------|
| Student login (ID + course code) | ✅ Working | Validated against PostgreSQL |
| Session management | ✅ Working | Flask server-side sessions |
| Resource download | ✅ Working | Returns placeholder .txt file |
| Access logging to DB | ✅ Working | Records student_id, course, timestamp, instance |
| View access logs | ✅ Working | /logs endpoint |
| Health check endpoint | ✅ Working | /health returns JSON status |
| Load balancing (round-robin) | ✅ Working | Nginx upstream across webapp_1 & webapp_2 |
| App-tier HA | ✅ Working | Kill webapp_1 → webapp_2 continues serving |
| LB-tier HA | ✅ Working | Two independent Nginx containers on ports 8080/8081 |
| DB warm standby | ✅ Working | postgres_replica starts with same schema/data |
| Automatic DB failover | ⚠️ Partial | Manual restart required in PoC; automated in Azure production |
| HTTPS / TLS | ❌ Not in PoC | Handled by Azure Front Door in the cloud design |
| Real ZIP resource files | ❌ Not in PoC | Would use Azure Blob Storage + SAS URLs in production |
| JWT authentication | ❌ Not in PoC | Flask sessions used; JWT described in cloud design |

---

## Troubleshooting

**Containers won't start / port already in use:**
```bash
# Check what is using port 8080
netstat -ano | findstr :8080   # Windows
lsof -i :8080                  # Mac/Linux
# Change ports in docker-compose.yaml if needed (e.g. "8090:80")
```

**Database not initialising:**
```bash
docker compose down -v   # Remove old volumes
docker compose up --build -d
```

**Permission errors on Windows:**
Make sure WSL 2 is enabled and Docker Desktop is set to use the WSL 2 backend.

---

## GitLab Repository Setup

Name your repository exactly as specified:

```
V&CC-24-CwCk1-<your-student-number>
```

Push all files:

```bash
git init
git add .
git commit -m "Initial commit: EduSphere Docker PoC - 3-tier HA architecture"
git remote add origin https://gitlab.com/<your-username>/V-CC-24-CwCk1-<student-no>.git
git push -u origin main
```

Ensure you share the repository with the teaching team with **Developer** access (not Guest).

Suggested commit messages as you develop:
- `feat: add Nginx load balancer with upstream health probes`
- `feat: add Flask app with login, resources, logs, health endpoints`
- `feat: add PostgreSQL init with students and access_logs tables`
- `feat: add docker-compose with 3-tier HA config`
- `docs: add comprehensive README`
- `fix: correct DB healthcheck timing in compose`
