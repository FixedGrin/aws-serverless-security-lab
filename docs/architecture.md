# Architecture and security rationale

```text
AWS IAM authenticated client (SigV4)
               |
       API Gateway HTTP API
      AWS_IAM authentication
               |
         Python Lambda
          /        \
 DynamoDB table    CloudWatch Logs
 (on-demand, PITR) (14-day retention)
```

## Initial controls

- IAM authorisation on every route, including health. An IAM principal also needs `execute-api:Invoke` permissions for the API ARN.
- Lambda execution role permits only GetItem/PutItem for the specific DynamoDB table and log writes to the specific Lambda log group.
- API stage has basic throttling. DynamoDB PITR helps recover accidental deletion (additional cost).
- No long-lived credentials, secrets or AWS access in CI.

## Threats and next milestones

| Threat | Current control | Verification status / next step |
|---|---|---|
| Unauthenticated client | AWS_IAM on API routes | Completed: unsigned request returned 403 |
| Excessive IAM access | Narrow Lambda actions/resources | Test Deny and least privilege |
| Unexpected cost | Monthly account-wide AWS Budget (USD 10 default; email alerts opt-in), throttling, manual deployment | Configure an alert recipient; review budget notifications and tear down lab resources |
| Data loss | DynamoDB PITR | Restoration drill |
| Supply chain issues | Python unit tests and Terraform misconfiguration scanning | Add dependency scanning |
| Undetected abuse | Lambda logging | Add alarms, metrics and dashboards |

## Constraints

Initial infrastructure deployed and unauthenticated API access tested. The application is not production-ready; authenticated functionality, monitoring and recovery procedures remain to be verified. Real AWS usage may incur charges. Initial Terraform backend is local for learning; never commit state. Add secure remote backend and state locking before team/CI deployments. Do not store work/customer data.
