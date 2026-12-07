# LogLens
LogLens is a Machine Learning-powered system log analysis platform designed to identify abnormal patterns and potentially problematic behavior in system logs.  The application allows users to upload log files, automatically analyze their contents using a trained Machine Learning model, and visualize the results through an interactive dashboard.
# LogLens
### Intelligent System Log Anomaly Detection Platform

LogLens is a Machine Learning-powered system log analysis platform designed to identify abnormal patterns and potentially problematic behavior in system logs.

The application allows users to upload log files, automatically analyze their contents using a trained Machine Learning model, and visualize the results through an interactive dashboard.

Its primary objective is to simplify log analysis, reduce manual inspection, and help users identify unusual system behavior more efficiently.

---

## 1. Project Objectives

- Automate the analysis of system log files.
- Identify normal and anomalous system behavior using Machine Learning.
- Reduce the effort required for manual log inspection.
- Provide meaningful analysis statistics and visualizations.
- Allow users to inspect individual anomalous log entries.
- Maintain a history of previous log analyses.
- Evaluate and demonstrate the performance of the trained ML model.

## 2. Core Features

### Dashboard
- Display total analyzed log entries.
- Show normal and anomalous entry counts.
- Display anomaly percentages.
- Visualize analysis statistics through charts.
- Show recent analysis activity.

### Log File Analyzer
- Upload supported system log files.
- Validate uploaded files.
- Preprocess and extract log information.
- Analyze log data using the trained ML model.
- Generate analysis results.

### Anomaly Explorer
- Display identified anomalous entries.
- Inspect original log messages.
- Filter entries by classification.
- Search through analyzed log records.
- Display relevant information about suspicious entries.

### Model Evaluation
- Display model accuracy.
- Display precision, recall, and F1-score.
- Visualize the confusion matrix.
- Present model evaluation results.

### Analysis History
- Store previous analysis records in SQLite.
- View previously analyzed files and their statistics.
- Access historical analysis results.
- Maintain basic analysis metadata.

### Report Generation
- Generate downloadable analysis reports.
- Include analysis statistics and anomaly details.
- Export results in CSV format.

---

## 3. Machine Learning Approach

LogLens will use a supervised Machine Learning approach trained on the OpenStack system log dataset from LogHub.

### Dataset

**Source:** LogHub – OpenStack

Repository: https://github.com/logpai/loghub

Dataset characteristics:
- Dataset type: OpenStack infrastructure logs.
- Approximate log entries: 207,820.
- Approximate raw size: 58.61 MB.
- Contains normal and failure-injected log records.
- Provides anomaly-related labels.

### Proposed ML Pipeline

1. Dataset loading and exploration.
2. Data cleaning and preprocessing.
3. Log parsing and extraction of relevant information.
4. Mapping dataset-provided anomaly labels to suitable log groups or analysis windows.
5. Feature extraction using TF-IDF.
6. Model training using Logistic Regression.
7. Model evaluation and performance analysis.
8. Model serialization using Joblib.

### Model Evaluation Metrics

- Accuracy
- Precision
- Recall
- F1-score
- Confusion Matrix

The final model and classification granularity will be confirmed after inspecting the dataset's labeling structure.

The trained model will be integrated into the application through a separate ML service.

---

## 4. Application Workflow

1. User opens the LogLens dashboard.
2. User uploads a supported system log file.
3. FastAPI validates the uploaded file.
4. The preprocessing service extracts and prepares log records.
5. The ML service analyzes the prepared data.
6. Predictions are processed into meaningful statistics.
7. Analysis results are saved in SQLite.
8. The frontend displays the results through the dashboard.
9. User can inspect anomalous entries and export a report.

---

## 5. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Backend Framework | FastAPI |
| Machine Learning | Scikit-learn |
| Data Processing | Pandas, NumPy |
| Feature Extraction | TF-IDF |
| ML Algorithm | Logistic Regression |
| Model Persistence | Joblib |
| Frontend | HTML, CSS, JavaScript |
| UI Framework | Bootstrap 5 |
| Database | SQLite |
| Data Visualization | Chart.js |
| API Documentation | FastAPI Swagger UI |

---

## 6. Proposed Architecture

The application will follow a modular architecture with clearly separated responsibilities.

### Backend
- FastAPI handles API endpoints and request validation.
- Routes handle HTTP requests and responses.
- Services manage application logic.
- ML services handle preprocessing and predictions.
- Database services manage SQLite operations.

### Machine Learning
- Dataset preparation and preprocessing.
- Feature extraction.
- Model training and evaluation.
- Model persistence.
- Prediction service.

### Frontend
- Bootstrap-based responsive interface.
- Dashboard and analytics.
- Log upload interface.
- Anomaly exploration.
- Analysis history and reports.

---

## 7. Proposed Project Structure

```text
LogLens/
│
├── app/
│   ├── main.py
│   ├── routes/
│   ├── services/
│   ├── models/
│   ├── schemas/
│   ├── database/
│   ├── utils/
│   └── ml/
|   
│
├── dataset/
│   └── dataset files
│
├── trained_models/
│
├── templates/
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
├── notebooks/
│
├── tests/
│
├── requirements.txt
├── .env.example
├── .env
├── .gitignore
└── README.md
```

---

## 8. Development Roadmap

### Phase 1: Dataset Exploration
- Obtain the OpenStack dataset.
- Understand its structure and labels.
- Inspect normal and abnormal records.
- Determine appropriate preprocessing and labeling strategies.

### Phase 2: Machine Learning Development
- Prepare the training dataset.
- Implement text preprocessing.
- Extract TF-IDF features.
- Train the Logistic Regression model.
- Evaluate and improve model performance.
- Save the trained model.

### Phase 3: Backend Development
- Initialize the FastAPI application.
- Configure SQLite.
- Implement log upload functionality.
- Implement preprocessing and prediction services.
- Create analysis and history endpoints.

### Phase 4: Frontend Development
- Develop the main dashboard.
- Implement log upload interface.
- Build anomaly exploration.
- Display analysis statistics and charts.
- Implement analysis history and reports.

### Phase 5: Integration
- Connect the frontend with FastAPI.
- Integrate the trained ML model.
- Connect analysis history with SQLite.
- Verify the complete analysis workflow.

### Phase 6: Testing and Documentation
- Test API endpoints.
- Test file validation and preprocessing.
- Evaluate prediction functionality.
- Verify database operations.
- Document installation and usage.

---

## 9. Project Scope and Limitations

### Included
- Upload-based system log analysis.
- ML-powered anomaly classification.
- Dashboard and data visualization.
- Anomaly inspection.
- Analysis history.
- CSV report generation.
- Model evaluation.

### Not Included in Initial Version
- Real-time server monitoring.
- Direct SSH connections.
- Automatic server remediation.
- Firewall management.
- Intrusion prevention.
- Distributed monitoring infrastructure.
- Complex user authentication and role management.

LogLens is an anomaly detection and analysis platform. An anomalous log does not necessarily indicate a cyberattack; it may represent an application failure, operational issue, or unusual system behavior.

The initial ML model will be trained and evaluated using OpenStack logs. Generalization to unrelated log formats will require additional preprocessing and validation.

---

## 10. Expected Outcome

The completed application will provide a functional web-based system where users can upload system log files and receive Machine Learning-powered analysis.

Users will be able to:
- Analyze uploaded logs.
- Identify anomalous behavior.
- Inspect suspicious entries.
- Visualize analysis statistics.
- Review previous analyses.
- Download analysis reports.

The final objective is to develop a lightweight, practical, and demonstrable Machine Learning application that combines backend engineering, data processing, and applied Machine Learning.

---

## 11. Dataset References

**LogHub Repository:**  
https://github.com/logpai/loghub

**OpenStack Dataset Documentation:**  
https://github.com/logpai/loghub/tree/master/OpenStack

**Research Paper – DeepLog:**  
https://dl.acm.org/doi/10.1145/3133956.3134015

**Research Paper – LogHub:**  
https://arxiv.org/abs/2008.06448

---

**Project Name:** LogLens  
**Project Type:** Machine Learning / Web Application  
**Backend:** FastAPI  
**Frontend:** HTML, CSS, JavaScript, Bootstrap 5  
**ML Framework:** Scikit-learn  
**Dataset:** OpenStack – LogHub  
**Database:** SQLite  
**Project Status:** Planning
