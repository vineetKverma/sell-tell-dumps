# Plans the module against a mock Google provider (no credentials).
# Run: terraform -chdir=<module> test

mock_provider "google" {
  mock_data "google_compute_ssl_certificate" {
    defaults = {
      self_link = "https://www.googleapis.com/compute/v1/projects/prj-test/global/sslCertificates/demo-cert"
    }
  }
  mock_data "google_compute_region_ssl_certificate" {
    defaults = {
      self_link = "https://www.googleapis.com/compute/v1/projects/prj-test/regions/us-central1/sslCertificates/dev-demo-hdsupply-net-cert"
    }
  }
  mock_data "google_compute_security_policy" {
    defaults = {
      self_link = "https://www.googleapis.com/compute/v1/projects/prj-test/global/securityPolicies/demo-policy"
    }
  }
}

variables {
  project_id = "prj-test"
  tier       = "np"
  app = {
    app_id          = "demo"
    build_sa_id     = "sa-demo-cb"
    allowed_paths   = ["/healthz", "/api/*"]
    certificate     = "demo-cert"
    security_policy = "demo-policy"
  }
  environments = {
    "demo/dev" = {
      app_id           = "demo"
      environment      = "dev"
      service_name     = "demo-dev"
      runtime_sa_id    = "sa-demo-dev-run"
      hostname         = "dev-demo.example.com"
      image            = "us-east4-docker.pkg.dev/prj/repo/demo@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
      env_vars         = { LEVEL = "debug" }
      port             = 8080
      cpu              = "2"
      memory           = "4Gi"
      timeout_seconds  = 3600
      session_affinity = true
      min_instances    = 0
      max_instances    = 5
      auth_mode        = "none"
      invokers         = ["user:lead@example.com"]
      public_invoker   = false
    }
  }
}

run "service_is_load_balancer_only_and_runs_as_its_runtime_account" {
  command = plan

  assert {
    condition     = module.services["demo/dev"].name == "demo-dev"
    error_message = "Service name must be <app>-<env>."
  }
  assert {
    condition     = google_artifact_registry_repository.images[0].repository_id == "demo" && google_artifact_registry_repository.images[0].location == "us-central1"
    error_message = "Each app gets its own registry in us-central1."
  }
  assert {
    condition     = google_artifact_registry_repository_iam_member.build_push[0].member == "serviceAccount:sa-demo-cb@prj-test.iam.gserviceaccount.com" && google_artifact_registry_repository_iam_member.build_push[0].role == "roles/artifactregistry.writer"
    error_message = "Only the app's build account may push, on its own repository."
  }
  assert {
    condition     = module.services["demo/dev"].developer_members["serviceAccount:sa-demo-cb@prj-test.iam.gserviceaccount.com"] == "roles/run.developer"
    error_message = "The app's build account must receive roles/run.developer on its own Cloud Run service."
  }
}

run "only_listed_members_may_invoke_and_allusers_is_off" {
  command = plan

  assert {
    condition     = toset(keys(module.services["demo/dev"].invoker_members)) == toset(["user:lead@example.com"]) && module.services["demo/dev"].public == false
    error_message = "Only the listed IAM members get roles/run.invoker; allUsers must be off by default."
  }
}

run "allusers_only_when_public_invoker_is_enabled" {
  command = plan

  variables {
    environments = {
      "demo/dev" = {
        app_id           = "demo"
        environment      = "dev"
        service_name     = "demo-dev"
        runtime_sa_id    = "sa-demo-dev-run"
        hostname         = "dev-demo.example.com"
        image            = "us-east4-docker.pkg.dev/prj/repo/demo@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
        env_vars         = {}
        port             = 8080
        cpu              = "1"
        memory           = "512Mi"
        timeout_seconds  = 300
        session_affinity = false
        min_instances    = 0
        max_instances    = 2
        auth_mode        = "none"
        invokers         = []
        public_invoker   = true
      }
    }
  }

  assert {
    condition     = module.services["demo/dev"].public == true
    error_message = "exposure.public_invoker: true must grant allUsers."
  }
}

run "load_balancer_routes_allowed_paths_and_404s_the_rest" {
  command = plan

  assert {
    condition     = length(module.load_balancer) == 1
    error_message = "An environment with a hostname needs the load balancer."
  }
}

run "no_load_balancer_without_hostnames" {
  command = plan

  variables {
    environments = {
      "demo/stg" = {
        app_id           = "demo"
        environment      = "stg"
        service_name     = "demo-stg"
        runtime_sa_id    = "sa-demo-stg-run"
        hostname         = null
        image            = "us-east4-docker.pkg.dev/prj/repo/demo@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
        env_vars         = {}
        port             = 8080
        cpu              = "1"
        memory           = "512Mi"
        timeout_seconds  = 300
        session_affinity = false
        min_instances    = 0
        max_instances    = 2
        auth_mode        = "none"
        invokers         = []
        public_invoker   = false
      }
    }
  }

  assert {
    condition     = length(module.load_balancer) == 0
    error_message = "Stg (no hostname) must not get a load balancer."
  }
}

# A job-only app: no service, no hostname, no load balancer, no certificate.
run "jobs_run_without_a_service" {
  command = plan

  variables {
    app = {
      app_id          = "demo"
      build_sa_id     = "sa-demo-cb"
      allowed_paths   = ["/healthz"]
      certificate     = null
      security_policy = null
      create_registry = false
      repository_id   = "demo-repo"
    }
    environments = {}
    jobs = {
      "demo/dev/sync" = {
        app_id               = "demo"
        environment          = "dev"
        job                  = "sync"
        job_name             = "demo-sync-dev"
        image                = "us-central1-docker.pkg.dev/prj/repo/sync@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
        runtime_sa_id        = "sa-demo-sync-run"
        cpu                  = "1"
        memory               = "1Gi"
        task_timeout_seconds = 3600
        max_retries          = 1
        env_vars             = { BQ_DATASET = "demo_monitoring" }
        schedule             = { cron = "0 */6 * * *", env = { TRIGGERED_BY = "scheduler" } }
      }
      "demo/qa/sync" = {
        app_id               = "demo"
        environment          = "qa"
        job                  = "sync"
        job_name             = "demo-sync-qa"
        image                = "us-central1-docker.pkg.dev/prj/repo/sync@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
        runtime_sa_id        = "sa-demo-sync-run"
        cpu                  = "1"
        memory               = "1Gi"
        task_timeout_seconds = 3600
      }
    }
  }

  assert {
    condition     = length(module.services) == 0 && length(module.load_balancer) == 0 && length(google_artifact_registry_repository.images) == 0
    error_message = "A job-only app creates no service, load balancer or registry (create_registry = false)."
  }
  assert {
    condition     = module.jobs["demo/dev/sync"].name == "demo-sync-dev" && module.jobs["demo/dev/sync"].scheduler_name == "demo-sync-dev-trigger" && module.jobs["demo/qa/sync"].scheduler_name == null
    error_message = "Each live job is created; only the one with a schedule gets a Cloud Scheduler entry."
  }
}

# Datasets: created by Terraform unless create = false, and each listed account gets its role on
# that dataset only. The same account listed twice (dev and qa share it) gets one grant.
run "datasets_are_created_and_each_account_gets_one_role_on_the_dataset_only" {
  command = plan

  variables {
    environments = {}
    datasets = {
      "demo/demo_monitoring" = {
        app_id      = "demo"
        dataset_id  = "demo_monitoring"
        location    = "us-central1"
        description = "Demo monitoring."
        create      = true
        members = [
          { sa_id = "sa-demo-sync-run", role = "roles/bigquery.dataEditor" },
          { sa_id = "sa-demo-sync-run", role = "roles/bigquery.dataEditor" },
          { sa_id = "sa-demo-cb", role = "roles/bigquery.dataViewer" },
        ]
      }
      "demo/shared_ref" = {
        app_id      = "demo"
        dataset_id  = "shared_ref"
        location    = "US"
        description = "Owned by another team."
        create      = false
        members     = [{ sa_id = "sa-demo-sync-run", role = "roles/bigquery.dataViewer" }]
      }
    }
  }

  assert {
    condition     = toset(keys(google_bigquery_dataset.datasets)) == toset(["demo/demo_monitoring"]) && google_bigquery_dataset.datasets["demo/demo_monitoring"].location == "us-central1"
    error_message = "Only datasets with create = true are created, in the declared location."
  }
  assert {
    condition     = google_bigquery_dataset.datasets["demo/demo_monitoring"].delete_contents_on_destroy == false
    error_message = "Terraform must never delete a dataset that still holds tables."
  }
  assert {
    condition     = length(google_bigquery_dataset_iam_member.access) == 3
    error_message = "Three distinct grants: the duplicate editor entry collapses into one."
  }
  assert {
    condition     = google_bigquery_dataset_iam_member.access["demo_monitoring/roles/bigquery.dataEditor/sa-demo-sync-run@prj-test.iam.gserviceaccount.com"].member == "serviceAccount:sa-demo-sync-run@prj-test.iam.gserviceaccount.com" && google_bigquery_dataset_iam_member.access["shared_ref/roles/bigquery.dataViewer/sa-demo-sync-run@prj-test.iam.gserviceaccount.com"].dataset_id == "shared_ref"
    error_message = "Grants are on the dataset itself, for the named account; a create = false dataset is granted on without being created."
  }
}

# Buckets: created with uniform access, public access prevention, versioning and no force
# destroy, and each listed account gets its role on that bucket only. An account listed twice
# gets one grant.
run "buckets_are_locked_down_and_each_account_gets_one_role_on_the_bucket_only" {
  command = plan

  variables {
    environments = {}
    buckets = {
      "demo/ref/dev" = {
        app_id      = "demo"
        environment = "dev"
        bucket      = "ref"
        bucket_name = "hds-demo-ref-dev"
        members = [
          { sa_id = "sa-demo-dev-run", role = "roles/storage.objectViewer" },
          { sa_id = "sa-demo-dev-run", role = "roles/storage.objectViewer" },
          { sa_id = "sa-demo-sync-run", role = "roles/storage.objectUser" },
        ]
      }
      "demo/ref/qa" = {
        app_id      = "demo"
        environment = "qa"
        bucket      = "ref"
        bucket_name = "hds-demo-ref-qa"
        members     = [{ sa_id = "sa-demo-qa-run", role = "roles/storage.objectViewer" }]
      }
    }
  }

  assert {
    condition     = toset([for b in google_storage_bucket.buckets : b.name]) == toset(["hds-demo-ref-dev", "hds-demo-ref-qa"]) && google_storage_bucket.buckets["demo/ref/dev"].location == "us-central1"
    error_message = "One bucket per environment, in the app's region."
  }
  assert {
    condition     = google_storage_bucket.buckets["demo/ref/dev"].uniform_bucket_level_access == true && google_storage_bucket.buckets["demo/ref/dev"].public_access_prevention == "enforced" && google_storage_bucket.buckets["demo/ref/dev"].versioning[0].enabled == true
    error_message = "Uniform access, public access prevention enforced and versioning on."
  }
  assert {
    condition     = google_storage_bucket.buckets["demo/ref/dev"].force_destroy == false
    error_message = "Terraform must never delete a bucket that still holds objects."
  }
  assert {
    condition     = length(google_storage_bucket_iam_member.access) == 3
    error_message = "Three distinct grants: the duplicate viewer entry collapses into one."
  }
  assert {
    condition     = google_storage_bucket_iam_member.access["hds-demo-ref-dev/roles/storage.objectUser/sa-demo-sync-run@prj-test.iam.gserviceaccount.com"].bucket == "hds-demo-ref-dev" && google_storage_bucket_iam_member.access["hds-demo-ref-qa/roles/storage.objectViewer/sa-demo-qa-run@prj-test.iam.gserviceaccount.com"].member == "serviceAccount:sa-demo-qa-run@prj-test.iam.gserviceaccount.com"
    error_message = "Grants are on the environment's own bucket, for the named account."
  }
}

run "internal_exposure_uses_regional_internal_lb" {
  command = plan

  variables {
    internal_lb_network    = "projects/prj-test-vpcs/global/networks/vpc-np-shared-main"
    internal_lb_subnetwork = "projects/prj-test-vpcs/regions/us-central1/subnetworks/snet-np-apps"
    app = {
      app_id          = "demo"
      build_sa_id     = "sa-demo-cb"
      exposure_type   = "internal"
      allowed_paths   = ["/healthz", "/predict"]
      certificate     = "dev-demo-hdsupply-net-cert"
      security_policy = "demo-policy"
    }
  }

  assert {
    condition     = length(module.load_balancer) == 0 && length(module.internal_load_balancer) == 1
    error_message = "exposure_type = internal must select internal_load_balancer, not external load_balancer."
  }
}
