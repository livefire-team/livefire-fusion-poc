# Order service: Key Vault access recovery
Version 2. Owner: order-service team.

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
5. After `/health/dependencies` returns HTTP 200 and reports `"keyvault":"ok"`,
   place a test order (for example with a standard smoke test or `curl -X POST
   https://<order-app>/api/orders ...`) and verify:
   - `POST /api/orders` returns HTTP 201.
   - A confirmation number is shown.
   - Exactly one order and one payment authorization are persisted for the test.
6. Recovery is complete only when the test order succeeds. If the test order
   fails with HTTP 503 or `SecretUnavailable`, continue troubleshooting Key
   Vault access and application configuration.
