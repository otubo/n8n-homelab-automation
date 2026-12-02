# n8n Homelab Automation

The Raspberry Pi host `tracer` monitors power events and Bitcoin mining activity and sends events to n8n on Fedora. Both hosts run Model Context Protocol (MCP) servers that expose tools for querying the homelab.

| Directory | Contents |
|---|---|
| `tracer/mcp/` | Raspberry Pi MCP server, Deco integration, and tools for querying the Bitcoin miner |
| `tracer/scripts/` | Power and Bitcoin monitoring scripts |
| `fedora/mcp/` | Fedora MCP server and telemetry tools |
| `tracer/systemd/` and `fedora/systemd/` | Service units for each host and the Bitcoin monitor timer |

## n8n workflows

Import the JSON files below through the n8n editor. Before activating any workflow, select an SMTP credential and set the sender and recipient addresses in its email node.

### Service health

The [service monitor](workflows/tracer-service-monitor.json) checks the n8n health endpoint on Fedora. It runs on a schedule or on demand and emails an alert if the endpoint returns a status other than HTTP 200 or the request fails. Check the endpoint URL and TLS settings in the HTTP Request node before activation.

![Scheduled and manual triggers feed an HTTP health check. An unexpected status or a failed request leads to an email alert.](screenshots/tracer-service-monitor.png)

### Power events

The [power monitor](workflows/tracer-power-monitor.json) receives a POST from the Raspberry Pi and sends an email with the host, event, and timestamp. Select the header authentication credential that matches the monitoring script and set `TRACER_POWER_MONITOR_WEBHOOK_URL` to the webhook’s production URL.

![A POST webhook connects to the Send an Email node for a power alert.](screenshots/webhook-email-1.png)

### Bitcoin mining

The [Bitcoin lottery monitor](workflows/bitcoin-lottery-monitor.json) receives a block-found event and emails the reported block count, hash rate, and best share. Select the matching header authentication credential and set `BITCOIN_MONITOR_WEBHOOK_URL` to this workflow’s production webhook URL.

![A POST webhook connects to the Send an Email node for a Bitcoin mining alert.](screenshots/webhook-email-2.png)

## Host configuration

Each MCP server has its own `requirements.txt`. The service templates expect the code in `~/projects/tracer-mcp` or `~/projects/fedora-mcp`, with a Python virtual environment named `.venv` inside the corresponding directory.

To configure a service, copy its `.service.example` file to a file ending in `.service`. Replace `__HOMELAB_USER__` with the Linux account that runs the service and `__HOMELAB_HOME__` with the absolute path to that account’s home directory. Check the paths in `ExecStart` before installing the unit.

On `tracer`, each environment file below contains one `NAME=value` line. Keep the configured values on the host and restrict access to the files.

| File | Variable | Expected value |
|---|---|---|
| `/etc/homelab/bitcoin-monitor.env` | `BITCOIN_MONITOR_WEBHOOK_URL` | Full production URL of the Bitcoin webhook |
| `/etc/homelab/tracer-power-monitor.env` | `TRACER_POWER_MONITOR_WEBHOOK_URL` | Full production URL of the power webhook |
| `/etc/homelab/tracer-mcp.env` | `DECO_HOST` | Address of the Deco device |

The Deco client reads its password from `~/.config/deco-lab/password` in the service account’s home directory. The mining service reads `~/.cgminer/cgminer.conf` from the home directory specified in its template.

Documentation for deploying n8n on Fedora is pending.
