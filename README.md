# Advanced FastAPI Project

A production-oriented FastAPI backend application demonstrating authentication, authorization, customer management, audit logging, caching, asynchronous processing, webhook handling, performance testing, and Docker deployment.

## Features

- OTP-based authentication
- JWT authentication
- Token revocation and blacklist management
- User session management
- Role-based access control
- Permission-based authorization
- Company-level data isolation
- Customer CRUD operations
- Customer duplicate detection
- CSV customer import
- Audit logging
- In-memory caching
- Celery background task processing
- Redis integration
- Webhook processing
- Retry handling
- Request ID tracking
- Health monitoring
- API performance testing with Locust
- Docker and Docker Compose deployment
- Swagger/OpenAPI documentation

## Technology Stack

- Python
- FastAPI
- SQLAlchemy
- Pydantic
- JWT / PyJWT
- SQLite
- Celery
- Redis
- Cachetools
- APScheduler
- Locust
- Docker
- Docker Compose
- Uvicorn
- Swagger / OpenAPI

## Project Structure

```text
Advanced_FastAPI_Project/
│
├── app/
│   ├── api/
│   │   └── v1/
│   ├── auth/
│   ├── core/
│   ├── db/
│   ├── jobs/
│   ├── models/
│   ├── schemas/
│   ├── tasks/
│   └── main.py
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── locustfile.py
├── .dockerignore
├── .gitignore
└── README.md