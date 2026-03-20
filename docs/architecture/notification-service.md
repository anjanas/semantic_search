# Notification Service Architecture

## Overview

The notification microservice handles multi-channel notifications: email (SendGrid), SMS (Twilio), and push (FCM).

## Architecture

### API

- `POST /api/v1/notify` - Send notification to a single recipient
- `GET /health` - Health check endpoint

### Channels

| Channel | Provider | Use Case |
|---------|----------|----------|
| Email | SendGrid | Welcome, OTP, order updates |
| SMS | Twilio | OTP verification, alerts |
| Push | FCM | Mobile app notifications |

### Infrastructure

- Runs on port 8080
- Connects to Redis for rate limiting and dead letter queue
- Rate limits: 100/email, 50/SMS per user per hour

### Error Handling

- Retries: 3 attempts with exponential backoff
- Dead letter queue for failed notifications
- FCM connection timeout: 5000ms
