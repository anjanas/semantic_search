# Payment Service Architecture

## Overview

The payment service is responsible for processing checkout transactions and integrating with the payment gateway.

## Key Components

### Transaction Flow

1. Receive payment request from Order Service
2. Validate request and check inventory
3. Execute loyalty points balance query (fetches from `loyalty_points` table)
4. Submit to payment gateway
5. Update order status and commit transaction

### Database Layer

- Uses HikariCP connection pool (default: 20 connections)
- Each transaction holds a connection for the duration of the workflow
- **Critical**: The loyalty points query was added in v2.4.1 and performs a full table scan without index on `loyalty_points(user_id)`

### Dependencies

- Payment Gateway API (external)
- PostgreSQL (orders, loyalty_points tables)
- Redis (idempotency keys)

## Performance Considerations

- Target latency: < 200ms per transaction
- Connection hold time directly impacts pool utilization
- Under load (120+ TPS), pool exhaustion causes 503 errors
