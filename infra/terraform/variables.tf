variable "aws_region" {
  type    = string
  default = "ap-southeast-2"
}

variable "project_name" {
  type    = string
  default = "serverless-security-lab"
}

variable "monthly_budget_limit" {
  description = "Account-wide monthly AWS cost budget in USD."
  type        = number
  default     = 10

  validation {
    condition     = var.monthly_budget_limit > 0
    error_message = "monthly_budget_limit must be greater than zero."
  }
}

variable "budget_notification_email" {
  description = "Optional email recipient for actual and forecasted budget alerts."
  type        = string
  default     = null
  nullable    = true

  validation {
    condition = var.budget_notification_email == null || (
      length(trimspace(var.budget_notification_email)) > 0 &&
      can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", var.budget_notification_email))
    )
    error_message = "budget_notification_email must be a valid email address or null."
  }
}

variable "budget_actual_alert_threshold" {
  description = "Actual monthly cost alert threshold as a percentage of the budget."
  type        = number
  default     = 80

  validation {
    condition     = var.budget_actual_alert_threshold > 0 && var.budget_actual_alert_threshold <= 100
    error_message = "budget_actual_alert_threshold must be greater than zero and at most 100."
  }
}

variable "budget_forecast_alert_threshold" {
  description = "Forecasted monthly cost alert threshold as a percentage of the budget."
  type        = number
  default     = 100

  validation {
    condition     = var.budget_forecast_alert_threshold > 0 && var.budget_forecast_alert_threshold <= 100
    error_message = "budget_forecast_alert_threshold must be greater than zero and at most 100."
  }
}
