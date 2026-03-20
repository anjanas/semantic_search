# System Architecture Overview

## High-Level Architecture

The ecommerce platform consists of several microservices communicating over REST APIs and message queues.

### Core Services

- **API Gateway**: Routes requests to backend services, handles authentication
- **Payment Service**: Processes payments, integrates with payment gateway, manages transaction state
- **Order Service**: Handles order creation, fulfillment, and status tracking
- **Notification Service**: Sends emails, SMS, and push notifications via SendGrid, Twilio, FCM

### Data Layer

- **PostgreSQL**: Primary database for orders, users, and transactional data
- **Redis**: Caching, session storage, and message broker
- **Connection pooling**: Each service maintains a pool of database connections (default: 20 per service)

### Deployment

- Kubernetes for orchestration
- CI/CD via GitHub Actions
- Staging and production environments
