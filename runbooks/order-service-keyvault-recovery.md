# Order service: Key Vault access recovery
Version 1. Owner: order-service team.

## When to use
Orders fail and the order service logs `SecretUnavailable`, or
`/health/dependencies` reports `"keyvault":"forbidden"`.

## Steps
1. Confirm the symptom: `curl https://<order-app>/health/dependencies`
   shows `"keyvault":"forbidden"`.
2. Check the app identity's access on the vault:
   `az role assignment list --scope <vault-id> --assignee <app-principal-id>`
3. If the Key Vault Secrets User assignment is missing, restore it on the vault only:
   `az role assignment create --role "Key Vault Secrets User" --scope <vault-id>
   --assignee-object-id <app-principal-id> --assignee-principal-type ServicePrincipal`
4. Wait until `/health/dependencies` reports `"keyvault":"ok"`.
   Role changes can take several minutes.
5. Once `/health/dependencies` returns HTTP 200, verify end-to-end recovery by
   placing a test order and confirming that an order and payment_auth record are persisted.
6. If `/health/dependencies` is `"ok"` but test orders still fail with
   `SecretUnavailable`, wait at least one secret refresh window for the
   order service's cached secret state to refresh, then retry. Escalate to
   the order-service team if the problem persists after the refresh window.
