# Lab Asset Manager (Work in Progress)

A containerized web application for tracking laboratory equipment, digitizing custody/checkout workflows, reducing inventory loss, and generating better data for lab management.

## Why I Built This
Our college labs previously tracked equipment and issued items manually using pen-and-paper registers and Excel sheets, forcing lab in-charges to re-type records by hand. By digitizing the entire give-and-take workflow and adding built-in analytics, this system:
* **Saves staff time** by replacing manual data entry and paper registers with automated tracking.
* **Saves money** by improving accountability and reducing misplaced or unreturned equipment.
* **Improves assessments** by turning raw checkout logs into structured analytics that help lab in-charges monitor usage patterns, inventory health, and recurring bottlenecks.

## Tech Stack
* **Backend:** Python, FastAPI, Uvicorn
* **Database:** PostgreSQL (Dockerized)
* **Frontend:** Static HTML/JS (`index.html`, `register.html`, `dashboard.html`, `admin.html`)
* **Infrastructure:** Docker, Docker Compose

## Current Status
This repository is an active work in progress.

**Implemented:**
* FastAPI backend structure (`app/main.py`, `models.py`, `schemas.py`, `lifecycle.py`)
* Database setup and Docker Compose configuration (`database/`, `docker-compose.yml`)
* Role-based frontend views for users and administrators (`frontend/`)
* Core architecture for digital custody logging and inventory analytics

**In Progress / Planned:**
* Migrating configuration and credentials to environment variables (`.env` / `.env.example`)
* Completing end-to-end frontend-backend `fetch()` integration
* Automated SMTP notifications for overdue items and dues holds
* Deployment setup and tests

## Local Setup (WIP)
```bash
git clone [https://github.com/berlliyum/lab-asset-manager.git](https://github.com/berlliyum/lab-asset-manager.git)
cd lab-asset-manager
docker compose up --build
