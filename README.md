# Tenable Cloud Security — FinOps Report

A self-contained HTML report that queries the Tenable Cloud Security GraphQL API and renders a cloud FinOps & cost optimization dashboard. Includes a lightweight Python proxy to handle CORS.

## Quick Start

```bash
python3 serve.py
```

Opens `http://localhost:8080` in your browser. Enter your TCS bearer token and click **Connect**.

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--port` | `8080` | Port to listen on |
| `--token` | _(none)_ | Pre-configure bearer token (skips auth screen) |
| `--endpoint` | `https://app.tenable.com/api/graph` | TCS GraphQL endpoint |
| `--no-browser` | `false` | Don't auto-open browser |

### Switch Tenant

Click **Switch Tenant** in the report header to enter a different token/endpoint without restarting the server.

## What It Reports

1. **Executive Summary** — account count, resource totals, top findings
2. **Cloud Resource Distribution** — AWS / Azure / GCP breakdown (cost proxy)
3. **Idle & EOL Resources** — VMs running end-of-life operating systems
4. **Right-Sizing** — overprivileged identities and overpermissive resources
5. **Quick Wins** — low-effort actions with high impact
6. **Prioritized Action Plan** — P0–P3 ranked remediation steps
7. **Caveats & Data Gaps** — what TCS can and cannot tell you about cost

## Requirements

- Python 3.7+
- A Tenable Cloud Security API bearer token
- No external Python packages needed (stdlib only)

## Architecture

```
serve.py              ← Python proxy server (stdlib, zero deps)
finops-report.html    ← Self-contained SPA (HTML/CSS/JS, no frameworks)
```

The browser sends GraphQL queries to `localhost/api/graph`. The proxy forwards them to the TCS API with the bearer token attached, bypassing CORS.

## Disclaimer

Tenable Cloud Security is a security posture platform — it does not provide billing data. Cost estimates in this report are derived from security findings (EOL instances, overprivileged identities, etc.) and should be cross-referenced with AWS Cost Explorer, Azure Cost Management, or GCP Billing.
