# Lesson 01 — AI Foundations Through 12 Connected Questions

**TG117 | AI for Data Engineering**

How does an AI model learn, generate a response, access business information and perform data engineering tasks?

We will answer 12 questions in progression. Each question builds on the concepts from the previous one. The examples use fictional data and familiar data engineering responsibilities.

> Start with the question, attempt to explain it in your own words, and then review the concepts and explanation.

**Learning path:** How AI learns → How it generates responses → How we improve reliability → How AI integrates with applications → Databricks Genie.

No Databricks setup, project deployment or model training is required for this conceptual lesson. Where a practical example is useful, use ChatGPT, Claude or Gemini with synthetic data only.

---

## 1. How does training turn data into a capable language model?

### Question

Suppose we have an untrained language model and a large collection of SQL queries, Python programs and technical documentation.

After training, the model can generate a completely new PySpark program.

Explain how this transformation happens by connecting training data, learned patterns, prediction, loss and parameters.

**Where do the learned patterns reside after training?**

### Concepts included

| Concept | Meaning |
|---|---|
| AI | Systems performing tasks associated with human intelligence. |
| Machine Learning (ML) | Learning patterns from data instead of explicitly programming every rule. |
| Deep Learning | ML using neural networks with multiple layers of mathematical operations. |
| Generative AI | AI that produces content such as text or code. |
| Language model | A mathematical model that learns relationships in language and predicts language-related outputs. |
| LLM | A Large Language Model: a language model of substantial scale, typically with many parameters. |
| Training data | Examples used to train the model. |
| Parameters | Internal numerical values, such as weights and biases, that influence predictions. |
| Loss | A numerical measure of how poorly a prediction matches the training objective. |
| Training | Updating parameters using training examples and a learning algorithm. |

AI is broader than ML. Other approaches include rule-based reasoning, symbolic AI and search or planning. Many modern generative LLMs use deep learning.

### How the concepts connect

Consider these training examples:

```sql
SELECT * FROM customers;
SELECT * FROM products;
SELECT * FROM orders;
```

The model learns relationships such as `FROM` commonly following a selection of columns, and table names often following `FROM`.

**Parameters are not individual facts or rules.** Many parameters work together to represent learned patterns.

A simple mathematical example:

| Input | Weight (parameter) | Result |
|---:|---:|---:|
| 2 | 0.3 | 0.6 |
| 2 | 0.8 | 1.6 |

Changing the weight changes the calculation. A bias is an additional numerical value added to a calculation. Real models use billions of such values in interconnected mathematical operations.

During training from scratch, the parameters start with initial values. The model then repeatedly learns from examples.

For the training prefix `SELECT *`, the expected continuation is `FROM`.

| Possible next token | Early prediction | After relevant training |
|---|---:|---:|
| FROM | 20% | 90% |
| WHERE | 45% | 4% |
| JOIN | 20% | 3% |
| Others | 15% | 3% |

These are hypothetical output probabilities, not model parameter values.

If the model gives the expected token a low probability, the loss is high for that example. A training algorithm calculates how the parameters should change; an optimizer applies those updates.

```mermaid
flowchart TD
    A["Training examples"] --> B["Predict using current parameters"]
    B --> C["Compare with expected output"]
    C --> D["Calculate loss"]
    D --> E["Adjust parameters"]
    E --> F{"Training complete?"}
    F -->|No| B
    F -->|Yes| G["Trained language model"]
```

**Key takeaway:** Training data provides examples, loss guides learning, and parameter updates enable the model to learn. Learned relationships are represented collectively by the trained parameters. A model can combine learned patterns to generate new code rather than merely retrieve an exact stored program. It may also memorize some examples.

---

## 2. Does a larger LLM always produce better code?

### Question

Two hypothetical LLMs receive exactly the same prompt and business context.

- Model A has 7 billion parameters.
- Model B has 70 billion parameters.

Model A produces a more accurate PySpark program.

Why is this possible? What does the number of parameters actually represent?

### Concepts included

| Concept | Meaning |
|---|---|
| Parameter count | Number of numerical values in the model, not the number of facts or patterns. |
| Model architecture | The design and arrangement of the model's mathematical components. |
| Training methodology | How the model is trained and improved. |
| Model selection | Choosing a suitable model based on task, quality, speed, cost and capabilities. |

### How the concepts connect

| Factor | Why it matters |
|---|---|
| Training data | Model A may have learned from more relevant programming and PySpark examples. |
| Architecture | Different designs may process information differently. |
| Model size | Greater capacity can help, but more parameters do not guarantee better results. |
| Training quality | The effectiveness of training influences the learned capabilities. |
| Context handling | Models differ in how effectively they use the supplied information. |

```mermaid
flowchart LR
    A["Training data"] --> F["Model capability"]
    B["Parameter count"] --> F
    C["Architecture"] --> F
    D["Training methodology"] --> F
    E["Context handling"] --> F
    F --> G["Performance on the task"]
```

**Key takeaway:** Seven billion parameters do not mean seven billion learned patterns. Many values collectively represent patterns. Choose models by their actual performance for the required task, not parameter count alone.

---

## 3. What happens when we ask an LLM a question?

### Question

Open ChatGPT and enter:

> Generate a PySpark program to remove duplicate customer records.

Explain what happens from the moment the prompt is submitted until the complete response appears.

Connect prompt, context, tokenization, trained parameters, inference, attention, next-token prediction and sampling.

**Do the model parameters change during this process?**

### Concepts included

| Concept | Meaning |
|---|---|
| Prompt | The question or instruction supplied to an AI application. |
| Context | Information available for the current request, including the prompt, available history, relevant files and tool results. |
| Token | A small unit of text, such as a word, part of a word or punctuation. |
| Tokenization | Converting text into numerical token IDs that the model can process. |
| Inference | Using an already-trained model to produce an output. |
| Attention | A mathematical mechanism that helps process relationships between tokens by assigning different weights during computation. |
| Next-token prediction | Calculating the probabilities of possible next tokens. |
| Sampling | Selecting a token according to a probability distribution. |
| Autoregressive generation | Repeating prediction and token selection using the generated tokens as part of the next input. |

### How the concepts connect

ChatGPT is an AI application. It assembles the available context and uses an underlying language model to generate a response.

```mermaid
flowchart TD
    U["User prompt and available context"] --> T["Convert text into token IDs"]
    T --> M["Model processing: attention and learned parameters"]
    M --> P["Calculate next-token probabilities"]
    P --> S["Select a token"]
    S --> A["Append the generated token"]
    A --> D{"Generation complete?"}
    D -->|No| M
    D -->|Yes| R["Complete response"]
```

An illustrative SQL response may grow like this:

| Step | Generated text so far |
|---|---|
| 1 | `SELECT` |
| 2 | `SELECT *` |
| 3 | `SELECT * FROM` |
| 4 | `SELECT * FROM orders` |
| 5 | `SELECT * FROM orders;` |

Actual token boundaries depend on the model. The model considers available context and the response generated so far, not merely the immediately preceding word.

When a chat application displays the response progressively, this is called **streaming**.

**Key takeaway:** The entire process is inference. The model normally uses its existing parameters without adjusting them. The application may also obtain additional context through tools during inference.

---

## 4. Why can the same model generate different responses?

### Question

An LLM receives the incomplete SQL statement `SELECT *`.

Its hypothetical next-token probabilities are:

| Candidate | Probability |
|---|---:|
| FROM | 80% |
| WHERE | 15% |
| JOIN | 5% |

Does the model necessarily select `FROM` every time? How do prediction, probability distribution, temperature and sampling interact? Do any of these change the trained parameters?

### Concepts included

| Concept | Meaning |
|---|---|
| Probability distribution | How the total probability is distributed among possible outcomes. |
| Prediction | Calculate possible next-token likelihoods using the model and context. |
| Temperature | A generation setting that changes how strongly more probable tokens are favoured. |
| Sampling | Select a token based on the probability distribution. |
| Nondeterminism | The possibility of receiving different outputs on repeated executions. |

### How the concepts connect

Imagine a box containing 100 balls:

- 80 blue balls represent `FROM`.
- 15 green balls represent `WHERE`.
- 5 orange balls represent `JOIN`.

If you randomly select a ball, blue is the most likely outcome, but green or orange may still be selected. This is the basic idea of sampling.

Temperature changes the relative chances before selection.

| Possible token | Low temperature (0.5) | Temperature 1.0 | High temperature (2.0) |
|---|---:|---:|---:|
| FROM | 96.2% | 80% | 59.4% |
| WHERE | 3.4% | 15% | 25.7% |
| JOIN | 0.4% | 5% | 14.9% |

These illustrative distributions use the same initial prediction. Temperature changes the relative probabilities, not the model's knowledge.

```mermaid
flowchart TD
    A["Same context and trained parameters"] --> B["Prediction scores"]
    B --> T["Apply temperature and calculate probabilities"]
    T --> S["Sample a token"]
    S --> C["Possible result: FROM"]
    S --> D["Possible result: WHERE"]
    C --> E["One generation path"]
    D --> F["A different generation path"]
```

Even at the same temperature, sampling can produce different outputs. Some generation methods instead select the most probable token deterministically.

**Key takeaway:** Prediction identifies possibilities; temperature changes their relative chances; sampling selects one. No learned parameters are changed. Lower temperature can make a wrong answer more consistent — predictability is not the same as accuracy.

---

## 5. Does correcting an AI's answers train the model?

### Question

You spend two hours interacting with ChatGPT about EcomSphere. You provide table schemas, business rules, application code and corrections.

Initially, the code is inaccurate. Eventually, the model generates excellent project-specific code.

What has changed: context or parameters? How would this differ from training or fine-tuning? What would happen in a fresh conversation without the previous information?

### Concepts included

| Concept | Meaning |
|---|---|
| Context enrichment | Supply additional useful information for inference. |
| Training from scratch | Learn model parameters from training examples. |
| Fine-tuning | Additional training of an existing model, adjusting existing or added trainable parameters. |
| Inference | Use existing learned parameters with the available information. |

### How the concepts connect

```mermaid
flowchart TD
    A["Existing trained model"] --> B["Provide schema, rules and corrections"]
    A --> C["Additional training on examples"]
    B --> D["Richer context"]
    D --> E["Inference: project-specific response"]
    C --> F["Updated trainable parameters"]
    F --> G["Further-trained model"]
```

| More context | Fine-tuning |
|---|---|
| Changes information available to the model. | Changes trainable numerical values. |
| Usually requires no additional training. | Requires an additional training process. |
| Depends on information being supplied or retrieved when needed. | Learnt changes can persist in the resulting model. |

A fresh chat without the relevant context may produce less accurate project-specific code. If an application retrieves the previous information or you supply it again, the new chat can use that context. Identical context does not guarantee an identical response.

**Key takeaway:** Correcting answers within a conversation is not automatically model training. For frequently changing business information, supplying current context is usually more appropriate than retraining.

---

## 6. Is providing more context always better?

### Question

You give an LLM the entire EcomSphere repository: 100 Python files, 50 data quality rules, schema definitions, pipeline logs and deployment configurations.

The actual requirement is to modify one customer email validation rule.

Why might a few relevant files be more effective? How are context window, attention and context engineering related?

### Concepts included

| Concept | Meaning |
|---|---|
| Context | The information available to the model. |
| Context window | The limited token capacity available to process the interaction, subject to model input and output limits. |
| Attention | Helps process relationships within the available information. |
| Context engineering | Select, retrieve, organize and manage the information supplied to AI. |
| Context compaction | Reduce context size, often by summarization, while attempting to preserve important information. |

### How the concepts connect

| Available information | Relevance to the email rule |
|---|---|
| Customer schema | High |
| Current email validation function | High |
| Requested new business rule | High |
| Relevant tests and dependencies | High |
| Inventory computations | Low |
| Unrelated deployment configuration | Low |

```mermaid
flowchart TD
    A["Complete repository"] --> B["Context engineering"]
    B --> C["Select relevant schema, code, rules and tests"]
    C --> D["Supply information within the context window"]
    D --> E["Model processes context using attention"]
    E --> F["Targeted code change"]
```

Too much irrelevant information consumes token capacity and may make it harder for the model to identify important details. If the available information exceeds the context window, the application may reject the request, truncate information, summarize or retrieve selected files.

Compaction can lose important details. We should preserve relevant requirements and dependencies rather than indiscriminately shorten everything.

**Key takeaway:** Context engineering supplies the right information; the context window limits its capacity; attention helps the model process relationships within it. Exceeding the context window does not erase trained model parameters.

---

## 7. Why does AI invent information and continue explaining it?

### Question

You ask an LLM to remove duplicate records in PySpark. It incorrectly presents a fictional PySpark API named `removeAllDuplicates()` as a real built-in method and then writes three paragraphs explaining how it works.

Why might this happen? How are learned patterns, next-token prediction, context, hallucination and error propagation connected?

Can it happen even when a good prompt and relevant context are provided?

### Concepts included

| Concept | Meaning |
|---|---|
| Hallucination | An unsupported or false claim presented as factual. |
| Error propagation | An earlier error influences subsequent generated output. |
| Learned patterns | Relationships represented by trained parameters. |
| Autoregressive generation | Generated tokens influence subsequent predictions. |

### How the concepts connect

The model may combine familiar programming terms into a plausible but nonexistent API name. This can happen because a likely sequence of tokens is not necessarily a verified fact.

Poor context or unclear instructions can increase the risk. They are not the only causes: a model may incorrectly combine learned patterns even when relevant information is available.

```mermaid
flowchart TD
    A["Request: remove duplicate records"] --> B["Incorrect prediction: removeAllDuplicates()"]
    B --> C["Unsupported claim about the PySpark API"]
    C --> D["Generated text becomes additional context"]
    D --> E["Further explanations may reinforce the mistake"]
```

The established PySpark DataFrame method `dropDuplicates()` is a valid alternative for removing duplicate rows based on the required columns.

**Key takeaway:** A plausible response may be wrong. Earlier generated content can influence later predictions. Better prompts and context help, but independent verification remains necessary.

---

## 8. How can we make AI answers reliable?

### Question

The business manager asks:

> What was EcomSphere's recognized revenue yesterday?

The model knows how to write SQL but has no access to EcomSphere's current data.

Explain how prompt engineering, context engineering, grounding and verification help provide a reliable answer.

### Concepts included

| Concept | Meaning |
|---|---|
| Prompt engineering | Design precise instructions, objectives, constraints and desired outputs. |
| Context engineering | Supply relevant data, schemas, business rules and supporting evidence. |
| Grounding | Base an answer on reliable evidence rather than unsupported assumptions. |
| Verification | Independently check that the answer correctly uses the evidence and follows the business rules. |
| Acceptance criteria | Conditions that must be satisfied before accepting a result. |

### How the concepts connect

Assume these are all orders from the agreed business date.

| Order ID | Status | Amount |
|---|---|---:|
| O101 | Completed | 100 |
| O102 | Completed | 150 |
| O103 | Cancelled | 500 |
| O104 | Pending | 200 |

**Business rule:** Recognized revenue includes completed orders only.

An AI-generated query might execute successfully but still apply the wrong rule:

```sql
SELECT SUM(amount) AS recognized_revenue
FROM orders;
```

Result: **950 — incorrect business calculation.**

The correct reference query for these four records:

```sql
SELECT SUM(amount) AS recognized_revenue
FROM orders
WHERE status = 'Completed';
```

Result: **250 — correct for the supplied data.**

```mermaid
flowchart TD
    A["Precise business question"] --> B["Retrieve relevant schema, data and business rule"]
    B --> C["Ground query generation in evidence"]
    C --> D["Review and execute SQL"]
    D --> E{"Verify result and business logic"}
    E -->|Pass| F["Accept answer"]
    E -->|Fail| G["Correct and revalidate"]
    G --> C
```

For live data, specify the date and timezone, actual table, revenue definition, appropriate permissions and expected result format. Use SQL to calculate the value instead of asking a model to guess.

### Try the example in an AI chat

```text
The following fictional orders are for yesterday:
O101, Completed, 100
O102, Completed, 150
O103, Cancelled, 500
O104, Pending, 200

The table columns are order_id, status and amount.
Recognized revenue includes only Completed orders.

Review this SQL:
SELECT SUM(amount) AS recognized_revenue FROM orders;

Show its result, the correct expected result and corrected SQL.
Use only the supplied records. Do not execute code.
```

Check the answer independently: 100 + 150 = 250.

**Key takeaway:** Context engineering supplies information. Grounding uses reliable evidence to support the answer. Verification checks whether the answer is actually correct. Grounding does not guarantee accuracy.

---

## 9. How can one trained model support multiple applications?

### Question

An organization wants to classify customer reviews, generate PySpark code and investigate pipeline failures.

It already has a trained foundation model available through an API.

How can the same model support these three applications without retraining from scratch? Explain the connection between foundation models, model serving, instructions, context, inference and tools.

### Concepts included

| Concept | Meaning |
|---|---|
| Foundation model | A broadly pre-trained model that can be reused or adapted for different tasks. |
| Model serving | Making a trained model available to applications for inference. |
| API endpoint | An address through which an application can send input and receive model output. |
| Instructions | Task-specific guidance given to the model. |
| Tools | Operations that allow the AI application to access or act on external systems. |

### How the concepts connect

| Application | Instructions and context | Tools, if required |
|---|---|---|
| Review classification | Review text and allowed labels | Read review data, store validated results |
| PySpark generation | Schema, code and requirements | Read or edit files, execute tests |
| Pipeline support | Job logs, operational rules and source code | Retrieve runs, inspect files |

```mermaid
flowchart TD
    A["Review classification application"] --> E["Shared serving endpoint"]
    B["PySpark coding application"] --> E
    C["Pipeline support application"] --> E
    E <--> F["Trained foundation model"]
```

Each application can use its own instructions, relevant context and authorized tools. The serving system runs model inference and returns output; the application validates and uses it.

Multiple applications can share one endpoint. Separate endpoints may be appropriate for scaling, access control, configuration or model-version requirements.

**Key takeaway:** Model serving enables reuse. The application does not need to train or load the entire model every time it processes new records.

---

## 10. How can an AI model retrieve actual pipeline logs?

### Question

You ask an AI assistant:

> Investigate why yesterday's Databricks ingestion pipeline failed.

Yesterday's logs are not available in the model's current context.

How does the model obtain the missing information? Who executes the requested operation? What happens to the returned data? Does it change the model's parameters?

### Concepts included

| Concept | Meaning |
|---|---|
| Tool calling | The model requests an available external operation with specified inputs. |
| API | An interface that allows applications to interact programmatically with a service. |
| Tool result | Actual evidence or output returned after execution. |
| Retrieval | Finding relevant information from an available source. |
| Inference | Processing the supplied context using the trained model. |

### How the concepts connect

```mermaid
sequenceDiagram
    participant U as User
    participant A as AI application
    participant M as LLM
    participant T as Databricks tool or API
    U->>A: Investigate yesterday's failure
    A->>M: Send instructions and available context
    M-->>A: Request retrieval of failed-run logs
    A->>T: Execute authorized request
    T-->>A: Return actual job logs
    A->>M: Supply logs as additional context
    M-->>A: Analyze the failure and propose next steps
    A-->>U: Report the findings
```

The LLM normally requests a tool call. The surrounding application validates and executes it with authorized credentials. The returned information becomes context for further inference.

A scheduled monitor can start the workflow automatically. Scheduling alone is not tool calling, nor does it make the workflow an AI agent.

**Key takeaway:** Retrieving current logs does not retrain a model. It supplies evidence to the model at inference time. Distinguish a proposed tool operation from one that actually executed.

---

## 11. What makes an AI system agentic?

### Question

Three systems handle an EcomSphere pipeline failure:

- **System A:** A scheduled Python application retrieves predetermined logs, sends them to an LLM and emails the response.
- **System B:** An AI assistant investigates logs and proposes a code change when a data engineer requests help.
- **System C:** An AI system receives a ticket, decides which logs and files to inspect, proposes or modifies code, runs tests, revises the fix if needed and creates a pull request for review.

All three use AI and external tools. What fundamentally differentiates them? Why do permissions, guardrails and approvals still matter?

### Concepts included

| Concept | Meaning |
|---|---|
| Traditional automation | Executes logic and workflow defined by the developer. |
| AI assistant | Helps users accomplish tasks and may use tools. |
| AI agent | Pursues a goal and selects subsequent actions based on observations within defined limits. |
| Planning | Determine the next steps needed to achieve the goal. |
| Observation | Examine the actual result of an action. |
| Guardrails | Constraints on permitted actions, execution and scope. |
| Human-in-the-loop | Human review or approval at appropriate steps. |

### How the concepts connect

| Traditional automation | AI assistant | AI agent |
|---|---|---|
| Follows predefined logic. | Helps the user perform a task. | Chooses and adapts steps toward a goal. |
| Can follow programmed conditions and use an LLM. | May execute requested operations. | May iterate through multiple actions based on evidence. |
| Developer defines the workflow. | User often guides the interaction. | System has greater controlled autonomy. |

```mermaid
flowchart TD
    A["Goal: resolve a pipeline failure"] --> B["Plan the next action"]
    B --> C["Execute permitted tool operation"]
    C --> D["Observe result"]
    D --> E{"Next decision"}
    E -->|More evidence or different fix| B
    E -->|Approval required| H["Request human review"]
    H -->|Approved| B
    H -->|Rejected| F["Stop and report"]
    E -->|Goal reached or limit reached| F
```

Skipping processing when there are zero new rows can be implemented using ordinary conditional code. An agent is more useful where the causes and investigation paths are not known in advance.

An agent must still respect permissions. Production changes should follow appropriate testing, audit, execution limits and review processes.

**Key takeaway:** Automatic execution does not necessarily make a workflow agentic. The important difference is the ability to adapt the next action based on observations, while staying within defined boundaries.

---

## 12. Why does Databricks Genie matter when we already have an LLM?

### Question

Assume ChatGPT and Databricks Genie Code use equally capable language models.

Ask both:

> Investigate my failed Silver pipeline. Identify the data quality issue, propose a PySpark fix and test the change in an authorized development environment.

ChatGPT is not connected to the Databricks workspace.

Why might Genie Code be more effective? Is its advantage necessarily a better model, or better access to data engineering context and tools?

### Concepts included

| Concept | Responsibility in the scenario |
|---|---|
| Foundation model | Provides language, reasoning and coding capabilities. |
| Inference | Uses existing capabilities to respond to a new task. |
| Metadata | Information describing assets, such as table schemas and descriptions. |
| Context engineering | Supplies relevant workspace data, code and requirements. |
| Grounding | Uses actual workspace evidence instead of assumptions. |
| Tool calling | Retrieves evidence or performs authorized operations. |
| Agentic AI | Can perform multi-step investigations and adapt based on results. |
| Enterprise AI and governance | Integrates AI into business systems while enforcing data access, security and operational controls. |

### How the concepts connect

```mermaid
flowchart LR
    U["Data engineer request"] --> A["AI application: Genie Code"]
    A <--> M["Language model"]
    A <--> C["Authorized metadata and workspace context"]
    A <--> T["Permitted execution tools"]
    T <--> D["Databricks resources"]
    A --> O["Code, evidence and recommendations"]
```

| AI application without workspace access | Databricks-integrated Genie Code |
|---|---|
| Needs the relevant code, logs and schema to be supplied. | Can use supported workspace context and tools to retrieve relevant information. |
| Can suggest commands or code. | Can assist with development and supported execution workflows, depending on configuration. |
| Does not automatically know actual business data. | Can ground its work in authorized workspace information. |

A general-purpose AI application can also support enterprise work when connected to authorized data and suitable tools. The advantage illustrated here is **integration**, not that the model has magically learned the company's business data.

### Enterprise governance

A sales analyst should not receive restricted employee salary records just because an LLM can process them.

- **Authentication:** Identify the requesting user or service.
- **Authorization:** Determine allowed data access and operations.
- **Least privilege:** Grant only the access required for the task.
- **Audit:** Record relevant actions and outcomes.

Access restrictions must be enforced by the application and data governance systems. Do not provide unauthorized information to the model and rely on a prompt to keep it secret.

### The Genie family

| Experience | Main purpose |
|---|---|
| Genie Code | AI-assisted technical work, including code, pipelines and investigation. |
| Genie Agents (formerly Genie Spaces) | Natural-language analytics over curated business data. |
| Genie One | A business-user entry point for interacting with authorized data, dashboards and AI experiences. |

Feature availability varies by workspace. Generated code, suggested fixes and business answers must still be reviewed.

**Key takeaway:** An enterprise AI solution combines a capable model with relevant and authorized context, integrated tools, verification and governance. This is the reason we will study Databricks Genie.

---

## The complete picture

```mermaid
flowchart TD
    A["Training data and learning"] --> B["Trained parameters in the LLM"]
    B --> C["Inference: prompt, context and attention"]
    C --> D["Prediction, temperature and token selection"]
    D --> E["Prompt and context engineering"]
    E --> F["Grounding and verification"]
    F --> G["Foundation models and serving"]
    G --> H["Tool calling and external evidence"]
    H --> I["Agentic workflows and governance"]
    I --> J["Databricks Genie"]
```

**We are not simply learning AI terminology. We are learning how a trained model becomes a useful, controlled and verifiable part of data engineering work.**

### Further reading

- [Databricks Genie Code](https://docs.databricks.com/aws/en/genie-code/features-capabilities)
- [Genie Agents](https://docs.databricks.com/aws/en/genie-agents/)
- [Genie One](https://docs.databricks.com/aws/en/genie-one/)
- [Model Serving](https://docs.databricks.com/aws/en/machine-learning/model-serving)
