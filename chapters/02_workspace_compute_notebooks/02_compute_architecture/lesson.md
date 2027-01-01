# 02.02 — Compute architecture

## What runs your code?

A notebook saves your code. A table stores your data. When you ask for a total, something has to read the rows, add the values and return the answer.

**Compute** is the processing power and memory that do this work. You can stop the compute and still keep the saved notebook and table.

![A notebook uses interactive compute, a scheduled Python task uses jobs compute, a table refresh uses pipeline compute, and a dashboard query uses a SQL warehouse.](assets/compute-by-task.svg)

The **workload** is the work you want to run. **Serverless** and **classic** describe how the machines are managed. A scheduled job and an interactive notebook can both use serverless compute.

## Who manages the machines?

With **serverless compute**, Databricks starts the machines, chooses their size and adjusts capacity as demand changes. You choose what to run. Databricks manages the servers.

With **classic compute**, your team configures a **cluster**. A cluster can use one virtual machine (VM) or several machines working together. The environment where these machines process your data is the **compute plane**.

![Azure Databricks sends work to the serverless compute plane managed by Databricks or to classic compute in your Azure subscription. Both can access a saved table with the right permissions.](assets/azure-compute-planes.svg)

| Decision | Serverless compute | Classic compute |
|---|---|---|
| Which machines run the code? | Databricks selects them | Your team chooses machine types within workspace rules |
| How does capacity change? | Databricks scales it automatically | Choose a fixed worker count or set a range for autoscaling |
| Which software runs Spark? | Databricks manages the runtime | Choose a supported Databricks Runtime version |
| When does it make sense? | You want to run supported code with little setup | You need a specific runtime, machine type or cluster setting |

**Databricks Runtime** is the software installed on a cluster. It includes Apache Spark and libraries for working with data. **LTS** means long-term support.

## What changes between Free Edition and paid workspaces?

Free Edition uses serverless compute and has usage quotas. A paid workspace can offer both serverless and classic resources. Your cloud region, workspace settings, permissions and compute policies determine which options you see.

| Workload | Free Edition | Paid workspace, including Azure Databricks |
|---|---|---|
| Interactive notebooks | Serverless, with limits on size and usage | Serverless or classic all-purpose compute |
| Lakeflow Jobs | Serverless, up to 5 job tasks running at once per account | Serverless or classic jobs compute for supported tasks |
| Lakeflow Spark Declarative Pipelines | Serverless, one active pipeline per pipeline type | Serverless or classic pipeline compute |
| SQL queries and dashboards | One serverless SQL warehouse, size `2X-Small` | Serverless, Pro or Classic SQL warehouses with configurable capacity |
| Custom Spark clusters | Unavailable | Configurable machine types, runtimes and scaling, subject to policy |

A paid workspace can still use serverless compute. For a notebook that needs the R language or Spark’s low-level RDD interface, a compatible classic cluster gives you those options.

## Why use separate compute for a notebook and a job?

Suppose you write a Python notebook and run its cells several times while you work. Tomorrow, the same notebook needs to run once at 6 AM.

The code can stay the same. **How long you need the machines** changes.

![Classic all-purpose compute can stay ready between commands. A classic jobs cluster shared by two tasks terminates after the last task finishes.](assets/classic-compute-lifetime.svg)

- **All-purpose compute** supports interactive work. You can run a cell, inspect the result and run another cell on the same cluster. Auto-termination stops the cluster after a period of inactivity.
- **Jobs compute** supports automated runs. Several tasks in one run can share a classic jobs cluster. It starts when the first of those tasks needs it and terminates after the last one finishes.
- **Pipeline compute** refreshes tables and views defined in a pipeline. The pipeline works out which datasets depend on others and manages the update.

A **Lakeflow Job** coordinates tasks. Each task can use the compute that suits it.

```mermaid
flowchart TD
    J["One scheduled job"] --> N["Python notebook task"]
    J --> P["Pipeline task"]
    J --> Q["SQL task"]
    N --> A["Jobs compute"]
    P --> B["Pipeline compute"]
    Q --> C["SQL warehouse"]
```

For example, the SQL task can use a Serverless or Pro SQL warehouse. A pipeline task uses the settings saved with that pipeline. A notebook task can also use an existing classic all-purpose cluster, though jobs compute is generally a better fit for scheduled runs.

<details>
<summary><b>What can reduce startup time or idle costs?</b></summary>

An **instance pool** keeps virtual machines ready for classic clusters. A cluster can start faster when the pool has spare machines. Your cloud provider can still charge for idle machines in the pool.

**Autoscaling** changes the number of workers while a cluster is running. **Auto-termination** stops an idle cluster. They solve different problems.

For supported serverless jobs and pipelines, **Standard** performance mode can reduce cost when the work can wait a little longer. **Performance optimized** prioritizes faster results.

Databricks measures compute usage in **Databricks units (DBUs)**. Classic clusters can also incur separate cloud charges for virtual machines.

</details>

## What is a SQL warehouse?

A **SQL warehouse** runs SQL queries. A SQL editor, a SQL-only notebook and a dashboard can all send queries to the same warehouse.

```mermaid
flowchart TD
    E["SQL Editor"] --> W["SQL warehouse"]
    N["SQL notebook"] --> W
    D["Dashboard"] --> W
    W -->|Reads| T["Saved tables"]
```

The warehouse supplies the processing power. The saved tables remain in storage when the warehouse stops.

| Warehouse type | When it fits | How it handles queries |
|---|---|---|
| **Serverless** | Dashboards and analysis with changing demand | Intelligent Workload Management adjusts how competing queries use capacity |
| **Pro** | Serverless is unavailable or the network needs a custom setup | Runs in your cloud account and uses Predictive IO to speed up reads |
| **Classic** | Basic SQL analysis when the other choices are unavailable | Runs in your cloud account with the core SQL engine |

All three support **Photon**, the Databricks execution engine that speeds up supported queries. Serverless and Pro also support **Predictive IO**, which reduces the work needed to read data.

**Lakehouse Real-Time** is a specialized serverless SQL warehouse in Public Preview. It targets many simultaneous read queries that need a response in less than a second. Availability varies by workspace and region.

## How does Spark divide the work?

Imagine counting rows in four parts of a dataset. Spark calls each part a **partition**. Spark divides the calculation into **stages**. A stage is a set of tasks that can run in parallel. In the counting stage, each task handles one partition.

![The driver schedules four tasks. Two worker machines each host an executor. Each executor handles two partitions in this example.](assets/spark-driver-workers.svg)

| Term | What it does |
|---|---|
| **Driver** | Plans the work and schedules tasks |
| **Worker** | Provides a machine with CPU and memory |
| **Executor** | Runs on a worker and processes tasks |
| **Task** | Processes one partition in a stage |

If the workers can run only two tasks at a time, Spark runs the four tasks in pairs. It then combines the partial counts to get one total.

### Which cluster settings matter?

| Choice | First option | Second option |
|---|---|---|
| Machine layout | **Single node** runs Spark locally on one machine for small workloads | **Multi-node** uses a driver and worker machines for distributed processing |
| Access mode | **Standard** lets multiple users share compute with isolation | **Dedicated** assigns compute to one user or group |
| Worker count | **Fixed size** keeps a set number of workers | **Autoscaling** adjusts the count within a range |

These are separate decisions. A multi-node cluster can be dedicated to one team. The word *dedicated* describes who can use it.

<details>
<summary><b>What runs machine learning models, applications and databases?</b></summary>

Some Databricks services manage their own compute. A **GPU** is a processor that can perform many calculations at once. It can help train large models. An **endpoint** is an address an application can call to request a result.

| Work | Compute or service | Free Edition |
|---|---|---|
| Train or fine-tune a model | **AI Runtime** supplies serverless GPUs. Supported paid workspaces can also use classic GPU clusters with Databricks Runtime ML | Limited AI Runtime access after eligible account verification |
| Request a prediction from a trained model | **Model Serving** runs the model behind an endpoint using CPU or GPU resources | Limited endpoints, no GPU serving |
| Run a web application | **Databricks Apps** hosts the application on serverless infrastructure | Up to three apps per account, with a time limit per start |
| Search an index for related content | **AI Search** uses a search endpoint | One endpoint with one search unit |
| Run a PostgreSQL application database | **Lakebase** provides database compute that can scale down to zero when idle | One project per account |

Training changes a model. Serving uses the trained model to answer requests. Access to GPUs for training does not automatically give you a GPU serving endpoint.

</details>

## Which compute would you choose?

| If you need to… | Start with… | Why |
|---|---|---|
| Explore a table using Python | Serverless notebook compute | You can work interactively without choosing machines |
| Run that notebook every morning | Serverless jobs compute | The run starts on schedule without keeping a development cluster active |
| Run a task that requires a specific Spark runtime | Classic jobs compute | You can select the required supported version |
| Keep several related tables up to date | Pipeline compute | The pipeline manages dependencies and refreshes |
| Serve SQL queries from a dashboard | A serverless SQL warehouse | It handles changing query demand |

## References

- [Databricks compute](https://docs.databricks.com/aws/en/compute/) · [Free Edition limits](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)
- [Choosing compute in Azure Databricks](https://learn.microsoft.com/en-us/azure/databricks/compute/choose-compute) · [Compute planes](https://learn.microsoft.com/en-us/azure/databricks/getting-started/high-level-architecture)
- [Classic compute settings](https://docs.databricks.com/aws/en/compute/configure) · [Spark cluster architecture](https://spark.apache.org/docs/latest/cluster-overview.html) · [Instance pools](https://docs.databricks.com/aws/en/compute/pools)
- [Compute for job tasks](https://docs.databricks.com/aws/en/jobs/compute) · [SQL warehouse types](https://learn.microsoft.com/en-us/azure/databricks/compute/sql-warehouse/warehouse-types)
- [AI Runtime](https://docs.databricks.com/aws/en/machine-learning/ai-runtime/) · [Model Serving](https://docs.databricks.com/aws/en/machine-learning/model-serving/) · [Apps](https://docs.databricks.com/aws/en/dev-tools/databricks-apps) · [AI Search](https://docs.databricks.com/aws/en/ai-search/ai-search) · [Lakebase](https://docs.databricks.com/aws/en/oltp/projects/architecture)

---

[Course map](../../../README.md) · **Next** · [02.03 — Working with notebooks](../03_working_with_notebooks/lesson.md)
