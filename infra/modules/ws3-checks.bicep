// WS3's security checks T-03 and T-04 as a Container Apps Job (no ingress), one execution per check run, so the
// Control Center's Run a drill tab can start them without holding the agents' MCP keys itself. Each run calls ca-mcp
// with the Planner's and the Engineer's keys and must be refused; the MCP server records the denials in the drill's
// event log (src/mcp-server/checks/ws3_acceptance.py, from the MCP server image).
// Its identity reads only those two secrets and the evidence container (to confirm the denials landed).

param location string

@description('Resource ID of the control Container Apps environment (WS2)')
param environmentId string

@description('An MCP server image that contains checks/: <registry>/mcp-server:sha-<40 hex>')
param image string

@description('The private registry and its pull identity (WS2 control.bicep, id-lf-acrpull)')
param registryServer string
param pullIdentityId string

@description('Control Key Vault holding mcp-planner-key and mcp-engineer-key')
param keyVaultName string

param evidenceAccountName string
param evidenceContainer string = 'evidence'

@description('https://<account>.blob.core.windows.net/evidence, from control.bicep')
param evidenceBlobUrl string

@description('The MCP server URL (mcp.bicep output mcpUrl)')
param mcpUrl string

var roles = {
  blobReader: '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1'
  kvSecretsUser: '4633458b-17de-408a-b874-0445c86b69e6'
}
var vaultUri = 'https://${keyVaultName}${environment().suffixes.keyvaultDns}'
var secretNames = ['mcp-planner-key', 'mcp-engineer-key']

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-lf-ws3-checks'
  location: location
}

resource kv 'Microsoft.KeyVault/vaults@2023-07-01' existing = {
  name: keyVaultName
}

resource keys 'Microsoft.KeyVault/vaults/secrets@2023-07-01' existing = [for s in secretNames: {
  parent: kv
  name: s
}]

resource evidenceAccount 'Microsoft.Storage/storageAccounts@2023-05-01' existing = {
  name: evidenceAccountName
}

resource evidenceBlobs 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' existing = {
  parent: evidenceAccount
  name: 'default'
}

resource evidence 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' existing = {
  parent: evidenceBlobs
  name: evidenceContainer
}

// Secret-level scope: these two secrets and no others in the vault
resource keyAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = [for (s, i) in secretNames: {
  name: guid(keys[i].id, identity.id, roles.kvSecretsUser)
  scope: keys[i]
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.kvSecretsUser)
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}]

resource evidenceAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(evidence.id, identity.id, roles.blobReader)
  scope: evidence
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.blobReader)
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource job 'Microsoft.App/jobs@2024-03-01' = {
  name: 'job-ws3-checks'
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: { '${identity.id}': {}, '${pullIdentityId}': {} }
  }
  properties: {
    environmentId: environmentId
    configuration: {
      registries: [{ server: registryServer, identity: pullIdentityId }]
      triggerType: 'Manual'
      replicaTimeout: 600 // the checks take seconds; each waits at most 30 s for its event
      replicaRetryLimit: 0 // a failed check is a finding, not something to retry
      manualTriggerConfig: { parallelism: 1, replicaCompletionCount: 1 }
      secrets: [
        { name: 'planner-key', keyVaultUrl: '${vaultUri}/secrets/mcp-planner-key', identity: identity.id }
        { name: 'engineer-key', keyVaultUrl: '${vaultUri}/secrets/mcp-engineer-key', identity: identity.id }
      ]
    }
    template: {
      containers: [
        {
          name: 'ws3-checks'
          image: image
          command: ['python', 'checks/ws3_acceptance.py']
          resources: { cpu: json('0.25'), memory: '0.5Gi' }
          env: [
            { name: 'AZURE_CLIENT_ID', value: identity.properties.clientId }
            { name: 'EVENT_SOURCE', value: 'blob:${evidenceBlobUrl}' }
            { name: 'MCP_URL', value: mcpUrl }
            { name: 'PLANNER_KEY', secretRef: 'planner-key' }
            { name: 'ENGINEER_KEY', secretRef: 'engineer-key' }
            { name: 'DRILL_ID', value: 'unset' } // replaced by each start (the Control Center), with CHECKS
            { name: 'CHECKS', value: 't03 t04' }
          ]
        }
      ]
    }
  }
  dependsOn: [keyAccess, evidenceAccess]
}

output jobName string = job.name
output jobId string = job.id
