# Order Service Production Runbook

Document ID: RUNBOOK-ORDER-001
Service: order-service
Owner: Orders Platform Team
Environment: production
Version: 1.4
Classification: Internal
Last Updated: 2026-11-16

## Purpose

This runbook provides operational guidance for incidents
affecting the order-service.

## Database Timeout

### Symptoms

Common symptoms include:

- Order creation requests timing out.
- HTTP 500 responses from order APIs.
- Slow database queries.
- Increased database latency.

### Investigation

Engineers should:

1. Check order-service health metrics.
2. Review recent application logs.
3. Check database query latency.
4. Review database connection availability.
5. Check recent deployments.

## Order Processing Failure

If customers cannot create orders:

- Notify the orders on-call team.
- Monitor order failure rate.
- Check downstream inventory dependencies.
- Verify order database availability.