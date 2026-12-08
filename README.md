# LogLens
### Unsupervised System Log Anomaly Detection Platform

LogLens is a web application that finds unusual behaviour in system logs. Users upload a log file, LogLens compares it against what "normal" looks like, and an interactive dashboard shows which entries deviate and why.

LogLens does not need labeled data. It learns normal behaviour from logs alone, so users can also train models on their own systems' logs.

---

## 1. Project Objectives

- Automate the analysis of system log files.
- Detect unusual log entries without requiring labeled training data.
- Let users train their own models on their own baseline logs.
- Explain why each entry was flagged, not just that it was flagged.
- Provide analysis statistics and visualizations.
- Maintain a history of previous analyses.
- Benchmark the built-in model honestly against labeled data.

## 2. Core Features

### Log Analyzer
- Upload supported log files and validate them.
- Choose how to analyze: built-in model, one of the user's own models, or quick scan (see section 3).
- Adjust detection sensitivity without retraining.

### Model Training
- Upload a baseline of normal logs and train a custom model.
- Models are saved per user and reused for later analyses.
- View training statistics for each model.

### Dashboard
- Total analyzed entries, anomaly counts and percentages.
- Charts of analysis statistics and anomalies over time.
- Recent analysis activity.

### Anomaly Explorer
- Browse flagged entries with their original log messages.
- See the reasons for each flag (model reasons and matching rules).
- Filter, search, and group repeated anomalies by event pattern.

### Model Details
- Training statistics: training size, number of event templates, threshold, score distribution.
- Benchmark metrics (precision, recall, F1) for the built-in model, measured on labeled data.

### Analysis History and Reports
- Store previous analyses in SQLite and reopen them.
- Export results as CSV.

---

## 3. Machine Learning Approach

LogLens uses **unsupervised anomaly detection trained on a baseline of normal logs**. The model learns what normal looks like; anything that deviates is flagged.

### Pipeline

1. **Parse.** Raw lines are parsed into timestamp, level, component and message. Known formats use a dedicated parser; other formats use a generic one.
2. **Mine event templates (Drain).** Messages become templates, e.g. `GET /v2/<ID>/servers/detail status: 200 time: 0.25` becomes `GET <PATH> status: <NUM> time: <NUM>`. This works on any format without hand-written patterns.
3. **Build features.** Each entry gets numeric features derived from the baseline: how rare its template is, whether the template was never seen in training, severity level, how rare its component is, and parser-provided numeric values such as latency or status code.
4. **Train an Isolation Forest.** The model learns the baseline and produces an anomaly score per entry.
5. **Threshold.** The cut-off is a percentile of the training scores. It is stored with the score distribution, so users can change sensitivity at analysis time without retraining.
6. **Explain.** Every flagged entry gets reasons: model reasons (for example "unseen template" or "rare template, seen 3 times") plus any matching rules (log level, HTTP error, error keyword).

Rules never train the model. They only explain results.

### Three ways to analyze a log

| Mode | Needs a baseline | Formats | Reliability |
|---|---|---|---|
| **Built-in model** | No | OpenStack only | Highest; benchmarked on labeled data |
| **Custom model** | Yes (user uploads normal logs) | Any | High; depends on baseline quality |
| **Quick scan** | No | Any | Lowest; the file is compared against itself |

- The **built-in model** is trained on normal OpenStack logs and works immediately.
- A **custom model** is trained by the user on their own normal logs. This is the proper path for any other system.
- A **quick scan** fits the model on the uploaded file itself and flags entries that are rare within it. Any anomalies in the file count as normal, so results are labeled as less reliable.

### Evaluation

- **User-trained models** have no ground truth, so LogHub-style accuracy and confusion-matrix metrics cannot be computed. The Model Details page shows training statistics instead.
- **The built-in model** is benchmarked offline on the labeled LogHub OpenStack dataset, with precision, recall and F1 reported on held-out data.

### Known limitations of the approach

- Unusual does not mean faulty. A rare but harmless event can be flagged.
- If a baseline contains failures, the model learns them as normal. Users should upload clean baselines.
- Entry-level detection misses anomalies that only appear as patterns over time (for example bursts). Window-based detection is a possible later extension.

---

## 4. Dataset

**Source:** LogHub, OpenStack.
Repository: https://github.com/logpai/loghub

- The repository contains a 2,000-line sample (`dataset/`) used for development and parser tests. It has no anomaly labels.
- The full dataset (about 207,820 entries) contains normal logs and abnormal logs produced by failure injection. It is used to train the built-in model and to benchmark it. It is downloaded separately and not committed.

---

## 5. Application Workflow

**Analyze**
1. The user uploads a log file.
2. FastAPI validates the file (type, size, not empty).
3. The format is detected, or chosen by the user, and the file is parsed.
4. The user picks a model (built-in, custom) or a quick scan.
5. The file is scored; each entry gets a score, a flag and reasons.
6. Results are saved to SQLite and displayed in the dashboard.

**Train**
1. The user uploads a baseline of normal logs.
2. The file is validated and must meet a minimum size.
3. Templates are mined, features built and the model trained.
4. The model and its training statistics are saved to the user's account.

---

## 6. Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Backend | FastAPI |
| Anomaly detection | Scikit-learn (Isolation Forest) |
| Template mining | Drain (`drain3`) |
| Data processing | Pandas, NumPy |
| Model persistence | Joblib |
| Frontend | HTML, CSS, JavaScript, Bootstrap 5 |
| Database | SQLite (SQLAlchemy) |
| Visualization | Chart.js |
| API docs | FastAPI Swagger UI |

---

## 7. Architecture

- **Routes** handle HTTP requests and validation.
- **Services** hold application logic (analysis, training, reports).
- **ML layer** handles parsing, template mining, features, detection and explanation rules.
- **Database layer** stores users, analyses, entries and model records.
- **Frontend** is a Bootstrap interface over the API.

Details of the backend are in [`app/README.md`](app/README.md).

### Project structure

```text
LogLens/
├── app/
│   ├── main.py
│   ├── routes/
│   ├── services/
│   ├── models/
│   ├── schemas/
│   ├── database/
│   ├── utils/
│   └── ml/
│       └── parsers/
├── dataset/            # OpenStack 2k sample
├── trained_models/     # built-in model; user models stored separately
├── templates/
├── static/
├── tests/
├── requirements.txt
├── .env.example
└── README.md
```

---

## 8. Development Roadmap

1. **Parsing foundation** (done): parser contract, registry, OpenStack parser.
2. **Unsupervised ML core**: Drain template mining, features, Isolation Forest, explanation rules, new training and prediction services.
3. **Built-in model and benchmark**: train on full normal OpenStack logs, evaluate on labeled data.
4. **Backend**: database, model training endpoints, analysis endpoints, authentication.
5. **Frontend**: dashboard, analyzer, training page, anomaly explorer, history, reports.
6. **Generic parser and quick scan.**
7. **Testing, documentation, Docker.**

---

## 9. Scope and Limitations

### Included
- Upload-based log analysis.
- Unsupervised anomaly detection with a built-in OpenStack model.
- User-trained custom models and quick scan.
- Explanations, dashboard, history, CSV reports.

### Not included in the initial version
- Real-time monitoring or direct server connections.
- Automatic remediation or intrusion prevention.
- Window/session-based detection and deep learning models.
- User feedback loops (marking false positives).
- Role management beyond basic user/admin.

An anomalous entry is not necessarily a fault or an attack. It is an entry that differs from the baseline the model learned.

The built-in model is trained on OpenStack logs and is only valid for that format. Other formats require a custom model or a quick scan.

---

## 10. Expected Outcome

A web application where users upload logs and see which entries are unusual and why, using either the built-in OpenStack model or a model trained on their own data.

---

## 11. References

- LogHub repository: https://github.com/logpai/loghub
- LogHub paper: https://arxiv.org/abs/2008.06448
- DeepLog: https://dl.acm.org/doi/10.1145/3133956.3134015
- Drain: He et al., "Drain: An Online Log Parsing Approach with Fixed Depth Tree", ICWS 2017

---

**Project:** LogLens · **Type:** Machine Learning / Web Application
**Backend:** FastAPI · **ML:** Scikit-learn, Drain · **Dataset:** OpenStack (LogHub)
**Status:** In development