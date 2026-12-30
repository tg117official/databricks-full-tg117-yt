# 11.03 — Enterprise deployment overview

**Concept**

## How do you know which code is running?

Someone changes a notebook directly in production. A week later the next deployment replaces that edit. How could you keep a record of the change, test it and release exactly the version you reviewed?

Use a **Git folder** to work on a branch in Databricks. Commit the change and request review in your Git provider. A release can then refer to that specific revision. Follow the diagram without creating any paid resources.

```mermaid
flowchart TD
    A["Dev · change code in Git"] --> B["Review and CI checks"]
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
| Continuous integration (CI) | Tests the code and validates the bundle |
| Continuous delivery (CD) | Deploys the reviewed revision to Test and, after approval, Production |
| Service principal | Gives automation a non-human identity. The deployment identity updates resources. The job’s `run_as` identity needs access to the data. |

The notebook holds the code. The bundle describes how to deploy and run the job.

## Separate the environments

A common Unity Catalog layout uses one catalog for each environment, with the same schema names.

| Environment | Catalog | Who changes it | Data |
|---|---|---|---|
| Dev | `sensor_dev` | Developers | Small or sample |
| Test | `sensor_test` | Deployment automation | Realistic, no sensitive data |
| Production | `sensor_prod` | Deployment automation | Real |

Larger organizations also use a separate workspace for production.

## What does a deployment change?

A **Declarative Automation Bundle** keeps the job definition and its code together. Each target supplies environment settings. Here is a shortened example showing only how a catalog changes.

<details>
<summary><b>Compare three targets in databricks.yml</b></summary>

This fragment leaves out the job definition and workspace settings. A job can pass the catalog variable into its notebook as a parameter.

```yaml
bundle:
  name: sensor_checks
variables:
  catalog:
    description: Destination catalog
targets:
  dev:
    variables:
      catalog: sensor_dev
  test:
    variables:
      catalog: sensor_test
  prod:
    variables:
      catalog: sensor_prod
```

</details>

Suppose a change rejects readings above 100. Keep the revision fixed as it moves through these checks.

| Stage | Evidence to inspect |
|---|---|
| Dev | Tests accept 99 and 100 and reject 101 |
| CI | The tests pass and the bundle configuration validates |
| Test | Deploy the revision and run it on sample data. Check the rows in `sensor_test` |
| Production | Approve the same revision, deploy it and monitor its first run |

## Who needs access?

```mermaid
flowchart TD
    A["Deployment identity"] --> B["Create or update the job"]
    C["Run as identity"] --> D["Read inputs and write results"]
```

A deployment can succeed and a run can still fail. If the job starts but cannot write its table, check the **Run as** identity and its catalog permissions. Give each identity only the access its work requires. Store credentials outside Git.

## References

- [Declarative Automation Bundles](https://docs.databricks.com/aws/en/dev-tools/bundles/)
- [CI/CD on Databricks](https://docs.databricks.com/aws/en/dev-tools/ci-cd/)
- [Service principals](https://docs.databricks.com/aws/en/admin/users-groups/service-principals)

---

[Course map](../../../README.md) · **Next** · [12.01 — CedarCart setup and Bronze ingestion](../../12_medallion_architecture/01_architecture_and_bronze/lesson.md)
