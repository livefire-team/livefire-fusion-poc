// WS5: lets the Control Center's identity start drills on one Container Apps job (the Run a drill tab). Called once
// for job-drill-runner (control resource group) and once for caj-loadgen (twin resource group) by infra/main.bicep,
// with its custom role: read the job, list its runs, start, stop. Not Container Apps Jobs Operator: that role also
// lists the job's secrets and opens a shell in it, and the Control Center faces the internet.

@description('Name of the Container Apps job in this resource group')
param jobName string

@description('Resource ID of the custom role (infra/main.bicep drillStarterRole)')
param roleDefinitionId string

@description('Principal ID of id-lf-control-center')
param principalId string

resource job 'Microsoft.App/jobs@2024-03-01' existing = {
  name: jobName
}

resource startDrills 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(job.id, principalId, roleDefinitionId)
  scope: job
  properties: {
    principalId: principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: roleDefinitionId
  }
}
