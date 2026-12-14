locals {
  budget_notifications = var.budget_notification_email == null ? [] : [
    {
      notification_type = "ACTUAL"
      threshold         = var.budget_actual_alert_threshold
    },
    {
      notification_type = "FORECASTED"
      threshold         = var.budget_forecast_alert_threshold
    },
  ]
}

resource "aws_budgets_budget" "monthly_cost" {
  name         = "${var.project_name}-monthly-cost"
  budget_type  = "COST"
  limit_amount = tostring(var.monthly_budget_limit)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  dynamic "notification" {
    for_each = local.budget_notifications

    content {
      comparison_operator        = "GREATER_THAN"
      notification_type          = notification.value.notification_type
      threshold                  = notification.value.threshold
      threshold_type             = "PERCENTAGE"
      subscriber_email_addresses = [var.budget_notification_email]
    }
  }
}
