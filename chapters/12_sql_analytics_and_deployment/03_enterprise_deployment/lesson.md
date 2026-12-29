# 12.03 — Enterprise deployment overview

**Concept**

## "It works in my workspace"

An engineer edits the daily job directly in production. It now differs from the code in Git, and nobody can say what changed or repeat it in another environment. How do you move a change from a laptop to production safely and repeatably?

| Editing in production | Deploying from Git |
|---|---|
| No review | Reviewed in a pull request |
| No record | Every change is a commit |
| Cannot be repeated | Same files deploy to each environment |

## The big picture

**Dev, Test, and Production** are separate places to build, check, and run. The code is the same; names and settings differ. **Declarative Automation Bundles**, formerly Databricks Asset Bundles, describe jobs, pipelines, and their settings in files next to the code.

```mermaid
flowchart LR
    D["Developer: Git branch"] --> PR["Pull request and review"] --> CI["CI: tests and bundle validate"]
    CI --> T["Deploy to Test"] --> A["Approve"] --> P["Deploy to Production"]
```

| Part | Job |
|---|---|
| **Git** | Holds the code and its history |
| **Bundle** | Describes what to deploy, and to which target |
| **CI/CD** | Runs checks and deployments automatically |
| **Service principal** | A non-human identity that deploys and runs production work |

**CI** (continuous integration) checks a change. **CD** (continuous deployment) puts it into an environment. The bundle file describes resources; the notebooks hold the logic.

## Separate the environments

A common Unity Catalog layout uses one catalog for each environment, with the same schema names.

| Environment | Catalog | Who changes it | Data |
|---|---|---|---|
| Dev | `ecomsphere_dev` | Developers | Small or sample |
| Test | `ecomsphere_test` | CI only | Realistic, no sensitive data |
| Production | `ecomsphere_prod` | CI only | Real |

Larger organizations also use a separate workspace for production.

## A bundle for the EcomSphere job

This file is an outline: it shows the shape of a bundle for the daily job. It is incomplete and won't deploy as it is: it needs your workspace address and a service principal, it has no Test target, and it lists only two of the tasks.

**Cell 01 · databricks.yml outline**

```yaml
bundle:
  name: ecomsphere

variables:
  catalog:
    description: Catalog for this environment

targets:
  dev:
    mode: development
    default: true
    variables:
      catalog: ecomsphere_dev
  prod:
    mode: production
    workspace:
      host: https://<your-workspace-address>
    variables:
      catalog: ecomsphere_prod
    run_as:
      service_principal_name: <service-principal-application-id>

resources:
  jobs:
    ecomsphere_daily:
      name: ecomsphere_daily
      tasks:
        - task_key: bronze
          notebook_task:
            notebook_path: ./notebooks/bronze/01_ingest_bronze.py
        - task_key: silver
          depends_on:
            - task_key: bronze
          notebook_task:
            notebook_path: ./notebooks/silver/02_build_silver.py
```

The project notebooks in this course name the `workspace` catalog directly. To deploy them across environments, each notebook would take the catalog as a parameter.

| Command | What it does |
|---|---|
| `databricks bundle validate` | Checks the files |
| `databricks bundle deploy -t dev` | Creates or updates the resources in the target |
| `databricks bundle run -t dev ecomsphere_daily` | Runs the deployed job |

## A change, from start to end

Silver gets a new rule that rejects a quantity above 100.

1. The developer creates a branch and changes the Silver notebook.
2. They deploy to Dev and run the job on sample data.
3. They open a pull request. A teammate reviews it.
4. CI runs tests and `bundle validate`.
5. After the merge, CI deploys to Test and runs the job.
6. After approval, CI deploys to Production with the service principal.
7. If something is wrong, revert the commit and deploy again.

Code can be rolled back this way. Data that was already written needs its own plan, such as `RESTORE`.

## Security basics

- Store tokens and passwords in a secret store, never in code or in the bundle file.
- Let CI sign in with workload identity federation where possible, so no long-lived token exists.
- Give each identity only the privileges it needs.
- Grant access to groups, not to individuals.

## Go deeper

<details>
<summary><b>Testing data code</b></summary>

| Test | Checks |
|---|---|
| Unit test | A transformation function on a few made-up rows |
| Integration test | The pipeline on sample data in Test |
| Data quality check | Live data, on every run |

Keep transformations in functions that take and return DataFrames, so that they can be tested without the whole job.

</details>

## Check your understanding

1. Why should a service principal, not a person, run production jobs?
2. What differs between the `dev` and `prod` targets?
3. Why is rolling back code not enough after a bad load?

## FAQ

<details>
<summary><b>Can I try this on Free Edition?</b></summary>

You can use Git folders and separate catalogs to practise. A real multi-environment setup with service principals needs a paid workspace.

</details>

## References

- [Declarative Automation Bundles](https://docs.databricks.com/aws/en/dev-tools/bundles/)
- [CI/CD on Databricks](https://docs.databricks.com/aws/en/dev-tools/ci-cd/)
- [Service principals](https://docs.databricks.com/aws/en/admin/users-groups/service-principals)
