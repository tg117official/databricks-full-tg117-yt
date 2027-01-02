# 11.03 — Enterprise deployment overview

**Concept**

## How a change reaches production

A notebook accepts readings above 100 by mistake. You fix it in your own copy. The job still uses the old copy. If you edit the live job by hand, the next release could undo your fix.

**Deployment** is the process of putting a chosen version of the code and its settings into an environment. You want the version you tested to be the version that runs for everyone.

## Three places to run the same code

| Environment | What happens here | Example catalog |
|---|---|---|
| Development (Dev) | You try the change on a few sample rows | `sensor_dev` |
| Test | A job checks the change with realistic sample data | `sensor_test` |
| Production (Prod) | The approved job processes real readings | `sensor_prod` |

In each catalog you can use the same schema and table names. Separate permissions keep a test run from writing to production. Some teams also use a separate production workspace.

## Follow one change

**Git** records versions of your files. In a Databricks **Git folder**, work on a branch so you can try a change separately. Save it as a commit and ask a teammate to review it.

**Continuous integration (CI)** runs checks on the change. **Continuous delivery (CD)** moves the reviewed version into each environment when the checks and approvals are in place.

```mermaid
flowchart TD
    B["Dev · Git review"] --> C["CI · run tests"]
    C -->|Pass| D["Test · deploy and run"]
    C -->|Fail| R["Revise in Dev"]
    D --> E["Approved?"]
    E -->|Yes| F["Prod · same version"]
    E -->|No| R
    style F fill:#d6f1e9,stroke:#20776c,color:#12344b
    style R fill:#fce3da,stroke:#b05a3a,color:#7d301a
```

For our rule, **99 and 100 should pass**. **101 should fail**. Testing 100 catches a common mistake. A condition that rejects `>= 100` also rejects the last valid reading.

## What moves with the code?

A **Declarative Automation Bundle** keeps notebooks or scripts together with files that describe the jobs and pipelines to deploy. You may also see the older name **Databricks Asset Bundles**.

A **target** holds the settings for one environment. The same job can read a different folder and write to a different catalog for each target.

```mermaid
flowchart TD
    A["One reviewed version<br/>Notebook + job definition"] --> B["Dev settings"]
    A --> C["Test settings"]
    A --> D["Prod settings"]
    B --> E["sensor_dev<br/>Sample folder"]
    C --> F["sensor_test<br/>Test folder"]
    D --> G["sensor_prod<br/>Live folder"]
    style G fill:#e2edfa,stroke:#37648a,color:#12344b
```

The deployment updates code and settings. Each environment keeps its own data. A job can pass the target catalog to the notebook as a parameter.

<details>
<summary><b>Compare three targets in databricks.yml</b></summary>

This example shows just the catalog variable. A full bundle also contains the job definition and workspace settings.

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

## Who needs access?

A **service principal** is an identity an application can use to do work. A team can give one identity permission to deploy a job and another permission to run it. The job’s **Run as** setting chooses the identity that runs its tasks.

```mermaid
flowchart TD
    A["Deployment identity"] --> B["Create or update the job"]
    C["Run as identity"] --> D["Read inputs and write results"]
```

A deployment can succeed and a run can still fail. If the job starts but cannot write its table, check the **Run as** identity and its catalog permissions. Give each identity only the access its work requires. Store credentials outside Git.

**One last check** · After the first production run, check which revision was deployed, which catalog received the results and whether 100 was accepted while 101 was rejected.

## References

- [Run identity for bundles](https://docs.databricks.com/aws/en/dev-tools/bundles/run-as)
- [Declarative Automation Bundles](https://docs.databricks.com/aws/en/dev-tools/bundles/)
- [CI/CD on Databricks](https://docs.databricks.com/aws/en/dev-tools/ci-cd/)
- [Service principals](https://docs.databricks.com/aws/en/admin/users-groups/service-principals)

---

[Course map](../../../README.md) · **Next** · [12.01 — CedarCart setup and Bronze ingestion](../../12_medallion_architecture/01_architecture_and_bronze/lesson.md)
