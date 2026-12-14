# Deployment and Security Testing Log

## Deployment 001 — Initial AWS Environment
**Date:** 6 November 2026
**Region:** ap-southeast-2 (Sydney)
**Provisioning:** Terraform v1.17.0
**AWS Provider:** v6.72.0
**Environment:** Personal AWS security lab

### Objective
Deploy the initial serverless API infrastructure using Terraform and verify that its exposed API routes reject unauthenticated requests.

### Deployment
Terraform execution plan:

`Plan: 12 to add, 0 to change, 0 to destroy.`

Resources deployed include API Gateway, Lambda, DynamoDB and supporting IAM and CloudWatch resources.

### Security Test 001 — Unauthenticated API Access
**Method:** HTTP GET request without AWS credentials or SigV4 signing.

**Endpoint:** `/health`

**Expected:** HTTP 403 Forbidden

**Observed:**

```
HTTP/1.1 403 Forbidden
Content-Type: application/json

{"message":"Forbidden"}
```
**Result:** PASS

**Interpretation:** The API Gateway endpoint rejected the unsigned request, consistent with the configured AWS IAM authorisation requirement.

**Limitation:** This test alone does not prove that legitimate IAM-authorised requests succeed or that every route has been correctly protected.

### Lessons Learned

- Terraform uses the AWS provider credential chain to authenticate to AWS.
- Explicitly selecting `AWS_PROFILE=security-lab` resolved an initial authentication error.
- Terraform plans can be reviewed before infrastructure is created.
- Security controls should be verified using negative and positive tests rather than relying solely on configuration inspection.

### Next Actions

- Perform a SigV4-signed request using an authorised IAM identity.
- Verify create/read operations against DynamoDB.
- Review CloudWatch application logs.
- Examine IAM policy scope and API Gateway routes.
- Document cost controls and environment teardown.

## TODO — Run the live API smoke test

The opt-in smoke test has unit coverage but has **not** yet been run against AWS. Pick up here next time:

1. Confirm the Terraform deployment is active and obtain the API endpoint:

   ```powershell
   terraform -chdir=infra/terraform output -raw api_base_url
   ```

2. Ensure the selected AWS profile has `execute-api:Invoke` permission for the API's three routes, and that the Lambda role can access the DynamoDB table.
3. From the repository root, run:

   ```powershell
   python scripts\api_smoke_test.py `
     --endpoint (terraform -chdir=infra/terraform output -raw api_base_url) `
     --region ap-southeast-2 `
     --profile security-lab
   ```

4. Confirm unsigned requests return HTTP 403 and signed health/create/read requests pass. The test creates one DynamoDB item and does not delete it.
5. Append the run date, outcome, and any failures here. Do not record credentials or signed request headers.
