# HealthGuard AI — n8n Workflow Integration

## Overview
HealthGuard AI integrates with n8n for automated health workflow triggering.

## Setup

1. Install n8n: `npm install -g n8n` or use n8n Cloud
2. Start n8n: `n8n start` (default: http://localhost:5678)
3. Create a webhook trigger in n8n
4. Copy the webhook URL into `.env` as `N8N_WEBHOOK_URL`

## Available Workflow Events

| Event Type | Priority | Description |
|---|---|---|
| `critical_alert` | critical | Emergency notification (score < 40, critical HR, missed medication) |
| `health_report` | low | Weekly health summary email |
| `medication_reminder` | high | Daily medication reminder push notification |
| `doctor_alert` | medium | Health summary to connected healthcare provider |
| `goal_achievement` | low | Achievement milestone notification |

## Webhook Payload Format

When triggered, HealthGuard AI sends a POST request to your n8n webhook:

```json
{
  "event_type": "critical_alert",
  "priority": "critical",
  "health_score": 38.5,
  "message": "Critical health alert: Health score dropped below threshold",
  "metrics": {
    "sleep_hours": 4.5,
    "heart_rate_resting": 95,
    "steps": 2100,
    "water_ml": 800,
    "medication_taken": false,
    "health_score": 38.5
  },
  "timestamp": "2025-01-15T14:32:00.000Z",
  "source": "healthguard-ai"
}
```

## Example n8n Workflows

### 1. Email Alert Workflow
- Trigger: Webhook (receives HealthGuard payload)
- Filter: `event_type == "critical_alert"` OR `health_score < 50`
- Action: Send Email via Gmail/Outlook node
- Action: Send SMS via Twilio node

### 2. Slack Notification Workflow
- Trigger: Webhook
- Filter: `priority in ["critical", "high"]`
- Action: Post to Slack channel

### 3. Google Sheets Logging
- Trigger: Webhook (any event)
- Action: Append row to Google Sheets (daily health log)

### 4. Smart Reminder Workflow
- Trigger: Schedule (daily at 8am) + Webhook
- HTTP Request: GET http://localhost:8000/api/health-data?limit=1
- Filter: If medication_taken == false
- Action: Push notification via Pushover/Pushbullet

## Demo Mode
When `N8N_WEBHOOK_URL` is not set, the system runs in demo mode — 
each trigger simulates the automation and logs the result without 
actually calling any external service.
