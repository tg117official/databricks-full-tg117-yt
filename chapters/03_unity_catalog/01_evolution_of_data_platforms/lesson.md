# 03.01 — Evolution of data platforms

## When reports slowed down live applications

An **operational database** handles an application’s daily activity. A monitoring app writes one temperature reading every minute. Each write touches just one row.

Now imagine a report that finds the highest temperature for each day over five years. It may scan **2.6 million readings**. If the report competes with the app for processing power, new readings can take longer to save.

The first challenge was separating these two kinds of work. Later, teams needed to keep more kinds of data and make updates reliable across different tools.

![Three challenges shaped data platforms. Warehouses separate reporting from live updates. Lakes keep diverse source files. Lakehouses add reliable table updates to lake storage.](assets/platform-evolution.svg)

## 1. Data warehouse · Separate reporting from daily operations

A **data warehouse** brings historical data from one or more systems into tables designed for analysis. Reports query those tables while applications continue recording new activity.

![A copy of three readings goes into a reporting table. A SQL query returns the highest temperature, 26°C.](assets/warehouse-report.svg)

For the three readings shown, the daily high is **26°C**. Each row must fit two predefined columns, time and temperature in °C. This structure is a **schema**. Applying it as you write the rows is called **schema-on-write**.

- **Strength** · Reports share the same definitions and units.
- **Limitation** · Reports can lag behind the source. Adding a field may require changing the table.
- **Good fit** · Recurring SQL reports, financial summaries and dashboards with agreed definitions.

**The next challenge** · Devices start sending humidity too. If you keep only the reporting columns and discard the original readings, you lose that field. As logs, images and sensor data grew, teams needed a way to keep data before deciding how to use it.

## 2. Data lake · Keep the original data for future questions

A **data lake** can store large volumes of original data, including structured CSV files, semi-structured JSON records and unstructured images.

![The first two JSON files contain temperature. The third also contains humidity. Keeping the file makes the 60% humidity reading available later.](assets/lake-raw-files.svg)

The 11 AM JSON file still contains **60% humidity**, even though the report used only temperature. Deciding how to interpret fields when you read the file is called **schema-on-read**.

- **Strength** · You can return to the original files to answer new questions.
- **Limitation** · A folder of files alone cannot guarantee that readers see a complete update.
- **Good fit** · Long-term archives, device logs, images and exploratory analysis.

### Data warehouse vs data lake

| Question | Traditional data warehouse | File-based data lake |
|---|---|---|
| What do you save first? | Selected fields in reporting tables | Source files in their original formats |
| When do you define the structure? | Before loading the target table | Often when reading the files |
| What if humidity arrives tomorrow? | Add a column or another table to report on it | Keep the new file now and interpret the field later |
| Where does the preparation happen? | Before reports use the table | Often in the code that reads and prepares the files |

**The next challenge** · A new file corrects the 10 AM reading from **26°C to 24°C**. Both files are still in the lake. A query that reads every value still returns **26°C**.

Some teams copied cleaned data to a warehouse for reporting. That added another refresh to manage. Until it finished, the dashboard and the analysis in the lake could disagree.

## 3. Lakehouse · Make tables on lake storage reliable

A **lakehouse** adds reliable tables to data lake storage. A dashboard and a data science tool can read the same table. A **transaction** lets them see a complete update, even when several files change.

![Spark prepares a Delta table from raw files. A SQL dashboard and a data science workload read the same table. Unity Catalog governs access.](assets/lakehouse-shared-table.svg)

In Databricks, **Apache Spark** can prepare the readings. **Delta Lake** uses a **transaction log** to track the files in each table version. **Databricks SQL** can query that table.

### What does a reader see during the correction?

The update matches the device and time, then replaces 26°C with 24°C. A **commit** makes the new table version visible.

```mermaid
flowchart TD
    A["Version 1 · 21, 26, 23°C<br/>Daily high = 26°C"]
    A --> B["Write the correction<br/>Readers still see version 1"]
    B -->|Commit| C["Version 2 · 21, 24, 23°C<br/>Daily high = 24°C"]
```

The original file can stay in the lake. A new query reads the updated table and returns **24°C**.

- **Strength** · Reports and models can use the same corrected data.
- **Limitation** · You still need rules for duplicates, incorrect readings and access. Maintaining tables also takes work.
- **Good fit** · Regular corrections, streaming updates, SQL dashboards and machine learning that use shared data.

### Data lake vs lakehouse

| Question | File-based data lake | Lakehouse using Delta Lake |
|---|---|---|
| Which files should a query read? | The application selects files or folders | The transaction log identifies the files for a table version |
| What if a write stops halfway? | A folder scan may include incomplete results | The previous committed table version remains readable |
| How do you correct a reading? | Code decides which file or record takes priority | Update the matching row and commit a new table version |
| How do you handle unexpected columns? | Each reader decides how to interpret them | Table rules can reject changes or allow the schema to evolve |

## Which architecture fits the need?

| Decision | Data warehouse | Data lake | Lakehouse |
|---|---|---|---|
| Main goal | Consistent reporting | Flexible storage | Reliable shared tables on lake storage |
| Typical data | Prepared tables | Original files in many formats | Original files and versioned tables |
| Main trade-off | Changes to the reporting model take work | Readers need rules to interpret files | Tables and quality rules need maintenance |
| Choose it when… | You need a trusted daily report | You may need more fields later | Reports and models must agree after corrections |

These designs can coexist. Many modern warehouses can also query JSON. Choose based on the work you need to do and the changes your data goes through.

## Where does Unity Catalog fit?

**Who can update the readings table, and which dashboards depend on it?**

**Unity Catalog** manages names and permissions and tracks how data flows between objects. That tracking is called **lineage**.

## References

- [Data warehouses · AWS](https://aws.amazon.com/what-is/data-warehouse/)
- [Data lakes · Microsoft Learn](https://learn.microsoft.com/en-us/azure/architecture/data-guide/scenarios/data-lake)
- [Lakehouse architecture](https://docs.databricks.com/aws/en/lakehouse/) · [Delta Lake](https://docs.databricks.com/aws/en/delta/) · [Unity Catalog](https://docs.databricks.com/aws/en/data-governance/unity-catalog/)

---

[Course map](../../../README.md) · **Next** · [03.02 — Unity Catalog architecture](../02_unity_catalog_architecture/lesson.md)
