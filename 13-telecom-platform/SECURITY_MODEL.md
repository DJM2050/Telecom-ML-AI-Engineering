# Project 13 — API Security Controls

## Authentication configuration

The API reads \`TELECOM_API_KEYS\` at request time using comma-separated \`token:role\` entries. Supported roles are \`viewer\`, \`analyst\`, and \`admin\`.

The entire credential set is rejected when any entry is malformed, has an unsupported role, contains whitespace in the token, exceeds 256 characters, or duplicates another token. Rejection fails closed with HTTP 503. Invalid credentials return HTTP 401; authenticated roles without permission return HTTP 403.

Use unique high-entropy credentials from a managed secret store. The environment-variable format is a demonstration mechanism, not an enterprise identity provider. Rotate and revoke keys through the deployment secret-management process.

## Request correlation

A caller-supplied \`X-Request-ID\` is accepted only when it matches \`[A-Za-z0-9._-]{1,64}\`. Invalid or oversized values are replaced with a server-generated UUID. The value is returned in the response and included in structured access logs. Query strings, bearer tokens, and request bodies are not included in those logs.

## CSV formula injection

Every exported string cell passes through a sanitizer. It checks for formula prefixes after stripping leading spaces, tabs, carriage returns, line feeds, byte-order marks, and null characters. Formula-like values beginning with \`=\`, \`+\`, \`-\`, or \`@\` are prefixed with a single quote before CSV serialization. Numeric values remain numeric.

This mitigates common spreadsheet formula injection patterns; it is not a guarantee across every spreadsheet client or import configuration. Treat exported files as untrusted data and retain normal endpoint authorization.

## Remaining production controls

- TLS termination and secure headers at an API gateway.
- Managed secrets, rotation, and revocation.
- Rate limiting, request-size limits, and abuse monitoring.
- Enterprise identity federation and short-lived scoped tokens.
- Centralized immutable audit storage and alerting.
- Dependency scanning, container image scanning, and signed build artifacts.
- Data minimization, retention policy, and source-specific authorization.

The `/api/v1/ran/advisories` and site-readiness forecast overlay expose Project 15's synthetic Ridge forecasts and holdout metrics. They are advisory only, carry `approval_required=true` and `forecast_execution_enabled=false`, and do not invoke the Project 09 approval state machine or any network action.\n\nProject 17 human-observation reports are validated against a strict schema before aggregation. The API exposes only site-level counts, workflow status, source classification and SHA-256 evidence digests; reviewer notes and photo references are not included in the summary response. Inspection records always remain `human_review_required` and `inspection_execution_enabled=false`. A high/critical observation count is a triage signal, not a structural or safety determination. The checked-in feed is explicitly synthetic; operator feeds must be authorized and sanitized.\n\nThe application remains read-only and has no live OSS/NMS/RIC or equipment-control adapter.
