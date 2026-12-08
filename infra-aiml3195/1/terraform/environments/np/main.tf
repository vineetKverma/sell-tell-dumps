# Agent workloads for NP (hosts dev and qa): per-env buckets, BigQuery datasets, search datastores,
# secrets, Cloud SQL instances, plus shared per-agent Artifact Registry repos and Cloud Build triggers.
# Applied by the workload apply pipeline SA (agentops-tf-apply), which cannot change project IAM or
# create service accounts.
#
# Agent service accounts and their roles are managed by terraform/environments/np-identity,
# which is applied first; this root only looks them up.

module "manifest" {
  source        = "../../modules/agent_manifest"
  manifest_path = "${path.module}/${var.manifest_path}"
  tier          = "np"
}

locals {
  agent_service_accounts = {
    for id, agent in module.manifest.agents : id => {
      cloudbuild_email = "sa-${id}-cb@${var.gcp_project_id}.iam.gserviceaccount.com"
      cloudbuild_id    = "projects/${var.gcp_project_id}/serviceAccounts/sa-${id}-cb@${var.gcp_project_id}.iam.gserviceaccount.com"
      runtime_emails = {
        for env in keys(agent.environments) : env => "sa-${id}-${env}-run@${var.gcp_project_id}.iam.gserviceaccount.com"
      }
    }
  }
}

# Provision per-environment resources for each active (agent, env) in NP
module "agents" {
  for_each = module.manifest.agent_environments

  source      = "../../modules/agent_core"
  project_id  = var.gcp_project_id
  environment = each.value.environment
  gcs_region  = var.gcs_region
  agent       = each.value

  runtime_service_account_email    = local.agent_service_accounts[each.value.id].runtime_emails[each.value.environment]
  cloudbuild_service_account_email = local.agent_service_accounts[each.value.id].cloudbuild_email
}

# One Artifact Registry repository per agent in NP (shared across dev and qa)
module "agent_artifact_registries" {
  for_each = { for id, a in module.manifest.agents : id => a if a.artifact_registry.enabled }

  source                           = "../../modules/artifact_registry"
  project_id                       = var.gcp_project_id
  agent_id                         = each.key
  environment                      = "np"
  region                           = each.value.artifact_registry.region != "" ? each.value.artifact_registry.region : var.artifact_registry_region
  repository_id                    = each.value.artifact_registry.repository_id
  cloudbuild_service_account_email = local.agent_service_accounts[each.key].cloudbuild_email
  runtime_service_account_emails   = values(local.agent_service_accounts[each.key].runtime_emails)
}

# One Cloud Build v2 repo + PR checks trigger per agent in NP, plus one CD trigger per active env
module "agent_cloud_build" {
  for_each = { for id, a in module.manifest.agents : id => a if a.cloud_build.enabled }

  source                    = "../../modules/cloud_build_triggers"
  project_id                = var.gcp_project_id
  agent_id                  = each.key
  tier                      = "np"
  cloudbuild_region         = var.cloudbuild_region
  bitbucket_connection_name = var.bitbucket_connection_name
  service_account_id        = local.agent_service_accounts[each.key].cloudbuild_id
  repo_name                 = each.value.cloud_build.repo_name
  cd_environments           = each.value.cloud_build.cd_environments
}

# One shared Cloud SQL instance per cloud_sql agent in NP (dev and qa share the instance with per-env DBs)
module "agent_cloudsql" {
  for_each = { for id, a in module.manifest.agents : id => a if a.session_type == "cloud_sql" }

  source              = "../../modules/cloudsql_instance"
  project_id          = var.gcp_project_id
  agent_id            = each.key
  environment         = "np"
  region              = var.gcs_region
  private_network     = var.shared_vpc_network_id
  tier                = coalesce(try(values(each.value.environments)[0].resources.cloudsql.tier, null), "db-custom-1-3840")
  availability_type   = "ZONAL"
  deletion_protection = false
  environments = {
    for env, ae in each.value.environments : env => {
      database_name                 = "${try(ae.resources.cloudsql.database_name, "agent_sessions")}_${env}"
      runtime_service_account_email = local.agent_service_accounts[each.key].runtime_emails[env]
    }
  }
}

# Agent service accounts and their project roles moved to np-identity (adopted there with
# import blocks). Forget them here WITHOUT destroying them.
removed {
  from = module.agents.module.service_account

  lifecycle {
    destroy = false
  }
}

output "provisioned_np_agents" {
  description = "Summary of provisioned agent environments in NP"
  value = {
    for key, mod in module.agents :
    key => {
      runtime_sa         = mod.runtime_service_account_email
      cloudbuild_sa      = mod.cloudbuild_service_account_email
      cloudsql           = try(module.agent_cloudsql[mod.agent_id].connection_name, null)
      cloudsql_database  = try(module.agent_cloudsql[mod.agent_id].database_names[mod.environment], null)
      storage_bucket     = mod.storage_bucket_name
      bigquery_dataset   = mod.bigquery_dataset_id
      authorized_members = mod.authorized_members
      secret_id          = mod.secret_id
      artifact_registry  = try(module.agent_artifact_registries[mod.agent_id].repository_url, null)
    }
  }
}

# Apps (apps/<app>/app.yaml): each app's registry, its Cloud Run service per live environment of
# this tier, and its external load balancer. Accounts come from np-identity; acting as them is
# granted by a Lead (terraform/access/np), and the workload apply waits for that.
module "apps" {
  source   = "../../modules/app_manifest"
  apps_dir = "${path.module}/${var.apps_path}"
  tier     = "np"
}

module "app_workloads" {
  for_each = module.apps.apps
  source   = "../../modules/app_workload"

  project_id             = var.gcp_project_id
  tier                   = "np"
  region                 = var.run_region
  internal_lb_network    = var.shared_vpc_network_id
  internal_lb_subnetwork = var.internal_lb_subnetwork
  app                    = each.value
  environments           = { for key, e in module.apps.environments : key => e if e.app_id == each.key }
  jobs                   = { for key, j in module.apps.jobs : key => j if j.app_id == each.key }
  datasets               = { for key, d in module.apps.datasets : key => d if d.app_id == each.key }
  buckets                = { for key, b in module.apps.buckets : key => b if b.app_id == each.key }
}

output "apps" {
  description = "Per app: image registry, Cloud Run services and the static IP for Cloudflare."
  value = {
    for id, m in module.app_workloads : id => {
      registry   = m.registry
      services   = m.services
      jobs       = m.jobs
      buckets    = m.buckets
      ip_address = m.ip_address
    }
  }
}
