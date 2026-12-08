"""Every app definition (apps/<app>/app.yaml) matches apps/app.schema.json, and every
release file (release.np.yaml: dev, qa; release.prod.yaml: stg, prod) pins images by digest
for environments that exist."""

import json
import re

import jsonschema
import pytest
import yaml

from conftest import REPO_ROOT

APPS_DIR = REPO_ROOT / "apps"
SCHEMA = json.loads((APPS_DIR / "app.schema.json").read_text(encoding="utf-8"))
APP_FILES = sorted(APPS_DIR.glob("*/app.yaml"))
IDS = [p.parent.name for p in APP_FILES]
TIER_ENVS = {"np": {"dev", "qa"}, "prod": {"stg", "prod"}}
DIGEST_RE = re.compile(r"^[a-z0-9-]+-docker\.pkg\.dev/[a-z0-9-]+/[a-z0-9-]+/[a-z0-9._/-]+@sha256:[0-9a-f]{64}$")


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_apps_found():
    assert APP_FILES, "expected at least apps/sell-n-tell/app.yaml"


@pytest.mark.parametrize("path", APP_FILES, ids=IDS)
def test_app_matches_schema(path):
    jsonschema.validate(load(path), SCHEMA)


def test_there_is_no_release_file_without_a_tier():
    """Terraform reads only release.np.yaml and release.prod.yaml; a plain release.yaml would be ignored."""
    plain = sorted(str(p.relative_to(REPO_ROOT)) for p in APPS_DIR.glob("*/release.yaml"))
    assert not plain, f"rename to release.np.yaml (dev, qa) or release.prod.yaml (stg, prod): {plain}"


@pytest.mark.parametrize("path", APP_FILES, ids=IDS)
def test_release_files_pin_digests_and_keep_to_their_tier(path):
    app = load(path)
    release = {}
    job_release = {}  # (job, env) -> image, from the `jobs:` map of each release file
    for tier, tier_envs in TIER_ENVS.items():
        release_file = path.parent / f"release.{tier}.yaml"
        entries = (load(release_file) or {}) if release_file.exists() else {}
        jobs = entries.pop("jobs", None) or {}
        for env, image in entries.items():
            assert env in tier_envs, f"{release_file}: '{env}' belongs to the other tier; {tier} holds {sorted(tier_envs)}"
            assert env in app["environments"], f"{release_file}: '{env}' is not an environment of {app['id']}"
            assert DIGEST_RE.fullmatch(image), f"{release_file}: {env} must be pinned by digest, got {image!r}"
        for job, by_env in jobs.items():
            assert job in app.get("jobs", {}), f"{release_file}: job '{job}' is not defined under `jobs` in app.yaml"
            for env, image in by_env.items():
                assert env in tier_envs, f"{release_file}: jobs.{job}.{env} belongs to the other tier; {tier} holds {sorted(tier_envs)}"
                assert job in app["environments"].get(env, {}).get("jobs", {}), f"{release_file}: '{env}' does not list job '{job}'"
                assert DIGEST_RE.fullmatch(image), f"{release_file}: jobs.{job}.{env} must be pinned by digest, got {image!r}"
                job_release[(job, env)] = image
        release.update(entries)
    for env, conf in app["environments"].items():
        if conf["stage"] == "live":
            assert env in release, f"{path.parent}: live environment '{env}' needs an image in its tier's release file"
        for job, job_conf in conf.get("jobs", {}).items():
            if job_conf["stage"] == "live":
                assert (job, env) in job_release, f"{path.parent}: live job '{job}' in '{env}' needs an image under `jobs.{job}.{env}` in its tier's release file"


@pytest.mark.parametrize("path", APP_FILES, ids=IDS)
def test_environments_only_list_jobs_the_app_defines(path):
    app = load(path)
    defined = set(app.get("jobs", {}))
    for env, conf in app["environments"].items():
        unknown = set(conf.get("jobs", {})) - defined
        assert not unknown, f"{path}: environment '{env}' lists jobs that are not defined under `jobs`: {sorted(unknown)}"


@pytest.mark.parametrize("path", APP_FILES, ids=IDS)
def test_prod_is_live_only_with_entra(path):
    app = load(path)
    if app["environments"].get("prod", {}).get("stage") == "live":
        assert app["auth"]["mode"] == "entra", "prod cannot go live until the app validates Entra ID tokens"


def test_schema_rejects_project_wide_secret_access():
    app = load(APP_FILES[0])
    app["service"]["runtime_roles"] = ["roles/secretmanager.secretAccessor"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app, SCHEMA)


@pytest.mark.parametrize("member", ["allUsers", "allAuthenticatedUsers", "someone@hdsupply.com"])
def test_schema_rejects_invokers_that_are_not_typed_members(member):
    """allUsers goes through environments.<env>.public_invoker (needs a Cloud Governance exception), not the list."""
    app = load(APP_FILES[0])
    # An app that is not live yet may have no tier config, so create a valid one to attach the
    # invalid invoker to: only the invoker can make the schema reject it.
    tier = app["tiers"].setdefault("np", {"certificate": "cert", "security_policy": "policy"})
    tier["invokers"] = [member]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app, SCHEMA)


def test_schema_rejects_unknown_environment():
    app = load(APP_FILES[0])
    app["environments"]["uat"] = {"stage": "none"}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app, SCHEMA)


def test_schema_allows_global_and_environment_secrets():
    app = load(APP_FILES[0])
    app["service"]["secrets"] = {"TEAMS_BOT_SECRETS": "sec-teams-bot:latest"}
    app["environments"]["dev"]["secrets"] = {
        "TEAMS_BOT_SECRETS": "sec-teams-bot-dev:latest",
        "EXTRA_SECRET": "sec-extra",
    }
    jsonschema.validate(app, SCHEMA)


@pytest.mark.parametrize("bad_secret", ["has spaces", "invalid/char", "sec:latest:extra"])
def test_schema_rejects_invalid_secret_reference(bad_secret):
    app = load(APP_FILES[0])
    app["service"]["secrets"] = {"TEAMS_BOT_SECRETS": bad_secret}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app, SCHEMA)


def test_schema_allows_custom_service_accounts_and_registry_flags():
    app = load(APP_FILES[0])
    app["service"]["service_account"] = "sa-teams-bot-run"
    app["service"]["build_service_account"] = "sa-teams-bot-cb"
    app["service"]["create_service_accounts"] = False
    app["service"]["create_registry"] = False
    app["environments"]["dev"]["service_account"] = "sa-teams-bot-dev-run@prj-hds-np-data.iam.gserviceaccount.com"
    jsonschema.validate(app, SCHEMA)


@pytest.mark.parametrize("bad_sa", ["has spaces", "sa@invalid", "UppercaseSA", "sa/bad"])
def test_schema_rejects_invalid_service_account(bad_sa):
    app = load(APP_FILES[0])
    app["service"]["service_account"] = bad_sa
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app, SCHEMA)


JOB = {
    "cpu": "1",
    "memory": "1Gi",
    "task_timeout_seconds": 3600,
    "max_retries": 1,
    "service_account": "sa-demo-sync-run",
    "runtime_roles": ["roles/aiplatform.viewer", "roles/bigquery.jobUser"],
    "env": {"BQ_DATASET": "demo_monitoring"},
    "schedule": {"cron": "0 */6 * * *", "time_zone": "Etc/UTC", "env": {"TRIGGERED_BY": "scheduler"}},
}


def app_with_job(job=None):
    app = load(APP_FILES[0])
    app["jobs"] = {"sync": {**JOB, **(job or {})}}
    return app


def test_schema_allows_a_scheduled_job_and_a_job_only_environment():
    app = app_with_job()
    app["environments"]["dev"] = {"stage": "none", "jobs": {"sync": {"stage": "live", "job_name": "demo-sync-dev", "schedule": {"paused": True}}}}
    jsonschema.validate(app, SCHEMA)


@pytest.mark.parametrize("name", ["sa-mlops-sync", "UpperCase-run", "sa-x/run", "has spaces-run"])
def test_schema_rejects_a_job_account_the_access_stack_would_refuse(name):
    """The access stack only accepts runtime accounts named sa-<name>-run, so catch it here, not at apply."""
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app_with_job({"service_account": name}), SCHEMA)


def test_schema_rejects_project_wide_secret_access_for_a_job():
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app_with_job({"runtime_roles": ["roles/secretmanager.secretAccessor"]}), SCHEMA)


@pytest.mark.parametrize("cron", ["every day", "0 */6 * *", "0 */6 * * * *"])
def test_schema_rejects_a_cron_that_is_not_five_fields(cron):
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app_with_job({"schedule": {"cron": cron}}), SCHEMA)


def app_with_dataset(dataset=None):
    app = load(APP_FILES[0])
    app["datasets"] = {"demo_monitoring": {"location": "us-central1", "access": [{"principal": "job:sync", "role": "roles/bigquery.dataEditor"}], **(dataset or {})}}
    return app


def test_schema_allows_datasets_with_all_three_principals():
    app = app_with_dataset(
        {
            "create": False,
            "access": [
                {"principal": "job:sync", "role": "roles/bigquery.dataEditor"},
                {"principal": "service", "role": "roles/bigquery.dataViewer"},
                {"principal": "build", "role": "roles/bigquery.dataViewer"},
            ],
        }
    )
    jsonschema.validate(app, SCHEMA)


@pytest.mark.parametrize("name", ["has-dash", "has space", "a.b", ""])
def test_schema_rejects_a_bad_dataset_id(name):
    app = app_with_dataset()
    app["datasets"][name] = app["datasets"].pop("demo_monitoring")
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app, SCHEMA)


@pytest.mark.parametrize("role", ["roles/bigquery.dataOwner", "roles/bigquery.admin", "roles/editor", "roles/bigquery.jobUser"])
def test_schema_offers_only_viewer_and_editor_on_a_dataset(role):
    """dataOwner and admin can change the dataset's own access list, so an app file cannot hand them out."""
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app_with_dataset({"access": [{"principal": "service", "role": role}]}), SCHEMA)


@pytest.mark.parametrize("principal", ["someone@hdsupply.com", "job:", "job:Sync", "all", "user:x"])
def test_schema_rejects_a_dataset_principal_that_is_not_service_build_or_job(principal):
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app_with_dataset({"access": [{"principal": principal, "role": "roles/bigquery.dataViewer"}]}), SCHEMA)


def test_schema_requires_a_dataset_location():
    app = app_with_dataset()
    del app["datasets"]["demo_monitoring"]["location"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app, SCHEMA)


@pytest.mark.parametrize("path", APP_FILES, ids=IDS)
def test_dataset_job_principals_name_jobs_the_app_defines(path):
    app = load(path)
    defined = set(app.get("jobs", {}))
    for name, dataset in app.get("datasets", {}).items():
        for access in dataset.get("access", []):
            if access["principal"].startswith("job:"):
                job = access["principal"].removeprefix("job:")
                assert job in defined, f"{path}: dataset '{name}' grants job '{job}', which is not defined under `jobs`"


def app_with_bucket(bucket=None):
    app = load(APP_FILES[0])
    app["buckets"] = {"ref": {"access": [{"principal": "service", "role": "roles/storage.objectViewer"}], **(bucket or {})}}
    return app


def test_schema_allows_buckets_with_all_three_principals():
    app = app_with_bucket(
        {
            "access": [
                {"principal": "service", "role": "roles/storage.objectViewer"},
                {"principal": "build", "role": "roles/storage.objectViewer"},
                {"principal": "job:sync", "role": "roles/storage.objectUser"},
            ],
        }
    )
    jsonschema.validate(app, SCHEMA)


@pytest.mark.parametrize("name", ["Ref", "has_underscore", "has-dash", "r", "a" * 21, "9ref", ""])
def test_schema_rejects_a_bad_bucket_key(name):
    """The key is part of the bucket name hds-<app>-<key>-<env>: short, lowercase, no separators."""
    app = app_with_bucket()
    app["buckets"][name] = app["buckets"].pop("ref")
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app, SCHEMA)


@pytest.mark.parametrize("role", ["roles/storage.admin", "roles/storage.objectAdmin", "roles/storage.legacyBucketOwner", "roles/editor"])
def test_schema_offers_only_object_viewer_and_user_on_a_bucket(role):
    """Admin roles can change the bucket's own access, so an app file cannot hand them out."""
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app_with_bucket({"access": [{"principal": "service", "role": role}]}), SCHEMA)


@pytest.mark.parametrize("principal", ["someone@hdsupply.com", "job:", "job:Sync", "all", "user:x", "group:x@hdsupply.com"])
def test_schema_rejects_a_bucket_principal_that_is_not_service_build_or_job(principal):
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app_with_bucket({"access": [{"principal": principal, "role": "roles/storage.objectViewer"}]}), SCHEMA)


def test_schema_has_no_bucket_settings_that_would_loosen_it():
    """Location, versioning, public access and deletion are fixed by the module, not per app."""
    for setting in ({"location": "US"}, {"versioning": False}, {"force_destroy": True}, {"public": True}):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(app_with_bucket(setting), SCHEMA)


@pytest.mark.parametrize("path", APP_FILES, ids=IDS)
def test_bucket_job_principals_name_jobs_the_app_defines(path):
    app = load(path)
    defined = set(app.get("jobs", {}))
    for name, bucket in app.get("buckets", {}).items():
        for access in bucket.get("access", []):
            if access["principal"].startswith("job:"):
                job = access["principal"].removeprefix("job:")
                assert job in defined, f"{path}: bucket '{name}' grants job '{job}', which is not defined under `jobs`"


@pytest.mark.parametrize("path", APP_FILES, ids=IDS)
def test_bucket_names_fit_in_63_characters(path):
    app = load(path)
    prefix = app["id"] if app["id"].startswith("hds-") else f"hds-{app['id']}"
    for name in app.get("buckets", {}):
        for env in app["environments"]:
            bucket = f"{prefix}-{name}-{env}"
            assert len(bucket) <= 63, f"{path}: bucket name {bucket} is over 63 characters"


def test_schema_requires_a_stage_for_an_environment_job():
    app = app_with_job()
    app["environments"]["dev"] = {"stage": "none", "jobs": {"sync": {}}}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app, SCHEMA)


def test_schema_allows_vpc_ingress_and_cloudsql():
    app = load(APP_FILES[0])
    app["service"]["ingress"] = "INGRESS_TRAFFIC_ALL"
    app["service"]["vpc_access"] = {
        "enabled": True,
        "connector": "projects/prj-hds-np-vpcs/locations/us-central1/connectors/np-sva-us-central1-1",
        "egress": "PRIVATE_RANGES_ONLY",
    }
    app["service"]["cloud_sql_instances"] = ["prj-hds-np-data:us-central1:sql-analyst-agent-np"]
    jsonschema.validate(app, SCHEMA)


@pytest.mark.parametrize("exposure_type", ["external", "internal"])
def test_schema_allows_external_and_internal_exposure(exposure_type):
    app = load(APP_FILES[0])
    app["exposure"]["type"] = exposure_type
    jsonschema.validate(app, SCHEMA)


def test_schema_rejects_unknown_exposure_type():
    app = load(APP_FILES[0])
    app["exposure"]["type"] = "public"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(app, SCHEMA)
