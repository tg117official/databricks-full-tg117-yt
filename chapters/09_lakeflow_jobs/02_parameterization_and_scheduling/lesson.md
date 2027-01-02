# 09.02 — Parameterization and scheduling

**Free Edition**

## Change the input without editing the notebook

If a notebook always compares readings with `10`, you have to edit the code to try `7`. A **parameter** is a named input. **Lakeflow Jobs** lets you save a default value and choose another value for one run.

Take three readings, **4, 7 and 9**. We want to count readings strictly above the limit.

| Limit | Readings above it | Count |
|---|---|---:|
| 10 | None | 0 |
| 7 | Only 9 | 1 |

The reading 7 equals the second limit, so it stays out of the count.

## How a value moves through a job

```mermaid
flowchart TD
    A["Job parameter · limit = 7"] --> C["Widget reads 7<br/>Compare 4, 7 and 9"]
    C --> D["Task value · above = 1"]
    D --> E["Condition · above > 0"]
    E -->|Yes| F["Run review"]
    E -->|No| G["Skip review"]
    style A fill:#e2edfa,stroke:#37648a,color:#12344b
    style D fill:#ddf3ef,stroke:#19736a,color:#12344b
```

| Name | What it does | Example |
|---|---|---|
| Job parameter | Supplies an input to tasks that accept key-value pairs | `limit` |
| Task parameter | Supplies an input to one task | A file name for one notebook |
| Widget | Lets the notebook read an input by name | `dbutils.widgets.get("limit")` |
| Task value | Saves a result for other tasks in this run | `above` |
| Dynamic value reference | Asks Databricks to fill in a value at run time | `{{tasks.check.values.above}}` or `{{job.run_id}}` |

Here `check` produces the count. The **If/else condition** reads it and chooses a path. The job parameter already supplies `limit` to the notebook. You can leave the task’s own parameters empty.

## What you need

A Free Edition workspace. Create a new job and two Python notebooks for this example. No tables or files are needed.

### Step 1 — Define the check and its response

**Work in** · Workspace → your folder → Create → Notebook

Save these as **two separate notebooks**. Run them through the job.

**Cell 01 · Save as `limit_check`**

```python
dbutils.widgets.text("limit", "10")
limit = int(dbutils.widgets.get("limit"))
readings = [4, 7, 9]
above = sum(value > limit for value in readings)
dbutils.jobs.taskValues.set(key="above", value=above)
print("limit", limit, "above", above)
```

**Cell 02 · Save as `review_readings`**

```python
print("Review the readings above the limit")
```

### Step 2 — Connect a condition

**Work in** · Jobs & Pipelines → Create → Job

1. Name the job `reading_limit`. Save the first task as `check`, type **Notebook**, source **Workspace**, path to `limit_check`, compute **Serverless**.
2. In the job details panel, edit **Job parameters**. Add `limit` with default `10`. Notebook tasks receive job parameters as key-value pairs. The widget reads the matching key as text.
3. Add an **If/else condition** task called `needs_review`. Set **Depends on** to `check`. Use `{{tasks.check.values.above}}` as the left operand, `>` as the operator and `0` as the right operand.
4. Add the notebook task `review` using `review_readings` on serverless compute. Set **Depends on** to the **true** outcome of `needs_review`. Save it.

### Step 3 — Change only one run

**Work in** · Job → **Run now** menu

Run once with **Run now**. Then choose **Run now with different settings**, set `limit` to `7` and run again. Open the graph for each run and select `check`.

| Limit | Expected output | Condition | Review |
|---|---|---|---|
| 10 | `limit 10 above 0` | False | Excluded |
| 7 | `limit 7 above 1` | True | Prints the review message |

Only 9 is above 7. The saved job default remains 10.

### Step 4 — Choose when to run

**Work in** · Job details → **Schedules & Triggers** → **Add trigger**

A **trigger** starts a job. A **condition** chooses a path inside a run that has already started.

```mermaid
flowchart LR
    A["Trigger<br/>When to start"] --> B["Job run"] --> C["Condition<br/>Which task runs next"]
```

| Trigger | When the job starts | What it needs |
|---|---|---|
| Scheduled | At a time you choose | A schedule and time zone |
| File arrival | When a new file arrives | An accessible volume or external location in Unity Catalog |
| Table update | When a monitored table changes | A supported Unity Catalog table and read access |
| Continuous | Starts another run when the previous run ends | A job without task dependencies and enough compute for repeated runs |

Use **Scheduled** for this Free Edition lab. The other options depend on the workspace and source. A continuous job can use up your quota quickly.

1. Choose **Scheduled**. For a specific time, choose the advanced schedule and set every day at 06:00 in your time zone.
2. Save and check the next run time against your time zone.
3. **Pause the trigger** immediately to avoid consuming your Free Edition quota.

**Expected** · The schedule shows as paused. You can still start the job manually.

<details>
<summary><b>Restart the lab</b></summary>

Leave the trigger paused. Check that the saved limit is 10 and use **Run now** without an override.

</details>

## References

- [Continuous jobs](https://docs.databricks.com/aws/en/jobs/continuous) · [File arrival](https://docs.databricks.com/aws/en/jobs/file-arrival-triggers) · [Table updates](https://docs.databricks.com/aws/en/jobs/trigger-table-update)
- [Run a job with different settings](https://docs.databricks.com/aws/en/jobs/run-now)
- [Job parameters](https://docs.databricks.com/aws/en/jobs/parameters)
- [Task values](https://docs.databricks.com/aws/en/jobs/task-values)
- [If/else condition task](https://docs.databricks.com/aws/en/jobs/tasks/if-else)
- [Triggers](https://docs.databricks.com/aws/en/jobs/triggers)

---

[Course map](../../../README.md) · **Next** · [09.03 — Reliability and operational monitoring](../03_reliability_and_monitoring/lesson.md)
