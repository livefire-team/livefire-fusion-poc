# Order service: Key Vault access recovery
Version 2. Owner: order-service team.

## When to use
Orders fail and the order service logs `SecretUnavailable`, or
`/health/dependencies` reports `"keyvault":"forbidden"`.

## Steps
1. Confirm the symptom: `curl https://<order-app>/health/dependencies`
   shows `"keyvault":"forbidden"`.
2. Verify the app identity can read secrets on the vault using either RBAC or access policies:
   - For RBAC, check role assignments:
     `az role assignment list --scope <vault-id> --assignee <app-principal-id>`
   - For access policies, check secret permissions:
     `az keyvault show --name <vault-name> --query "properties.accessPolicies"`
3. If the identity does not have `get` and `list` permissions on secrets, grant them using the approved process
   (for example Key Vault Secrets User or an access policy with secret `get,list` permissions).
4. Wait until `/health/dependencies` reports `"keyvault":"ok"`.
   Permission changes can take several minutes.
5. Send a test order: `curl -X POST https://<order-app>/api/orders ...` and confirm it returns HTTP 200 and persists an order.
   Check logs to ensure no new `SecretUnavailable` errors for the place-order path.
6. Recovery is complete only when `/health/dependencies` returns HTTP 200 and a test order succeeds.
