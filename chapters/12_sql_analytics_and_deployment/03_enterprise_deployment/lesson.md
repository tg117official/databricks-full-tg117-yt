# 12.03 — Enterprise deployment overview

**Concept**

## How does a new Silver rule reach production?

EcomSphere wants to reject quantities above **100**. If an engineer edits the production notebook directly, the job can differ from the code in Git. How can the team test, approve and repeat the change?

This is a design walkthrough. You do not need a production workspace to follow it.

```mermaid
flowchart TD
    A["Dev · change Silver in Git"] --> B["Review and CI checks"]
    B --> D["Test · deploy and run"]
    D --> E{"Approved?"}
    E -->|Yes| F["Deploy to Production"]
    E -->|No| G["Revise in Dev"]
```

## What moves between environments?

| Component | Responsibility |
|---|---|
| Git | Keeps the notebook change and its review history |
| Declarative Automation Bundles | Describe jobs, pipelines and target settings in files alongside the code. The former name was Databricks Asset Bundles. |
| Continuous integration (CI) | Tests the rule and validates the bundle |
| Continuous delivery (CD) | Deploys the reviewed revision to Test and, after approval, Production |
| Service principal | Gives automation a non-human identity. The deployment identity updates resources. The job’s `run_as` identity needs access to the data. |

The notebook holds the rule. The bundle describes how to deploy and run the job.

## Separate the environments

A common Unity Catalog layout uses one catalog for each environment, with the same schema names.

| Environment | Catalog | Who changes it | Data |
|---|---|---|---|
| Dev | `ecomsphere_dev` | Developers | Small or sample |
| Test | `ecomsphere_test` | Deployment automation | Realistic, no sensitive data |
| Production | `ecomsphere_prod` | Deployment automation | Real |

Larger organizations also use a separate workspace for production.

## A bundle for the EcomSphere job

<details>
<summary><b>Illustrative YAML and CLI commands · incomplete example</b></summary>

This outline cannot deploy as written. It needs a workspace address and service principal, omits the Test target and lists only two tasks.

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

</details>

## Follow the rule into production

1. Change the Silver notebook on a branch. Deploy to Dev and test both sides of the rule. A quantity of **100** should pass this check and **101** should fail.
2. Open a pull request. A teammate reviews it while CI runs tests and `bundle validate`.
3. After the merge, deploy to Test and run the job. Check that rejected lines have a reason.
4. After approval, deploy the same revision to Production. The job runs with its configured identity.
5. If the change is wrong, revert the commit and deploy again.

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

---

[Return to the course map](../../../README.md) · [Open the EcomSphere project](../../../projects/ecomsphere/README.md)
