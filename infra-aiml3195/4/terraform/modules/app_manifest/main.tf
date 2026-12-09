# Reads apps/<app>/app.yaml (schema: apps/app.schema.json, checked in CI) and the tier's release
# file (release.np.yaml or release.prod.yaml), and returns what is live in one tier: np (dev, qa in
# prj-hds-np-data) or prod (stg, prod in prj-hds-prod-data). Each tier has its own release
# file, so a branch that deploys one tier never edits the other tier's digests. Used by the identity, workload and access roots, so all three agree on
# names. Plan fails here if a live environment has no image digest, no InfoSec certificate /
# Cloud Armor policy for its tier, or if prod would go live without Entra ID auth.
#
# Cloud Run jobs (`jobs` in app.yaml, `jobs.<job>.<env>` digests in the release file) are separate
# from the service: an environment can run a job without a service, and then the service's
# certificate, load balancer and Entra checks do not apply to it. The job runtime account is one
# per job and project (dev and qa share it), so it is returned apart as `job_accounts`.

variable "apps_dir" {
  type        = string
  description = "Directory holding one folder per app (apps/<app>/app.yaml)."
}

variable "tier" {
  type        = string
  description = "np or prod."

  validation {
    condition     = contains(["np", "prod"], var.tier)
    error_message = "tier must be \"np\" or \"prod\"."
  }
}

locals {
  env_tier = { dev = "np", qa = "np", stg = "prod", prod = "prod" }

  defs = {
    for f in fileset(var.apps_dir, "*/app.yaml") :
    dirname(f) => yamldecode(file("${var.apps_dir}/${f}"))
  }
  # merge, not coalesce: a release holding both a service image and job images mixes value
  # types, which coalesce cannot unify. merge also turns an empty release (null) into {}.
  releases = {
    for dir, _ in local.defs :
    dir => merge({}, fileexists("${var.apps_dir}/${dir}/release.${var.tier}.yaml") ? yamldecode(file("${var.apps_dir}/${dir}/release.${var.tier}.yaml")) : null)
  }

  # Every live environment of this tier, keyed "<app>/<env>".
  live = {
    for item in flatten([
      for dir, app in local.defs : [
        for env, e in app.environments : {
          key  = "${app.id}/${env}"
          dir  = dir
          app  = app
          env  = env
          conf = e
        } if e.stage == "live" && local.env_tier[env] == var.tier
      ]
    ]) : item.key => item
  }

  # Every environment of this tier with something live in it: the service, a job, or both.
  # App-wide settings (accounts, registry) are read from these, so a job-only environment counts.
  active = {
    for item in flatten([
      for dir, app in local.defs : [
        for env, e in app.environments : {
          key  = "${app.id}/${env}"
          dir  = dir
          app  = app
          env  = env
          conf = e
        } if(e.stage == "live" || anytrue([for j in values(try(e.jobs, {})) : j.stage == "live"])) && local.env_tier[env] == var.tier
      ]
    ]) : item.key => item
  }

  # Every live job of this tier, keyed "<app>/<env>/<job>".
  live_jobs = {
    for item in flatten([
      for dir, app in local.defs : [
        for env, e in app.environments : [
          for job, j in try(e.jobs, {}) : {
            key  = "${app.id}/${env}/${job}"
            dir  = dir
            app  = app
            env  = env
            job  = job
            conf = j
          } if j.stage == "live" && local.env_tier[env] == var.tier
        ]
      ]
    ]) : item.key => item
  }

  jobs = {
    for key, item in local.live_jobs : key => {
      app_id        = item.app.id
      environment   = item.env
      job           = item.job
      job_name      = coalesce(try(item.conf.job_name, null), "${item.app.id}-${item.job}-${item.env}")
      image         = try(local.releases[item.dir].jobs[item.job][item.env], null)
      runtime_sa_id = coalesce(try(item.app.jobs[item.job].service_account, null), "sa-${item.app.id}-${item.job}-run")

      # try(): an unknown job name is reported by the `jobs` output's precondition, not by a raw
      # index error here.
      cpu                  = try(item.app.jobs[item.job].cpu, null)
      memory               = try(item.app.jobs[item.job].memory, null)
      task_timeout_seconds = try(item.app.jobs[item.job].task_timeout_seconds, null)
      max_retries          = try(item.app.jobs[item.job].max_retries, 0)
      env_vars             = merge(try(item.app.jobs[item.job].env, {}), try(item.conf.env, {}))
      # The job-wide schedule with the environment's fields laid over it; null when neither has one.
      schedule = (
        try(item.app.jobs[item.job].schedule, null) != null || try(item.conf.schedule, null) != null
        ? merge(try(item.app.jobs[item.job].schedule, {}), try(item.conf.schedule, {}))
        : null
      )
    }
  }

  # One runtime account per job and project (dev and qa share it), grouped by "<app>/<job>".
  job_groups = { for item in values(local.live_jobs) : "${item.app.id}/${item.job}" => item... }

  job_accounts = {
    for key, items in local.job_groups : key => {
      app_id        = items[0].app.id
      job           = items[0].job
      runtime_sa_id = coalesce(try(items[0].app.jobs[items[0].job].service_account, null), "sa-${items[0].app.id}-${items[0].job}-run")
      create        = try(items[0].app.jobs[items[0].job].create_service_account, true)
      runtime_roles = try(items[0].app.jobs[items[0].job].runtime_roles, [])
    }
  }

  environments = {
    for key, item in local.live : key => {
      app_id      = item.app.id
      environment = item.env
      service_name = coalesce(
        try(item.conf.service_name, null),
        "${item.app.id}-${item.env}"
      )
      runtime_sa_id = coalesce(
        try(item.conf.service_account, null),
        try(item.app.service.service_account, null),
        try(item.app.service_account, null),
        "sa-${item.app.id}-${item.env}-run"
      )
      build_sa_id = coalesce(
        try(item.conf.build_service_account, null),
        try(item.app.service.build_service_account, null),
        try(item.app.build_service_account, null),
        "sa-${item.app.id}-cb"
      )
      hostname         = try(item.conf.hostname, null)
      image            = try(local.releases[item.dir][item.env], null)
      env_vars         = merge(try(item.app.service.env, {}), try(item.conf.env, {}))
      secrets          = merge(try(item.app.service.secrets, {}), try(item.conf.secrets, {}))
      port             = item.app.service.port
      cpu              = item.app.service.cpu
      memory           = item.app.service.memory
      timeout_seconds  = item.app.service.timeout_seconds
      session_affinity = try(item.app.service.session_affinity, false)
      min_instances    = try(item.app.service.min_instances, 0)
      max_instances    = try(item.app.service.max_instances, 5)
      runtime_roles    = item.app.service.runtime_roles
      auth_mode        = item.app.auth.mode
      invokers         = try(item.app.tiers[var.tier].invokers, [])
      public_invoker   = try(item.conf.public_invoker, false)
      ingress = coalesce(
        try(item.conf.ingress, null),
        try(item.app.service.ingress, null),
        "INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER"
      )
      vpc_access = {
        enabled = try(
          coalesce(
            try(item.conf.vpc_access.enabled, null),
            try(item.app.service.vpc_access.enabled, null)
          ),
          false
        )
        connector = try(
          coalesce(
            try(item.conf.vpc_access.connector, null),
            try(item.app.service.vpc_access.connector, null)
          ),
          var.tier == "np" ? "projects/prj-hds-np-vpcs/locations/us-central1/connectors/np-sva-us-central1-1" : null
        )
        egress = try(
          coalesce(
            try(item.conf.vpc_access.egress, null),
            try(item.app.service.vpc_access.egress, null)
          ),
          "PRIVATE_RANGES_ONLY"
        )
      }
      cloud_sql_instances = coalesce(
        try(item.conf.cloud_sql_instances, null),
        try(item.app.service.cloud_sql_instances, null),
        []
      )
    }
  }

  # Grouped by id ("..."), so two folders with the same id are reported, not merged.
  by_id = { for app in values(local.defs) : app.id => app... }

  # Apps with at least one live environment in this tier, with their tier-wide exposure.
  apps = {
    for id in distinct(concat([for e in local.environments : e.app_id], [for j in local.jobs : j.app_id])) : id => {
      app_id        = id
      repository_id = coalesce(try(local.by_id[id][0].repo, null), id)
      # False for an app that only runs jobs in this tier: no service, so no certificate needed.
      has_service = length([for e in local.environments : e if e.app_id == id]) > 0
      # True only when at least one live environment in this tier has a hostname (load balancer).
      has_routed = length([for e in local.environments : e if e.app_id == id && e.hostname != null]) > 0
      build_sa_id = coalesce(
        try([for e in local.active : e.conf.build_service_account if e.app.id == id && try(e.conf.build_service_account, null) != null][0], null),
        try(local.by_id[id][0].service.build_service_account, null),
        try(local.by_id[id][0].build_service_account, null),
        "sa-${id}-cb"
      )
      create_service_accounts = try(
        try([for e in local.active : e.conf.create_service_accounts if e.app.id == id && try(e.conf.create_service_accounts, null) != null][0], null),
        local.by_id[id][0].create_service_accounts,
        try(local.by_id[id][0].service.create_service_accounts, null)
        ) != null ? try(
        try([for e in local.active : e.conf.create_service_accounts if e.app.id == id && try(e.conf.create_service_accounts, null) != null][0], null),
        local.by_id[id][0].create_service_accounts,
        local.by_id[id][0].service.create_service_accounts
        ) : (
        try(local.by_id[id][0].service.service_account, null) == null &&
        try(local.by_id[id][0].service_account, null) == null &&
        length([for e in local.active : e if e.app.id == id && try(e.conf.service_account, null) != null]) == 0
      )
      create_registry = coalesce(
        try([for e in local.active : e.conf.create_registry if e.app.id == id && try(e.conf.create_registry, null) != null][0], null),
        try(local.by_id[id][0].create_registry, null),
        try(local.by_id[id][0].service.create_registry, null),
        true
      )
      exposure_type   = local.by_id[id][0].exposure.type
      allowed_paths   = local.by_id[id][0].exposure.allowed_paths
      certificate     = try(local.by_id[id][0].tiers[var.tier].certificate, null)
      security_policy = try(local.by_id[id][0].tiers[var.tier].security_policy, null)
      environments    = sort([for e in local.environments : e.environment if e.app_id == id])
    }
  }

  # BigQuery datasets of apps that have something live in this tier, keyed "<app>/<dataset>". The
  # symbolic principals in `access` become account ids: `service` the runtime accounts of the
  # app's live services, `build` its build account, `job:<name>` that job's runtime account (only
  # while the job is live in this tier, so no grant names an account that does not exist).
  dataset_items = flatten([
    for dir, app in local.defs : [
      for ds, d in try(app.datasets, {}) : {
        key  = "${app.id}/${ds}"
        app  = app
        ds   = ds
        conf = d
      }
    ] if contains(keys(local.apps), app.id)
  ])

  datasets = {
    for item in local.dataset_items : item.key => {
      app_id      = item.app.id
      dataset_id  = item.ds
      location    = item.conf.location
      description = try(item.conf.description, "BigQuery dataset ${item.ds} of app ${item.app.id} (apps/${item.app.id}, hds-agent-infra).")
      create      = try(item.conf.create, true)
      members = distinct(flatten([
        for a in try(item.conf.access, []) : [
          for sa in(
            a.principal == "service" ? [for e in local.environments : e.runtime_sa_id if e.app_id == item.app.id] :
            a.principal == "build" ? [local.apps[item.app.id].build_sa_id] :
            [for j in local.job_accounts : j.runtime_sa_id if "${j.app_id}/${j.job}" == "${item.app.id}/${trimprefix(a.principal, "job:")}"]
          ) : { sa_id = sa, role = a.role }
        ]
      ]))
    }
  }

  # A `job:<name>` principal must name a job the app defines.
  bad_dataset_principals = flatten([
    for item in local.dataset_items : [
      for a in try(item.conf.access, []) : "${item.key}: ${a.principal}"
      if startswith(a.principal, "job:") && !contains(keys(try(item.app.jobs, {})), trimprefix(a.principal, "job:"))
    ]
  ])

  # Cloud Storage buckets of apps, one per environment of this tier with something live in it,
  # keyed "<app>/<bucket>/<env>" and named hds-<app>-<bucket>-<env> (bucket names are global and
  # dev and qa keep their own data). `service` is that environment's own runtime account (none
  # when only a job is live there), `build` the app's build account, `job:<name>` that job's
  # runtime account while the job is live in this tier.
  bucket_items = flatten([
    for key, item in local.active : [
      for b, conf in try(item.app.buckets, {}) : {
        key    = "${item.app.id}/${b}/${item.env}"
        app    = item.app
        env    = item.env
        bucket = b
        conf   = conf
      }
    ]
  ])

  buckets = {
    for item in local.bucket_items : item.key => {
      app_id      = item.app.id
      environment = item.env
      bucket      = item.bucket
      bucket_name = "${startswith(item.app.id, "hds-") ? item.app.id : "hds-${item.app.id}"}-${item.bucket}-${item.env}"
      members = distinct(flatten([
        for a in try(item.conf.access, []) : [
          for sa in(
            a.principal == "service" ? [for key, e in local.environments : e.runtime_sa_id if key == "${item.app.id}/${item.env}"] :
            a.principal == "build" ? [local.apps[item.app.id].build_sa_id] :
            [for j in local.job_accounts : j.runtime_sa_id if "${j.app_id}/${j.job}" == "${item.app.id}/${trimprefix(a.principal, "job:")}"]
          ) : { sa_id = sa, role = a.role }
        ]
      ]))
    }
  }

  # A `job:<name>` principal must name a job the app defines.
  bad_bucket_principals = distinct(flatten([
    for item in local.bucket_items : [
      for a in try(item.conf.access, []) : "${item.app.id}/${item.bucket}: ${a.principal}"
      if startswith(a.principal, "job:") && !contains(keys(try(item.app.jobs, {})), trimprefix(a.principal, "job:"))
    ]
  ]))
  long_bucket_names = [for key, b in local.buckets : b.bucket_name if length(b.bucket_name) > 63]

  duplicate_ids = [for id, defs in local.by_id : id if length(defs) > 1]
  digest_re     = "^[a-z0-9-]+-docker\\.pkg\\.dev/[a-z0-9-]+/[a-z0-9-]+/[a-z0-9._/-]+@sha256:[0-9a-f]{64}$"
  bad_images    = [for key, e in local.environments : key if !can(regex(local.digest_re, coalesce(e.image, "-")))]
  no_tier_cfg   = [for id, a in local.apps : id if a.has_routed && (a.certificate == null || (a.exposure_type == "external" && a.security_policy == null))]

  unknown_jobs   = [for key, item in local.live_jobs : key if !contains(keys(try(item.app.jobs, {})), item.job)]
  bad_job_images = [for key, j in local.jobs : key if !can(regex(local.digest_re, coalesce(j.image, "-")))]
  bad_job_cron   = [for key, j in local.jobs : key if j.schedule != null && try(j.schedule.cron, null) == null]
  job_name_clash = [for name, owners in { for key, j in local.jobs : j.job_name => key... } : name if length(owners) > 1]
  prod_no_auth = [
    for key, e in local.environments : key if e.environment == "prod" && e.auth_mode != "entra"
  ]
}

output "environments" {
  description = "Live environments of this tier, keyed \"<app>/<env>\"."
  value       = local.environments

  precondition {
    condition     = length(local.duplicate_ids) == 0
    error_message = "More than one folder in apps/ uses the same id: ${join(", ", local.duplicate_ids)}"
  }
  precondition {
    condition     = length(local.bad_images) == 0
    error_message = "Live environments need an image pinned by digest in release.${var.tier}.yaml (<region>-docker.pkg.dev/<project>/<repo>/<image>@sha256:<64 hex>): ${join(", ", local.bad_images)}"
  }
  precondition {
    condition     = length(local.prod_no_auth) == 0
    error_message = "prod cannot go live while auth.mode is not \"entra\" (the app must validate Entra ID tokens first): ${join(", ", local.prod_no_auth)}"
  }
}

output "jobs" {
  description = "Live Cloud Run jobs of this tier, keyed \"<app>/<env>/<job>\"."
  value       = local.jobs

  precondition {
    condition     = length(local.unknown_jobs) == 0
    error_message = "environments.<env>.jobs names a job that app.yaml does not define under `jobs`: ${join(", ", local.unknown_jobs)}"
  }
  precondition {
    condition     = length(local.bad_job_images) == 0
    error_message = "Live jobs need an image pinned by digest under `jobs.<job>.<env>` in release.${var.tier}.yaml (<region>-docker.pkg.dev/<project>/<repo>/<image>@sha256:<64 hex>): ${join(", ", local.bad_job_images)}"
  }
  precondition {
    condition     = length(local.bad_job_cron) == 0
    error_message = "A job schedule needs a cron expression (set `cron` in the job's schedule or the environment's): ${join(", ", local.bad_job_cron)}"
  }
  precondition {
    condition     = length(local.job_name_clash) == 0
    error_message = "Two live jobs would get the same Cloud Run job name (set job_name per environment): ${join(", ", local.job_name_clash)}"
  }
}

output "datasets" {
  description = "BigQuery datasets of apps live in this tier, keyed \"<app>/<dataset>\", with the accounts that get a role on each."
  value       = local.datasets

  precondition {
    condition     = length(local.bad_dataset_principals) == 0
    error_message = "A dataset's `access` names a job that app.yaml does not define under `jobs`: ${join(", ", local.bad_dataset_principals)}"
  }
}

output "buckets" {
  description = "Cloud Storage buckets of apps in this tier, one per environment with something live, keyed \"<app>/<bucket>/<env>\", with the accounts that get a role on each."
  value       = local.buckets

  precondition {
    condition     = length(local.bad_bucket_principals) == 0
    error_message = "A bucket's `access` names a job that app.yaml does not define under `jobs`: ${join(", ", local.bad_bucket_principals)}"
  }
  precondition {
    condition     = length(local.long_bucket_names) == 0
    error_message = "Bucket names are at most 63 characters (hds-<app>-<bucket>-<env>); use a shorter bucket key: ${join(", ", local.long_bucket_names)}"
  }
}

output "job_accounts" {
  description = "Runtime account of each live job in this tier (one per job and project), keyed \"<app>/<job>\"."
  value       = local.job_accounts
}

output "apps" {
  description = "Apps with at least one live environment or job in this tier, keyed by app id."
  value       = local.apps

  precondition {
    condition     = length(local.no_tier_cfg) == 0
    error_message = "Live routed apps need tiers.${var.tier}.certificate (and security_policy for external exposure): ${join(", ", local.no_tier_cfg)}"
  }
}
