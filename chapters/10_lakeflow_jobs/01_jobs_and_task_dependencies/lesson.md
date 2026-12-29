# 10.01 — Jobs and task dependencies

**Free Edition**

## Four notebooks, run by hand

Every morning someone runs Bronze, Silver, Gold, and a check, in order. One day Gold runs before Silver finishes, and the report misses the new rows. How do you run the four steps in the right order, without anyone clicking?

| By hand | As a job |
|---|---|
| A person remembers the order | The order is part of the job |
| A failed step may be missed | Later steps don't run |

## The big picture

A **job** is a set of **tasks** with dependencies. The dependencies form a **DAG**, a graph with arrows and no loops. A task runs when the tasks it depends on have succeeded. Tasks without a dependency between them can run in **parallel**.

```mermaid
flowchart LR
    B["bronze"] --> S["silver"] --> G["gold"]
    G --> Q["check_quality"]
    G --> R["check_revenue"]
```

| Term | Meaning |
|---|---|
| **Task** | One step: a notebook, SQL, pipeline, script, or another job |
| **Run** | One execution of the job |
| **Depends on** | The tasks that must finish first |

A job has tasks; each time it runs is a **run**, and a retried task has more than one **attempt**. Tasks that could run in parallel may not start at exactly the same moment.

## What you need

- A Databricks Free Edition workspace. It allows up to 5 tasks running at the same time.
- The EcomSphere tables from Chapter 06. Run 06.01 first, including its file uploads.
- Five project notebooks: [01_ingest_bronze.py](../../../projects/ecomsphere/notebooks/bronze/01_ingest_bronze.py), [02_build_silver.py](../../../projects/ecomsphere/notebooks/silver/02_build_silver.py), [03_build_gold.py](../../../projects/ecomsphere/notebooks/gold/03_build_gold.py), [10_check_quality.py](../../../projects/ecomsphere/orchestration/10_check_quality.py), and [11_check_revenue.py](../../../projects/ecomsphere/orchestration/11_check_revenue.py).

---

## Exercise

### Step 1 — Import the notebooks

**Work in** · Workspace browser

A job runs notebooks that are saved in the workspace.

1. Download the five files listed above from this repository.
2. In the left sidebar, click **Workspace**, open your user folder, and create a folder named `ecomsphere_job`.
3. Open the menu at the top right of the folder, choose **Import**, and select the five files.

**Expected:** five notebooks in `ecomsphere_job`.

### Step 2 — Approach 1: start with a single Bronze task

**Work in** · Jobs screen

You start with one task that loads Bronze. The other three steps still need a person, so you add them next.

1. In the left sidebar, click **Jobs & Pipelines**.
2. Click **Create**, then **Job**.
3. Set the job name to `ecomsphere_daily`.
4. Configure the first task:

   | Field | Value |
   |---|---|
   | **Task name** | `bronze` |
   | **Type** | **Notebook** |
   | **Source** | **Workspace** |
   | **Path** | `ecomsphere_job/01_ingest_bronze` |
   | **Compute** | Serverless |

5. Save the task.
6. Click **Run now**.

**Expected:** a run with one green task. `COPY INTO` loads no new rows, because Bronze already holds the files.

### Step 3 — Approach 2: add the dependent tasks

**Work in** · Job **Tasks** tab

Each new task names what it depends on. Predict which two tasks can start at the same time.

1. Click **Add task**, choose **Notebook**, and set:

   | Field | Value |
   |---|---|
   | **Task name** | `silver` |
   | **Path** | `ecomsphere_job/02_build_silver` |
   | **Depends on** | `bronze` |

2. Save the task.
3. Add a task named `gold` with path `ecomsphere_job/03_build_gold`, depending on `silver`.
4. Add a task named `check_quality` with path `ecomsphere_job/10_check_quality`, depending on `gold`.
5. Add a task named `check_revenue` with path `ecomsphere_job/11_check_revenue`, depending on `gold`.

**Expected:** a graph like the diagram above.

> [!NOTE]
> Both checks run after `gold`. A failed check reports bad data, but Gold is already written. To stop bad data from being published, a check must run before `gold`, with `gold` depending on it.

### Step 4 — Run and read the run

**Work in** · Job run page

1. Click **Run now**.
2. Open the run from the **Runs** tab.

**Expected:** all five tasks succeed. `check_quality` and `check_revenue` overlap on the timeline, because neither waits for the other.

3. Click the `check_revenue` task and read its output.

**Expected:** `silver: 6109390.00 gold: 6109390.00`.

4. Click the `check_quality` task and read its output.

**Expected:** `silver: 1000 quarantine: 20`.

Keep the job; the next two lessons extend it.

<details>
<summary><b>Restart the lab</b></summary>

Delete the job `ecomsphere_daily` from **Jobs & Pipelines**, then start again at Step 2. The tables stay.

</details>

## Go deeper

<details>
<summary><b>When a task fails</b></summary>

Tasks that depend on a failed task are skipped. You can change that with **Run if**, for example to run a clean-up task even when an earlier task fails.

</details>

## Check your understanding

1. Why did the two checks run in parallel?
2. What happens to `gold` if `silver` fails?
3. What is one reason to split a job into several tasks?

## FAQ

<details>
<summary><b>Can tasks share variables?</b></summary>

Not Python variables; each task runs on its own. Share data through tables, and small values through task values.

</details>

## References

- [Lakeflow Jobs](https://docs.databricks.com/aws/en/jobs/)
- [Configure tasks](https://docs.databricks.com/aws/en/jobs/configure-task)
