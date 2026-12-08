# Plans the loader against fixture apps (no provider, no credentials).
# Run: terraform -chdir=<module> test

run "np_returns_live_dev_and_qa_only" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/ok"
    tier     = "np"
  }

  assert {
    condition     = toset(keys(output.environments)) == toset(["demo/dev", "demo/qa"])
    error_message = "np must contain the live dev and qa environments, never prod."
  }
  assert {
    condition     = output.environments["demo/dev"].runtime_sa_id == "sa-demo-dev-run" && output.environments["demo/dev"].service_name == "demo-dev"
    error_message = "Names must follow sa-<app>-<env>-run and <app>-<env>."
  }
  assert {
    condition     = output.environments["demo/dev"].env_vars == { SHARED = "yes", LEVEL = "debug" }
    error_message = "Environment values must override the service-wide env."
  }
  assert {
    condition     = output.apps["demo"].certificate == "demo-cert" && output.apps["demo"].environments == tolist(["dev", "qa"])
    error_message = "The app must carry its np certificate and both live environments."
  }
}

run "invokers_come_from_exposure_and_public_access_is_off_by_default" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/ok"
    tier     = "np"
  }

  assert {
    condition     = length(output.environments["demo/dev"].invokers) == 1 && output.environments["demo/dev"].invokers[0] == "group:team@example.com" && output.environments["demo/dev"].public_invoker == false
    error_message = "Invokers come from tiers.<tier>.invokers; allUsers stays off unless the environment sets public_invoker: true."
  }
}

run "prod_tier_is_empty_while_prod_is_not_live" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/ok"
    tier     = "prod"
  }

  assert {
    condition     = length(output.environments) == 0 && length(output.apps) == 0
    error_message = "Nothing is live in prod for this fixture."
  }
}

run "prod_cannot_go_live_without_entra" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/prod_no_auth"
    tier     = "prod"
  }

  expect_failures = [output.environments]
}

run "live_environment_needs_an_image_digest" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/no_digest"
    tier     = "np"
  }

  expect_failures = [output.environments]
}

run "np_jobs_need_no_service_certificate_or_hostname" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/jobs_only"
    tier     = "np"
  }

  assert {
    condition     = toset(keys(output.jobs)) == toset(["demo/dev/sync", "demo/qa/sync"]) && length(output.environments) == 0
    error_message = "np runs the dev and qa jobs and no service: a job-only app needs no certificate, Cloud Armor policy or hostname."
  }
  assert {
    condition     = output.apps["demo"].has_service == false && output.apps["demo"].create_service_accounts == false
    error_message = "A job-only app is returned without a service, and the environment's create_service_accounts: false is honoured."
  }
  assert {
    condition     = output.jobs["demo/dev/sync"].job_name == "demo-sync-dev" && output.jobs["demo/qa/sync"].job_name == "demo-sync-qa-x"
    error_message = "Job names default to <app>-<job>-<env> and can be set per environment."
  }
  assert {
    condition     = output.jobs["demo/dev/sync"].runtime_sa_id == "sa-demo-sync-run" && output.jobs["demo/qa/sync"].runtime_sa_id == "sa-demo-sync-run"
    error_message = "dev and qa share one runtime account (one per job and project)."
  }
  assert {
    condition     = output.jobs["demo/dev/sync"].env_vars == { BQ_DATASET = "demo_monitoring", SHARED = "dev", ENVIRONMENT = "np" }
    error_message = "Environment values override the job-wide env."
  }
  assert {
    condition     = output.jobs["demo/dev/sync"].schedule.cron == "0 */6 * * *" && output.jobs["demo/dev/sync"].schedule.env.TRIGGERED_BY == "scheduler"
    error_message = "The job-wide schedule applies when the environment sets none."
  }
  assert {
    condition     = output.jobs["demo/qa/sync"].schedule.cron == "0 */6 * * *" && output.jobs["demo/qa/sync"].schedule.paused == true
    error_message = "An environment overrides single schedule fields and keeps the rest."
  }
  assert {
    condition     = output.jobs["demo/dev/sync"].max_retries == 1
    error_message = "Retries come from the job."
  }
}

run "one_runtime_account_per_job_and_project" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/jobs_only"
    tier     = "np"
  }

  assert {
    condition     = join(",", keys(output.job_accounts)) == "demo/sync"
    error_message = "dev and qa jobs collapse into one account entry."
  }
  assert {
    condition     = output.job_accounts["demo/sync"].runtime_sa_id == "sa-demo-sync-run" && output.job_accounts["demo/sync"].create == true && contains(output.job_accounts["demo/sync"].runtime_roles, "roles/aiplatform.viewer")
    error_message = "The account entry carries its name, whether to create it and its project roles."
  }
}

run "prod_jobs_need_no_entra" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/jobs_only"
    tier     = "prod"
  }

  assert {
    condition     = join(",", keys(output.jobs)) == "demo/prod/sync" && length(output.environments) == 0
    error_message = "prod runs the job without a service, so the Entra and certificate checks (which guard the service) do not apply."
  }
  assert {
    condition     = output.jobs["demo/prod/sync"].schedule.cron == "0 8 * * 1" && output.jobs["demo/prod/sync"].schedule.time_zone == "America/New_York" && output.jobs["demo/prod/sync"].schedule.env.TRIGGERED_BY == "scheduler"
    error_message = "The prod schedule overrides cron and time zone but keeps the job-wide env values."
  }
}

run "datasets_resolve_principals_to_accounts" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/jobs_only"
    tier     = "np"
  }

  assert {
    condition     = toset(keys(output.datasets)) == toset(["demo/demo_monitoring", "demo/shared_ref"])
    error_message = "Both declared datasets are returned for the app that has a live job."
  }
  assert {
    condition     = toset([for m in output.datasets["demo/demo_monitoring"].members : "${m.sa_id}:${m.role}"]) == toset(["sa-demo-sync-run:roles/bigquery.dataEditor", "sa-demo-cb:roles/bigquery.dataViewer"])
    error_message = "job:sync is the job's runtime account, build is the build account, and service is nobody while no service is live."
  }
  assert {
    condition     = output.datasets["demo/demo_monitoring"].create == true && output.datasets["demo/demo_monitoring"].location == "us-central1" && output.datasets["demo/shared_ref"].create == false
    error_message = "Terraform owns a dataset unless create is false."
  }
  assert {
    condition     = join(",", [for m in output.datasets["demo/shared_ref"].members : "${m.sa_id}:${m.role}"]) == "sa-demo-sync-run:roles/bigquery.dataViewer"
    error_message = "A dataset owned by someone else still gets the listed grant."
  }
}

run "datasets_follow_the_tier_where_the_app_is_live" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/jobs_only"
    tier     = "prod"
  }

  assert {
    condition     = toset(keys(output.datasets)) == toset(["demo/demo_monitoring", "demo/shared_ref"]) && output.datasets["demo/demo_monitoring"].create == true
    error_message = "prod has a live job, so the app's datasets exist there too (created in the prod project)."
  }
}

run "no_datasets_for_an_app_with_nothing_live" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/ok"
    tier     = "prod"
  }

  assert {
    condition     = length(output.datasets) == 0
    error_message = "An app with nothing live in the tier gets no dataset there."
  }
}

run "a_dataset_cannot_grant_a_job_the_app_does_not_define" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/dataset_bad_principal"
    tier     = "np"
  }

  expect_failures = [output.datasets]
}

run "a_live_job_needs_an_image_digest" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/job_no_digest"
    tier     = "np"
  }

  expect_failures = [output.jobs]
}

run "an_environment_cannot_run_a_job_the_app_does_not_define" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/job_unknown"
    tier     = "np"
  }

  expect_failures = [output.jobs]
}

# Buckets: one per environment with something live, named hds-<app>-<bucket>-<env>. `service` is
# that environment's own runtime account, so a job-only environment's bucket has no service grant.
run "buckets_are_per_environment_and_service_means_that_environments_account" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/buckets"
    tier     = "np"
  }

  assert {
    condition     = toset(keys(output.buckets)) == toset(["demo/ref/dev", "demo/ref/qa"])
    error_message = "dev (service live) and qa (only a job live) each get their own bucket; prod is not in np."
  }
  assert {
    condition     = output.buckets["demo/ref/dev"].bucket_name == "hds-demo-ref-dev" && output.buckets["demo/ref/qa"].bucket_name == "hds-demo-ref-qa"
    error_message = "Bucket names are hds-<app>-<bucket>-<env>."
  }
  assert {
    condition     = toset([for m in output.buckets["demo/ref/dev"].members : "${m.sa_id}:${m.role}"]) == toset(["sa-demo-dev-run:roles/storage.objectViewer", "sa-demo-sync-run:roles/storage.objectUser", "sa-demo-cb:roles/storage.objectViewer"])
    error_message = "In dev: service is sa-demo-dev-run, job:sync the job's account, build the build account."
  }
  assert {
    condition     = toset([for m in output.buckets["demo/ref/qa"].members : "${m.sa_id}:${m.role}"]) == toset(["sa-demo-sync-run:roles/storage.objectUser", "sa-demo-cb:roles/storage.objectViewer"])
    error_message = "qa runs no service, so `service` grants nobody there; never another environment's account."
  }
}

run "no_buckets_for_an_app_with_nothing_live" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/buckets"
    tier     = "prod"
  }

  assert {
    condition     = length(output.buckets) == 0
    error_message = "An app with nothing live in the tier gets no bucket there."
  }
}

run "a_bucket_cannot_grant_a_job_the_app_does_not_define" {
  command = plan

  variables {
    apps_dir = "./tests/fixtures/bucket_bad_principal"
    tier     = "np"
  }

  expect_failures = [output.buckets]
}

run "the_real_apps_load" {
  command = plan

  variables {
    apps_dir = "../../../apps"
    tier     = "np"
  }

  assert {
    condition     = contains(keys(output.environments), "sellntell/dev")
    error_message = "Sell 'n Tell dev must be live in np."
  }
  assert {
    condition     = output.buckets["sellntell/reference/dev"].bucket_name == "hds-sellntell-reference-dev" && output.environments["sellntell/dev"].env_vars["SELLNTELL_REFERENCE_BUCKET"] == "hds-sellntell-reference-dev"
    error_message = "Sell 'n Tell dev reads its reference data from its own bucket, and the service is told its name."
  }
  assert {
    condition     = join(",", [for m in output.buckets["sellntell/reference/dev"].members : "${m.sa_id}:${m.role}"]) == "sa-sellntell-dev-run:roles/storage.objectViewer"
    error_message = "Only the dev runtime account reads the reference bucket."
  }
}
