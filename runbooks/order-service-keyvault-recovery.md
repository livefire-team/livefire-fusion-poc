# Order service: Key Vault access recovery
Version 2. Owner: order-service team.

## When to use
Orders fail and the order service logs `SecretUnavailable`, or
`/health/dependencies` reports `"keyvault":"forbidden"` or `"keyvault":"error"`.

## Steps
1. Confirm the symptom: `curl https://<order-app>/health/dependencies`.
   * If `"keyvault":"forbidden"` or `"keyvault":"error"`, the order path cannot
     read its database password.
   * If `"keyvault":"ok"`, continue to step 4 to confirm that orders succeed.
2. Check the app identity's access on the vault:
   `az role assignment list --scope <vault-id> --assignee <app-principal-id>`
3. If the required secret-get permissions are missing, restore them on the vault:
   for example with a Key Vault access policy or "Key Vault Secrets User" role
   scoped only to the vault.
4. Wait until `/health/dependencies` reports `"keyvault":"ok"`.
   Permission changes can take several minutes to propagate.
5. Verify the order path can read its secret by placing a test order:
   `curl -X POST https://<order-app>/api/orders ...` should return HTTP 201 and
   persist one order and one payment_auth.
6. If `/health/dependencies` reports `"keyvault":"ok"` but POST `/api/orders`
   continues to fail with `SecretUnavailable` for more than a few retry attempts,
   treat the service as unhealthy and escalate to the order-service team.

## Notes
* The SecretProvider in the order service now retries secret reads after temporary
  authentication failures; a process restart should not be required once Key Vault
  access is restored.
* Do not declare recovery complete based only on `/health/dependencies`; always
  confirm that orders can be placed successfully.
