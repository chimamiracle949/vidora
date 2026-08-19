// Vidora infrastructure -- containerised stack on Azure.
//   GitHub Container Registry  ->  Container Apps (autoscaling)  ->  Postgres Flexible + Blob + AI Vision
// Deploy:  az deployment group create -g vidora-rg -f infra/main.bicep -p @infra/main.parameters.json

@description('Base name; resource names derive from this.')
param appName string = 'vidora'

@description('Location for all resources.')
param location string = resourceGroup().location

@description('PostgreSQL administrator login.')
param pgAdmin string = 'vidoraadmin'

@secure()
@description('PostgreSQL administrator password.')
param pgPassword string

@secure()
@description('Flask session secret.')
param flaskSecret string

@description('Container image to run. Public, so no pull credentials are needed.')
param containerImage string = 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'

var suffix = uniqueString(resourceGroup().id)
var storageName = toLower('${appName}st${suffix}')
var pgName = toLower('${appName}-pg-${suffix}')
var visionName = '${appName}-vision-${suffix}'
var envName = '${appName}-env'
var appNameFull = '${appName}-web'

// ---------------- Storage (Blob for media) ----------------
resource storage 'Microsoft.Storage/storageAccounts@2023-01-01' = {
  name: storageName
  location: location
  sku: { name: 'Standard_LRS' }
  kind: 'StorageV2'
  properties: { allowBlobPublicAccess: true, minimumTlsVersion: 'TLS1_2' }
}
resource blobSvc 'Microsoft.Storage/storageAccounts/blobServices@2023-01-01' = {
  parent: storage
  name: 'default'
}
resource mediaContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-01-01' = {
  parent: blobSvc
  name: 'media'
  properties: { publicAccess: 'Blob' }
}

// ---------------- PostgreSQL Flexible Server ----------------
resource pg 'Microsoft.DBforPostgreSQL/flexibleServers@2023-06-01-preview' = {
  name: pgName
  location: location
  sku: { name: 'Standard_B1ms', tier: 'Burstable' }
  properties: {
    version: '16'
    administratorLogin: pgAdmin
    administratorLoginPassword: pgPassword
    storage: { storageSizeGB: 32 }
    backup: { backupRetentionDays: 7 }
    highAvailability: { mode: 'Disabled' }
  }
}
resource pgDb 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2023-06-01-preview' = {
  parent: pg
  name: 'vidora'
}
resource pgFirewall 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2023-06-01-preview' = {
  parent: pg
  name: 'allow-azure-services'
  properties: { startIpAddress: '0.0.0.0', endIpAddress: '0.0.0.0' }
}

// ---------------- Azure AI Vision (Computer Vision) ----------------
resource vision 'Microsoft.CognitiveServices/accounts@2023-05-01' = {
  name: visionName
  location: location
  kind: 'ComputerVision'
  sku: { name: 'F0' }              // free tier
  properties: { customSubDomainName: visionName }
}

// ---------------- Container Apps environment ----------------
resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: '${appName}-logs'
  location: location
  properties: { sku: { name: 'PerGB2018' }, retentionInDays: 30 }
}
resource env 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: envName
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logs.properties.customerId
        sharedKey: logs.listKeys().primarySharedKey
      }
    }
  }
}

// ---------------- Container App (Vidora) ----------------
var pgConn = 'postgresql+psycopg2://${pgAdmin}:${pgPassword}@${pg.properties.fullyQualifiedDomainName}:5432/vidora?sslmode=require'
var storageConn = 'DefaultEndpointsProtocol=https;AccountName=${storage.name};AccountKey=${storage.listKeys().keys[0].value};EndpointSuffix=${environment().suffixes.storage}'

resource web 'Microsoft.App/containerApps@2024-03-01' = {
  name: appNameFull
  location: location
  properties: {
    managedEnvironmentId: env.id
    configuration: {
      ingress: { external: true, targetPort: 8000, transport: 'auto' }
      secrets: [
        { name: 'db-url', value: pgConn }
        { name: 'storage-conn', value: storageConn }
        { name: 'vision-key', value: vision.listKeys().key1 }
        { name: 'flask-secret', value: flaskSecret }
      ]
    }
    template: {
      containers: [
        {
          name: 'web'
          image: containerImage
          resources: { cpu: json('0.25'), memory: '0.5Gi' }
          env: [
            { name: 'SECRET_KEY', secretRef: 'flask-secret' }
            { name: 'DATABASE_URL', secretRef: 'db-url' }
            { name: 'STORAGE_CONNECTION_STRING', secretRef: 'storage-conn' }
            { name: 'VIDEO_CONTAINER', value: 'media' }
            { name: 'VISION_ENDPOINT', value: vision.properties.endpoint }
            { name: 'VISION_KEY', secretRef: 'vision-key' }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 6
        rules: [
          { name: 'http-scale', http: { metadata: { concurrentRequests: '40' } } }
        ]
      }
    }
  }
}

output containerAppName string = web.name
output appUrl string = 'https://${web.properties.configuration.ingress.fqdn}'
output postgresHost string = pg.properties.fullyQualifiedDomainName
output storageAccount string = storage.name
output visionEndpoint string = vision.properties.endpoint
