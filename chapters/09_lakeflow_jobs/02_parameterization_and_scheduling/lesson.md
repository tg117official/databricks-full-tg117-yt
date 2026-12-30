# 09.02 — Parameterization and scheduling

**Free Edition**

## How can the same job take a different path on the next run?

Suppose a reading above a limit needs review. The limit may change each run. A **job parameter** supplies the limit, a **task value** holds the result and an **If/else condition** decides whether to start another task.

```mermaid
flowchart TD
    A["Job parameter · limit"] --> B["check · compare 4, 7 and 9"]
    B --> C{"Count > 0?"}
    C -->|True| D["review · print a message"]
    C -->|False| E["Finish without review"]
```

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

A scheduled trigger follows a clock. An event trigger can react to a change such as a new file arriving in a monitored location.

1. Choose **Scheduled**. For a specific time, choose the advanced schedule and set every day at 06:00 in your time zone.
2. Save and check the next run time against your time zone.
3. **Pause the trigger** immediately to avoid consuming your Free Edition quota.

**Expected** · The schedule shows as paused. You can still start the job manually.

<details>
<summary><b>Restart the lab</b></summary>

Leave the trigger paused. Check that the saved limit is 10 and use **Run now** without an override.

</details>

## References

- [Run a job with different settings](https://docs.databricks.com/aws/en/jobs/run-now)
- [Job parameters](https://docs.databricks.com/aws/en/jobs/parameters)
- [Task values](https://docs.databricks.com/aws/en/jobs/task-values)
- [If/else condition task](https://docs.databricks.com/aws/en/jobs/tasks/if-else)
- [Triggers](https://docs.databricks.com/aws/en/jobs/triggers)

---

[Course map](../../../README.md) · **Next** · [09.03 — Reliability and operational monitoring](../03_reliability_and_monitoring/lesson.md)
