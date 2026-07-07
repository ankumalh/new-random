---
service: cm
title: Cloud Manager API
version: 1.0.0
base_path: 
---

# Cloud Manager API

This API allows access to Cloud Manager programs, pipelines, and environments by an authorized technical account created through the Adobe I/O Console. The base url for this API is https://cloudmanager.adobe.io, e.g. to get the list of programs for an organization, you would make a GET request to https://cloudmanager.adobe.io/api/programs (with the correct set of headers as described below). This swagger file can be downloaded from https://raw.githubusercontent.com/AdobeDocs/cloudmanager-api-docs/main/swagger-specs/api.yaml.

## Base Path

``

## Usage

All endpoints in this service use `service="cm"` with full paths from gateway root:

```
api_request(
    service="cm",
    path="/...",
    method="GET",
)
```

## Tags

| Tag | Description |
|-----|-------------|
| Programs |  |
| Repositories |  |
| Branches |  |
| Pipelines |  |
| Pipeline Execution |  |
| Execution Artifacts |  |
| Environments |  |
| Region Deployments |  |
| Variables |  |
| Rapid Development Environments |  |
| Environment Restore From Backup |  |
| IP Allowlist |  |
| IP Allowlist Binding |  |
| Domain |  |
| Domain Mappings - CDN Configurations |  |
| SSL Certificates |  |
| EDS Sites |  |
| Tenants |  |
| Regions |  |
| Network infrastructure |  |
| Environment Advanced Networking Configuration |  |
| ContentSets |  |

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| GET | `api/programs` | [Lists Programs](./getprograms.md) |
| GET | `api/program/{programId}` | [Get Program](./getprogram.md) |
| DELETE | `api/program/{programId}` | [Delete Program](./deleteprogram.md) |
| GET | `api/program/{programId}/repositories` | [Lists Repositories](./getrepositories.md) |
| GET | `api/program/{programId}/repository/{repositoryId}` | [Get Repository](./getrepository.md) |
| GET | `api/program/{programId}/repository/{repositoryId}/branches` | [List Branches](./getbranches.md) |
| GET | `api/program/{programId}/pipelines` | [List Pipelines](./getpipelines.md) |
| POST | `api/program/{programId}/pipelines` | [Create Pipeline](./createpipeline.md) ⚠ undocumented |
| GET | `api/program/{programId}/pipeline/{pipelineId}` | [Get Pipeline](./getpipeline.md) |
| DELETE | `api/program/{programId}/pipeline/{pipelineId}` | [Delete a Pipeline](./deletepipeline.md) |
| PATCH | `api/program/{programId}/pipeline/{pipelineId}` | [Patches Pipeline](./patchpipeline.md) |
| DELETE | `api/program/{programId}/pipeline/{pipelineId}/cache` | [Invalidate Cache](./invalidatecache.md) |
| GET | `api/program/{programId}/pipeline/{pipelineId}/execution` | [Get current pipeline execution](./getcurrentexecution.md) |
| PUT | `api/program/{programId}/pipeline/{pipelineId}/execution` | [Start the pipeline](./startpipeline.md) |
| GET | `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}` | [Get pipeline execution](./getexecution.md) |
| GET | `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}` | [Get step state](./stepstate.md) |
| PUT | `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/advance` | [Advance](./advancepipelineexecution.md) |
| PUT | `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/cancel` | [Cancel](./cancelpipelineexecutionstep.md) |
| GET | `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/logs` | [Get logs](./getsteplogs.md) |
| GET | `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/artifacts` | [ListArtifacts](./liststepartifacts.md) |
| GET | `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/artifact/{artifactId}` | [GetArtifact](./getstepartifact.md) |
| GET | `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/phase/{phaseId}/step/{stepId}/metrics` | [Get step metrics](./stepmetric.md) |
| GET | `api/program/{programId}/pipeline/{pipelineId}/executions` | [List Executions](./getexecutions.md) |
| GET | `api/program/{programId}/pipeline/{pipelineId}/execution/{executionId}/failures` | [Get pipeline execution failures](./getexecutionfailures.md) ⚠ undocumented |
| GET | `api/program/{programId}/environments` | [List Environments](./getenvironments.md) |
| POST | `api/program/{programId}/environments` | [Create or clone Environment](./createenvironment.md) |
| GET | `api/program/{programId}/environment/{environmentId}` | [Get Environment](./getenvironment.md) |
| DELETE | `api/program/{programId}/environment/{environmentId}` | [DeleteEnvironment](./deleteenvironment.md) |
| GET | `api/program/{programId}/environment/{environmentId}/regionDeployments/{regionDeploymentId}` | [Get Region Deployment](./getregiondeployment.md) |
| GET | `api/program/{programId}/environment/{environmentId}/regionDeployments` | [Get Region Deployments](./getregiondeployments.md) |
| POST | `api/program/{programId}/environment/{environmentId}/regionDeployments` | [Create Region Deployment](./createregiondeployment.md) |
| PATCH | `api/program/{programId}/environment/{environmentId}/regionDeployments` | [Patch Region Deployment](./patchregiondeployment.md) |
| GET | `api/program/{programId}/environment/{environmentId}/logs` | [Get Environment Logs](./getenvironmentlogs.md) |
| GET | `api/program/{programId}/environment/{environmentId}/logs/download` | [Download Logs](./downloadlogs.md) |
| GET | `api/program/{programId}/environment/{environmentId}/variables` | [List User Environment Variables](./getenvironmentvariables.md) |
| PATCH | `api/program/{programId}/environment/{environmentId}/variables` | [Patch User Environment Variables](./patchenvironmentvariables.md) |
| PUT | `api/program/{programId}/environment/{environmentId}/reset` | [Reset Rapid Development Environment](./resetrde.md) |
| GET | `api/program/{programId}/environment/{environmentId}/restorePoints` | [Get Restore Points](./getrestorepoints.md) |
| GET | `api/program/{programId}/environment/{environmentId}/restoreExecution/{restoreId}` | [Get Restore Execution](./getrestoreexecution.md) |
| GET | `api/program/{programId}/environment/{environmentId}/restoreExecution/{restoreId}/logs` | [Get Restore Execution Logs](./getrestoreexecutionlogs.md) |
| GET | `api/program/{programId}/environment/{environmentId}/restoreExecutions` | [Lists Restore Executions](./getrestoreexecutions.md) |
| PUT | `api/program/{programId}/environment/{environmentId}/restoreExecution` | [Start a Restore Execution](./restoreexecution.md) |
| GET | `api/program/{programId}/pipeline/{pipelineId}/variables` | [List User Pipeline Variables](./getpipelinevariables.md) |
| PATCH | `api/program/{programId}/pipeline/{pipelineId}/variables` | [Patch User Pipeline Variables](./patchpipelinevariables.md) |
| GET | `api/program/{programId}/ipAllowlist/{ipAllowlistId}` | [Get IP Allowlist](./getipallowlist.md) |
| PUT | `api/program/{programId}/ipAllowlist/{ipAllowlistId}` | [Update IP Allowlist](./updateipallowlist.md) |
| DELETE | `api/program/{programId}/ipAllowlist/{ipAllowlistId}` | [Delete IP Allowlist](./deleteipallowlist.md) |
| GET | `api/program/{programId}/ipAllowlist/{ipAllowlistId}/binding/{ipAllowlistBindingId}` | [Get IP Allowlist binding](./getipallowlistbinding.md) |
| DELETE | `api/program/{programId}/ipAllowlist/{ipAllowlistId}/binding/{ipAllowlistBindingId}` | [Delete IP Allowlist binding](./deleteipallowlistbinding.md) |
| GET | `api/program/{programId}/ipAllowlist/{ipAllowlistId}/bindings` | [Lists IP Allowlist bindings](./getipallowlistbindings.md) |
| POST | `api/program/{programId}/ipAllowlist/{ipAllowlistId}/bindings` | [Creates an IP Allowlist binding](./createipallowlistbinding.md) |
| GET | `api/program/{programId}/ipAllowlists` | [Lists IP Allowlists](./getprogramipallowlists.md) |
| POST | `api/program/{programId}/ipAllowlists` | [Creates an IP Allowlist](./createipallowlist.md) |
| GET | `api/program/{programId}/domains` | [Get list of domains](./getdomain.md) |
| POST | `api/program/{programId}/domains` | [Create domain](./createdomain.md) |
| GET | `api/program/{programId}/domain/{domain-id}` | [Get domain](./getdomain.md) |
| PUT | `api/program/{programId}/domain/{domain-id}` | [Update domain](./modifydomain.md) |
| DELETE | `api/program/{programId}/domain/{domain-id}` | [Delete domain](./deletedomain.md) |
| PUT | `api/program/{programId}/domain/{domain-id}/validate` | [Check validation](./domainvalidationtoken.md) |
| POST | `api/program/{programId}/domain/{domain-id}/validation` | [Creates validation token](./domainvalidationtoken.md) |
| GET | `api/program/{programId}/domain-mapping/{domainMappingId}` | [Get domain mapping](./getdomainmappingbyid.md) |
| PUT | `api/program/{programId}/domain-mapping/{domainMappingId}` | [Update domain mapping](./updatedomainmapping.md) |
| DELETE | `api/program/{programId}/domain-mapping/{domainMappingId}` | [Delete domain mapping](./deletedomainmapping.md) |
| PUT | `api/program/{programId}/domain-mapping/{domainMappingId}/verify` | [Check if customer made the required DNS changes](./validatehelixdomain.md) |
| GET | `api/program/{programId}/domain-mappings` | [List of domain mappings](./getalldomainmappingsbyprogramid.md) |
| POST | `api/program/{programId}/domain-mappings` | [Create domain mapping](./createdomainmapping.md) |
| GET | `api/program/{programId}/environment/{environmentId}/domain-mappings` | [List of domain mappings by environment](./getalldomainmappingsbyprogramidandenvironmentid.md) |
| GET | `api/program/{programId}/site/{siteId}/domain-mappings` | [List of domain mappings by EDS site](./getalldomainmappingsbyprogramidandsiteid.md) |
| GET | `api/program/{programId}/certificate/{certificateId}` | [Get certificate](./getcertificatebyidandprogramid.md) |
| PUT | `api/program/{programId}/certificate/{certificateId}` | [Update certificate](./updatecertificate.md) |
| DELETE | `api/program/{programId}/certificate/{certificateId}` | [Delete certificate](./deletecertificate.md) |
| GET | `api/program/{programId}/certificates` | [Get all certificates](./getallcertificatesforprogram.md) |
| POST | `api/program/{programId}/certificates` | [Add SSL certificate](./createsslcertificate.md) |
| POST | `api/program/{programId}/dv-certificates` | [Create DV certificate](./createdvcertificate.md) |
| GET | `api/program/{programId}/site/{siteId}` | [Get Site by Id](./retrievesite.md) |
| PUT | `api/program/{programId}/site/{siteId}` | [Update Site](./updatesite.md) |
| DELETE | `api/program/{programId}/site/{siteId}` | [Delete Site](./deletesite.md) |
| PUT | `api/program/{programId}/site/{siteId}/validate` | [Validate Site](./validatesite.md) |
| GET | `api/program/{programId}/sites` | [Get All Sites by programId](./getprogramsites.md) |
| POST | `api/program/{programId}/sites` | [Create Site](./createsite.md) |
| POST | `api/program/{programId}/feedbacks` | [Post feedback](./postfeedback.md) |
| GET | `api/program/{programId}/newRelicUsers` | [Get New Relic Sub Account users list](./getnewrelicsubaccountuserlist.md) |
| PATCH | `api/program/{programId}/newRelicUsers` | [Create and Delete New Relic Sub Account users](./createdeletenewrelicsubaccountusers.md) |
| GET | `api/tenants` | [List Tenants](./gettenants.md) |
| GET | `api/tenant/{tenantId}` | [Get Tenant](./gettenant.md) |
| GET | `api/tenant/{tenantId}/programs` | [Lists Programs for Tenant](./getprogramsfortenant.md) |
| POST | `api/tenant/{tenantId}/programs` | [Create Program](./addprogram.md) |
| GET | `api/program/{programId}/regions` | [Lists Regions](./getprogramregions.md) |
| GET | `api/program/{programId}/networkInfrastructures` | [List Network Infrastructures](./getnetworkinfrastructures.md) |
| POST | `api/program/{programId}/networkInfrastructures` | [Create network configuration](./createnetworkinfrastructure.md) |
| GET | `api/program/{programId}/networkInfrastructure/{networkInfrastructureId}` | [Get network infrastructure](./getnetworkinfrastructure.md) |
| PUT | `api/program/{programId}/networkInfrastructure/{networkInfrastructureId}` | [Update network infrastructure](./updatenetworkinfrastructure.md) |
| DELETE | `api/program/{programId}/networkInfrastructure/{networkInfrastructureId}` | [Delete network infrastructure](./deletenetworkinfrastructure.md) |
| GET | `api/program/{programId}/environment/{environmentId}/advancedNetworking` | [Get Environment Advanced Networking Configurations](./getenvironmentadvancednetworkingconfigurationlist.md) |
| PUT | `api/program/{programId}/environment/{environmentId}/advancedNetworking` | [Enable Environment Advanced Networking Configuration](./enableenvironmentadvancednetworkingconfiguration.md) |
| DELETE | `api/program/{programId}/environment/{environmentId}/advancedNetworking` | [Disable Environment Advanced Networking Configuration](./disableenvironmentadvancednetworkingconfiguration.md) |
| GET | `api/program/{programId}/contentSets` | [Lists Content Sets for program](./getcontentsets.md) |
| POST | `api/program/{programId}/contentSets` | [Create content set](./createcontentset.md) |
| GET | `api/program/{programId}/contentSet/{contentSetId}` | [Get content set](./getcontentset.md) |
| PUT | `api/program/{programId}/contentSet/{contentSetId}` | [Update content set](./updatecontentset.md) |
| DELETE | `api/program/{programId}/contentSet/{contentSetId}` | [Delete content set](./deletecontentset.md) |
| GET | `api/program/{programId}/contentFlows` | [List content flows for the program](./listcontentflows.md) |
| POST | `api/program/{programId}/environment/{environmentId}/contentFlow` | [Execute content flow using content set](./createcontentflow.md) |
| POST | `api/program/{programId}/contentFlow/checkCompatibility` | [Backflow Compatibility between source and target environments](./checkbackflowcompatibility.md) |
| GET | `api/program/{programId}/contentFlow/{contentFlowId}` | [Get content flow](./getcontentflow.md) |
| DELETE | `api/program/{programId}/contentFlow/{contentFlowId}` | [Cancel content flow (Cloud Service only).](./cancelcontentflow.md) |
| GET | `api/program/{programId}/contentFlow/{contentFlowId}/logs` | [Get Content Flow Logs](./getcontentflowlogs.md) |
| GET | `api/program/{programId}/contentFlow/{contentFlowId}/logs/download` | [Download content flow logs](./downloadlogs.md) |
