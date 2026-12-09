# Reusable Module: everything one app runs in one project (apps/<app>/app.yaml), applied by the
# workload pipeline (agentops-tf-apply):
#
#   Artifact Registry repo <app>    the app's own images (us-central1, immutable tags); its
#                                   build account may push here and nowhere else
#   Cloud Run <app>-<env>           one per live environment (modules/cloud_run_service)
#   external load balancer          for environments with a hostname (modules/external_https_lb)
#   Cloud Run job <name>            one per live job and environment, with its Cloud Scheduler
#                                   entry (modules/cloud_run_job); jobs do not need a service,
#                                   a hostname or a load balancer
#   BigQuery datasets               each dataset the app declares (`datasets` in app.yaml): created
#                                   here (or, with create: false, already existing), plus a
#                                   role on that dataset for each listed account, never on the
#                                   project
#   Cloud Storage buckets           each bucket the app declares (`buckets` in app.yaml), one per
#                                   environment: hds-<app>-<bucket>-<env> in the app's region,
#                                   uniform access, public access prevention, versioning, never
#                                   deleted while it holds objects; a role on that bucket for each
#                                   listed account, never on the project
#
# The accounts come from the identity root (modules/app_identity); acting as them is granted by
# a Lead (terraform/access). Names are derived, not looked up, so a plan for a new app works
# before its accounts exist.
variable "project_id" {
  type = string
}

variable "tier" {
  type = string
}

variable "region" {
  type        = string
  description = "Region of the registry and the Cloud Run services."
  default     = "us-central1"
}

variable "app" {
  type = object({
    app_id                  = string
    repository_id           = optional(string)
    build_sa_id             = string
    create_service_accounts = optional(bool, true)
    create_registry         = optional(bool, true)
    exposure_type           = optional(string, "external")
    allowed_paths           = list(string)
    certificate             = optional(string)
    security_policy         = optional(string)
  })
  description = "modules/app_manifest output apps[<id>]."
}

variable "internal_lb_network" {
  type        = string
  description = "VPC network self-link or ID for regional internal load balancers (exposure.type = internal)."
  default     = null
}

variable "internal_lb_subnetwork" {
  type        = string
  description = "Regional subnetwork self-link or ID for regional internal load balancers (exposure.type = internal)."
  default     = null
}

variable "environments" {
  type        = map(any)
  description = "modules/app_manifest output environments for this app, keyed \"<app>/<env>\"."
}

variable "jobs" {
  type = map(object({
    app_id               = string
    environment          = string
    job                  = string
    job_name             = string
    image                = string
    runtime_sa_id        = string
    cpu                  = string
    memory               = string
    task_timeout_seconds = number
    max_retries          = optional(number, 0)
    env_vars             = optional(map(string), {})
    schedule = optional(object({
      cron      = string
      time_zone = optional(string, "Etc/UTC")
      paused    = optional(bool, false)
      env       = optional(map(string), {})
    }))
  }))
  description = "modules/app_manifest output jobs for this app, keyed \"<app>/<env>/<job>\"."
  default     = {}
}

variable "datasets" {
  type = map(object({
    app_id      = string
    dataset_id  = string
    location    = string
    description = string
    create      = bool
    members = list(object({
      sa_id = string
      role  = string
    }))
  }))
  description = "modules/app_manifest output datasets for this app, keyed \"<app>/<dataset>\"."
  default     = {}
}

variable "buckets" {
  type = map(object({
    app_id      = string
    environment = string
    bucket      = string
    bucket_name = string
    members = list(object({
      sa_id = string
      role  = string
    }))
  }))
  description = "modules/app_manifest output buckets for this app, keyed \"<app>/<bucket>/<env>\"."
  default     = {}
}

locals {
  sa_domain       = "${var.project_id}.iam.gserviceaccount.com"
  build_sa_email  = can(regex("@", var.app.build_sa_id)) ? var.app.build_sa_id : "${var.app.build_sa_id}@${local.sa_domain}"
  create_registry = try(var.app.create_registry, true)
  exposure_type   = try(var.app.exposure_type, "external")
  routed          = { for key, e in var.environments : e.environment => e if e.hostname != null }

  job_sa_email = { for key, j in var.jobs : key => can(regex("@", j.runtime_sa_id)) ? j.runtime_sa_id : "${j.runtime_sa_id}@${local.sa_domain}" }

  owned_datasets = { for key, d in var.datasets : key => d if d.create }

  # One grant per dataset, role and account: dev and qa share accounts, and two identical bindings
  # in state would remove each other's grant when one is destroyed.
  dataset_grant_groups = {
    for g in flatten([
      for key, d in var.datasets : [
        for m in d.members : {
          dataset_key = key
          dataset_id  = d.dataset_id
          role        = m.role
          email       = can(regex("@", m.sa_id)) ? m.sa_id : "${m.sa_id}@${local.sa_domain}"
        }
      ]
    ]) : "${g.dataset_id}/${g.role}/${g.email}" => g...
  }
  dataset_grants = { for key, gs in local.dataset_grant_groups : key => gs[0] }

  # One grant per bucket, role and account (an account listed twice gets one binding).
  bucket_grant_groups = {
    for g in flatten([
      for key, b in var.buckets : [
        for m in b.members : {
          bucket_key = key
          role       = m.role
          email      = can(regex("@", m.sa_id)) ? m.sa_id : "${m.sa_id}@${local.sa_domain}"
        }
      ]
    ]) : "${var.buckets[g.bucket_key].bucket_name}/${g.role}/${g.email}" => g...
  }
  bucket_grants = { for key, gs in local.bucket_grant_groups : key => gs[0] }
}

moved {
  from = google_artifact_registry_repository.images
  to   = google_artifact_registry_repository.images[0]
}

moved {
  from = google_artifact_registry_repository_iam_member.build_push
  to   = google_artifact_registry_repository_iam_member.build_push[0]
}

resource "google_artifact_registry_repository" "images" {
  count = local.create_registry ? 1 : 0
  #checkov:skip=CKV_GCP_84:Google-managed encryption, like the existing agent-images repositories; CMEK is a platform-wide decision (docs/platform-roadmap.md).
  project       = var.project_id
  location      = var.region
  repository_id = var.app.app_id
  format        = "DOCKER"
  description   = "Images of app ${var.app.app_id} (apps/${var.app.app_id}, hds-agent-infra)."

  docker_config {
    immutable_tags = true
  }

  labels = {
    app        = var.app.app_id
    managed_by = "terraform"
  }
}

resource "google_artifact_registry_repository_iam_member" "build_push" {
  count      = local.create_registry ? 1 : 0
  project    = var.project_id
  location   = google_artifact_registry_repository.images[0].location
  repository = google_artifact_registry_repository.images[0].name
  role       = "roles/artifactregistry.writer"
  member     = "serviceAccount:${local.build_sa_email}"
}

module "services" {
  for_each = var.environments
  source   = "../cloud_run_service"

  project_id            = var.project_id
  name                  = each.value.service_name
  region                = var.region
  image                 = each.value.image
  service_account_email = can(regex("@", each.value.runtime_sa_id)) ? each.value.runtime_sa_id : "${each.value.runtime_sa_id}@${local.sa_domain}"
  port                  = each.value.port
  cpu                   = each.value.cpu
  memory                = each.value.memory
  timeout_seconds       = each.value.timeout_seconds
  session_affinity      = each.value.session_affinity
  min_instances         = each.value.min_instances
  max_instances         = each.value.max_instances
  env_vars              = each.value.env_vars
  secrets               = try(each.value.secrets, {})
  # Who may call the service: the listed IAM members (Google ID token), and everyone only when
  # app.yaml sets exposure.public_invoker (needs an InfoSec org-policy exception). Ingress stays
  # LB-only either way.
  invokers            = each.value.invokers
  public_invoker      = each.value.public_invoker
  ingress             = try(each.value.ingress, "INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER")
  vpc_access          = try(each.value.vpc_access, null)
  cloud_sql_instances = try(each.value.cloud_sql_instances, [])
  developer_members   = ["serviceAccount:${local.build_sa_email}"]
  labels = {
    app         = each.value.app_id
    environment = each.value.environment
  }
}

module "jobs" {
  for_each = var.jobs
  source   = "../cloud_run_job"

  project_id            = var.project_id
  name                  = each.value.job_name
  region                = var.region
  image                 = each.value.image
  service_account_email = local.job_sa_email[each.key]
  cpu                   = each.value.cpu
  memory                = each.value.memory
  task_timeout_seconds  = each.value.task_timeout_seconds
  max_retries           = each.value.max_retries
  env_vars              = each.value.env_vars
  schedule              = each.value.schedule
  labels = {
    app         = each.value.app_id
    environment = each.value.environment
    job         = each.value.job
  }
}

resource "google_bigquery_dataset" "datasets" {
  #checkov:skip=CKV_GCP_81:Google-managed encryption, like the existing agent datasets (frozen in .checkov.baseline); customer-managed keys are a platform-wide decision (docs/platform-roadmap.md, Follow-ups). App datasets hold metadata about Vertex AI resources.
  for_each = local.owned_datasets

  project     = var.project_id
  dataset_id  = each.value.dataset_id
  location    = each.value.location
  description = each.value.description

  # A dataset that still holds tables is never deleted by Terraform.
  delete_contents_on_destroy = false

  labels = {
    app        = each.value.app_id
    managed_by = "terraform"
  }
}

resource "google_bigquery_dataset_iam_member" "access" {
  for_each = local.dataset_grants

  project = var.project_id
  # Referencing the resource (when Terraform owns the dataset) makes the grant wait for it.
  dataset_id = try(google_bigquery_dataset.datasets[each.value.dataset_key].dataset_id, each.value.dataset_id)
  role       = each.value.role
  member     = "serviceAccount:${each.value.email}"
}

resource "google_storage_bucket" "buckets" {
  #checkov:skip=CKV_GCP_62:No usage-log bucket, like the existing agent buckets (frozen in .checkov.baseline). Google recommends Cloud Audit Logs data-access logs over usage logs; enabling them for Cloud Storage is in docs/platform-roadmap.md, Follow-ups.
  for_each = var.buckets

  project  = var.project_id
  name     = each.value.bucket_name
  location = var.region

  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  # A bucket that still holds objects is never deleted by Terraform.
  force_destroy = false

  versioning {
    enabled = true
  }

  labels = {
    managed_by   = "agentops-terraform"
    app_id       = each.value.app_id
    environment  = each.value.environment
    hds_app_name = each.value.app_id
  }
}

resource "google_storage_bucket_iam_member" "access" {
  for_each = local.bucket_grants

  bucket = google_storage_bucket.buckets[each.value.bucket_key].name
  role   = each.value.role
  member = "serviceAccount:${each.value.email}"
}

module "load_balancer" {
  count  = length(local.routed) > 0 && local.exposure_type == "external" ? 1 : 0
  source = "../external_https_lb"

  project_id           = var.project_id
  app_id               = var.app.app_id
  tier                 = var.tier
  allowed_paths        = var.app.allowed_paths
  certificate_name     = var.app.certificate
  security_policy_name = var.app.security_policy
  environments = {
    for env, e in local.routed : env => {
      hostname     = e.hostname
      service_name = module.services["${e.app_id}/${env}"].name
      region       = module.services["${e.app_id}/${env}"].region
    }
  }
}

module "internal_load_balancer" {
  count  = length(local.routed) > 0 && local.exposure_type == "internal" ? 1 : 0
  source = "../internal_https_lb"

  project_id       = var.project_id
  app_id           = var.app.app_id
  tier             = var.tier
  region           = var.region
  network          = var.internal_lb_network
  subnetwork       = var.internal_lb_subnetwork
  allowed_paths    = var.app.allowed_paths
  certificate_name = var.app.certificate
  environments = {
    for env, e in local.routed : env => {
      hostname     = e.hostname
      service_name = module.services["${e.app_id}/${env}"].name
      region       = module.services["${e.app_id}/${env}"].region
    }
  }
}

output "registry" {
  description = "Image repository of the app."
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${local.create_registry ? google_artifact_registry_repository.images[0].name : var.app.repository_id}"
}

output "ip_address" {
  description = "Static IP for DNS A records (null without routed environments)."
  value       = try(module.load_balancer[0].ip_address, module.internal_load_balancer[0].ip_address, null)
}

output "services" {
  description = "Cloud Run service names by environment key."
  value       = { for key, m in module.services : key => m.name }
}

output "datasets" {
  description = "Dataset ids by dataset key."
  value       = { for key, d in var.datasets : key => d.dataset_id }
}

output "buckets" {
  description = "Bucket names by bucket key."
  value       = { for key, b in google_storage_bucket.buckets : key => b.name }
}

output "jobs" {
  description = "Cloud Run job names by job key, with the Cloud Scheduler entry (null when not scheduled)."
  value       = { for key, m in module.jobs : key => { name = m.name, scheduler = m.scheduler_name } }
}
