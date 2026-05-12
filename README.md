# Expense Dashboard

## What is it?

The Expense Dashboard is a Streamlit‑based web application designed to help individuals and teams track, analyze, and manage their spending. It combines a clean interface with robust backend logic to make expense management simple and interactive.

## Why do we need it?

Managing expenses manually often leads to errors, missed insights, and poor financial decisions. This dashboard provides:

- Transparency into where money is going
- Real‑time metrics and warnings when limits are exceeded
- Easy CRUD operations on expense records
- A structured way to set limits and monitor spending habits

## Functioning

### Pre‑Login

- Users see a preview screen showcasing the dashboard features.
- Options to **Register** or **Login** are provided.

### Login / Register

- Login and registration flow.
- Once logged in, users access three main tabs.

---

### Tab 1: Expense Data

- Displays all expense records in a **data editor**.
- Users can perform **CRUD operations**:
  - **Create** new records
  - **Read** existing records
  - **Update** entries directly in the editor
  - **Delete** unwanted records
- A confirmation workflow ensures changes are reviewed before being pushed to the database.

---

### Tab 2: Dashboard & Filters

- Provides **filters** (date range, category) with apply/clear buttons.
- Displays:
  - **Grand Total** metric
  - **Filtered Totals** for selected ranges/categories
  - **Percentage comparison** against the grand total
- Visuals:
  - **Pie chart** for category distribution
  - **Line chart** showing category breakdown across months
- **Warnings** appear when spending exceeds thresholds.

---

### Tab 3: Limits & Account

- Users can set **spending limits** by category.
- Warnings are triggered when limits are crossed.
- Account actions:
  - **Logout**
  - **Delete account**

---

## Tools Used

- **Streamlit** → Frontend UI and interactive dashboard
- **FastAPI** → Backend endpoints for data operations
- **MySQL** → Database for persistent storage
- **Pandas & Altair** → Data manipulation and visualization
- **Requests** → API communication

---

- expense-dashboard/
- │── main.py # Main Streamlit app
- │── requirements.txt # Dependencies
- │── README.md # Project overview
- │── assets/ # Demo video, screenshots
- │── backend/ # Core logic modules
- │ │── `__init__.py` # module initializer
- │ ├── main.py/ # FastAPI endpoints
- │ ├── db_connector/ # Database connection
- │ ├──py_models.py # pydantic models
- │ └──server.py/ # unpacking and storing response data into session state
- │── tests/ # Unit tests
- │ ├── backend
- │ └──frontend
- │── sqldemodata.sql/ # Sample datasets for quick testing
- │──`__init__.py`
- └── config.py # configuring the FastAPI url

## Vision

Expense Manager is evolving from a simple expense tracker into a smart, user‑friendly financial assistant. The goal is to combine stability, security, and scalability with advanced analytics and AI‑powered insights. By expanding the data model, enhancing dashboards, and adding personalization features, this project aims to deliver clear, actionable expense intelligence for individuals and teams — accessible across devices and ready for real‑world deployment.

## Updates Underway

This roadmap outlines ongoing enhancements to stability, data modeling, analytics, personalization, and advanced AI features.

---

### 🟢 Phase‑1: Stability & Security

- Hashed passwords + JWT authentication `enhancement`
- Role‑based access (admin vs. user) `enhancement`
- Responsive layout for mobile `ui-improvement`

---

### 🟡 Phase‑2: Data Model Expansion

- ➕ Add currency column (store original + normalized INR) `data-model`
- ➕ Add collection column (group expenses into events/projects) `data-model`
- 🔄 Update CRUD editor in Tab 1 to support these fields `ui-improvement`
- 📥 Bulk import (CSV/Excel) `integration`
- 📸 Receipt upload (future OCR hook) `future-feature`

---

### 🟠 Phase‑3: Dashboard Upgrades

#### Overview

- Total spend (INR normalized + original currency totals)
- Budget warnings
- Quick stats (average daily spend, number of expenses)

#### Trends

- Monthly line chart (normalized INR)
- Category pie chart
- Top 5 expense bar chart
- Dual‑axis chart (original currency vs. INR)

#### Collections

- Dropdown to select event/project
- Summary card (total, biggest expense, category breakdown)
- Stacked bar + donut charts
- Export button (CSV/PDF)

#### Insights

- Recurring expense detection table
- AI insights text (comparisons like “Travel spend ↑20% vs. last month”) `future-feature`
- Forecast line chart (next month’s projection) `future-feature`

---

### 🔵 Phase‑4: Settings & Personalization

- ⚙️ Custom categories & icons `enhancement`
- 📤 Export options (CSV, Excel, PDF) `integration`
- 🔔 Notification preferences (budget breach, summaries) `enhancement`
- 🎨 Theme customization (light/dark) `ui-improvement`
- 📦 Marketplace‑ready deployment (Streamlit Cloud, Hugging Face Spaces) `deployment`
- 🔍 Explainable AI for expense predictions `future-feature`

---

### 🟣 Phase‑5: Advanced Enhancements

- 🧾 OCR for receipts → auto‑extract expense data `future-feature`
- 🎙️ Voice input for quick logging `future-feature`
- 📍 Geo‑tagging expenses (travel vs. local) `future-feature`
- 🤖 Smarter AI insights (trend detection, anomaly spotting) `future-feature`

## Run Locally

- Clone the repo
- Create a new database **expense_manager** with two tables in it:
  - **users** --> columns: "id" (PK),"username", "password"
  - **expenses**--> columns: "id" (PK), "expense_date", "amount", "category", "notes", "user_id"
  - where users.id = expenses.user_id

```bash
pip install -r requirements.txt
```

### 🗄️ SQL Schema

```sql
CREATE DATABASE expense_manager;

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL
);

CREATE TABLE expenses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    expense_date DATE NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    category VARCHAR(50),
    notes TEXT,
    user_id INT,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

### 📊 Sample Data

Here’s some sample data to work with so you don’t have to manually enter records or see an empty dashboard.

👉 Run the script [`sqldemodata.sql`](sqldemodata.sql) after creating the tables to populate demo data:

- User 1 → 30+ expense rows (heavy dataset)
- User 2 → 5 expense rows (light dataset)
- User 3 → 0 expense rows (empty state)

Start the backend

```bash
uvicorn backend.main:app --reload  #To start the backend FASTAPI
```

After backend up&running copy that url and replace it with **BASE_URL** in **config.py** file then start the frontend in another terminal:

```bash
streamlit run main.py #From root directory
```
