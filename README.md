<div align="center">

  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/Gemini_2.5_Flash-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini AI"/>
  <img src="https://img.shields.io/badge/Swiggy_MCP-FC8019?style=for-the-badge&logo=swiggy&logoColor=white" alt="Swiggy MCP"/>
  <img src="https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white" alt="Tailwind CSS"/>

  <h1>🧡 Swiggy Campus | Crave AI, Hostel Gate Batch & Dineout Squad</h1>

  <p><b>An end-to-end campus commerce and AI-assisted group ordering prototype built for Swiggy Food for Thought 2.0—uniting natural-language meal curation, scheduled hostel-gate batching, automated per-person UPI splitting, and Swiggy Dineout squad planning.</b></p>

</div>

<br/>

## 🎯 Problem Statement & Project Overview

**Swiggy Campus** addresses the everyday operational and affordability bottlenecks faced by college and residential hostel students when ordering food or planning group outings:

1. **Small-Cart Fee Drop-Off:** Students frequently order solo meals in the `₹120–₹180` range, where delivery and packaging fees inflate total cart cost by `25–35%` and cause frequent cart abandonment.
2. **Group Ordering & Bill-Splitting Friction:** Hostel squads spend `15–20 minutes` coordinating budgets, veg/non-veg mixes, and post-order UPI splits across messaging apps.
3. **Last-Mile Hostel Gate Bottlenecks:** Strict campus and hostel entry rules force delivery partners to wait `8–10 minutes` outside main gates handing off single small orders one by one.

### 💡 How Swiggy Campus Solves This
Instead of relying on margin-burning promo codes, **Swiggy Campus** introduces an ecosystem-native workflow powered by **FastAPI**, **Google Gemini (`gemini-2.5-flash`)**, and **Swiggy Model Context Protocol (MCP)**:
- **Crave AI Squad Builder:** Parses plain-English group requests (headcount, dietary balance, strict rupee budget cap) into an optimal single-restaurant cart with transparent item assignments and instant per-person UPI split links.
- **Hostel Gate Drop Windows & Unified Gate Pass QR:** Aggregates individual and squad orders into scheduled campus drop slots (`₹0` delivery fee unlocked when `4+` students join) and generates a single `SWG-GATE-904` QR pass for rapid multi-bag rider handoffs.
- **Dineout Squad Planner:** Connects student celebrations, birthdays, and post-exam outings to budget-matched partner venues and pre-negotiated student Dineout perks.

---

## ✨ Key Capabilities & User Workflows

- 🤖 **AI-Powered Budget-Locked Cart Curation (`/api/food-plan`):** Uses `google-genai` with strict JSON Schema enforcement (`response_schema`) to select dishes from a single restaurant without exceeding the group's rupee ceiling, while explaining *why* the combo fits every member.
- 🚚 **Live Hostel Gate Batch Pooling (`/api/batch`, `/api/batch/join`):** Tracks pooled student count, live drop cutoff countdown, cumulative pool GMV, and dynamic delivery fee waiver (`₹45` saved once the 4-student threshold is reached).
- 💸 **One-Tap Per-Person UPI Split Links:** Automatically computes fair individual shares and generates ready-to-launch `upi://pay` deep links for frictionless peer settlement.
- 🎟️ **Unified Rider Gate Handoff Pass (`SWG-GATE-904`):** Dynamically renders a scannable QR code tied to the active hostel gate and bag count so one delivery partner can hand off 4–6 color-tagged bags in under 2 minutes.
- 🥂 **Swiggy Dineout Squad Concierge (`/api/dineout-plan`):** Recommends nearby dining venues, optimal time slots, per-head cost estimates, and student group perks based on group size and occasion.
- 🔌 **Swiggy MCP Streamable HTTP Integration (`/api/mcp-probe`):** Connects asynchronously (`asyncio` + `mcp` SDK) to `https://mcp.swiggy.com/food` and `https://mcp.swiggy.com/dineout` with graceful fallback to a local student-priced campus catalog when unauthenticated.
- 📊 **Interactive Mobile App + Judge Unit-Economics Console:** Dual-pane UI showcasing the mobile student experience alongside live AOV lift (`₹175 → ₹640`), rider trip reduction (`75%`), and gate dwell-time savings (`72%`).

---

## 🛠️ Technology Stack

| Layer | Technologies & Libraries | Purpose |
| :--- | :--- | :--- |
| **Backend Framework** | Python 3.10+, FastAPI, Uvicorn | High-performance async REST API and static frontend serving |
| **Data Validation** | Pydantic (`BaseModel`) | Strict request payload validation and typed API contracts |
| **Generative AI** | Google GenAI SDK (`gemini-2.5-flash`) | Natural-language constraint parsing, combo optimization, and split math |
| **Commerce Protocol** | Model Context Protocol (`mcp` Streamable HTTP) | Tool discovery and handshake with Swiggy Food & Dineout MCP servers |
| **Frontend UI** | HTML5, Tailwind CSS, Vanilla JavaScript | Mobile phone simulator UI, QR generation, and live unit-economics console |
| **Configuration** | `python-dotenv`, `venv` | Secure environment variable loading and isolated dependency management |

---

## 🏗️ System Architecture

```mermaid
graph TD;
    User[Student Mobile UI & Judge Console] <-->|HTTP / JSON| FastAPI[FastAPI Backend Server];
    FastAPI <-->|Structured JSON Schema| Gemini[Google Gemini 2.5 Flash];
    FastAPI <-->|Streamable HTTP + OAuth 2.1| SwiggyMCP[Swiggy Food & Dineout MCP];
    FastAPI <--> BatchEngine[Hostel Gate Batch & QR State];
    FastAPI <--> Catalog[Local Campus Catalog Fallback];
```

### End-to-End Request Lifecycle
1. **Student Input:** The user enters squad size, rupee budget cap, dietary notes, and target hostel gate in the mobile UI.
2. **AI Optimization:** `POST /api/food-plan` sends the prompt and campus menu catalog to `gemini-2.5-flash` with a strict output schema, returning itemized selections, reasoning, and per-person splits.
3. **Batch Pooling:** Clicking **Join Hostel Gate Batch** invokes `POST /api/batch/join`, updating the live gate pool, waiving delivery fees once `4+` students join, and refreshing the Gate Pass QR code.
4. **MCP Telemetry:** Clicking **Test Swiggy MCP Handshake** calls `POST /api/mcp-probe` to inspect exposed tools on Swiggy's Food or Dineout MCP endpoints.

---

## 📂 Project Structure

```text
swiggy-campus-ai/
├── .vscode/
│   └── mcp.json            # Optional VS Code / Copilot MCP server configuration
├── frontend/
│   └── index.html          # Complete mobile-first Swiggy Campus UI + Judge Console
├── .env.example            # Template for required environment variables
├── .gitignore              # Excludes .env, venv/, and Python cache artifacts
├── backend.py              # FastAPI application, Gemini AI logic, Batch Engine & MCP probe
├── README.md               # Comprehensive project documentation
└── requirements.txt        # Pinned Python dependencies
```

---

## 🔌 REST API Reference

| Method | Endpoint | Request Body / Params | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | — | Serves `frontend/index.html` directly from FastAPI |
| `POST` | `/api/food-plan` | `{ "prompt", "headcount", "max_budget" }` | Builds a budget-locked single-restaurant group cart and UPI split |
| `GET` | `/api/batch` | — | Returns current gate cutoff time, pooled student count, fee status, GMV, and orders |
| `POST` | `/api/batch/join` | `{ "student", "items", "amount" }` | Appends a student/squad order to the active hostel gate batch |
| `POST` | `/api/batch/reset` | — | Resets the live batch pool back to its initial 3-student demo state |
| `POST` | `/api/dineout-plan` | `{ "occasion", "headcount", "budget_per_head" }` | Matches a student group to a Dineout venue, slot, and student discount perk |
| `POST` | `/api/mcp-probe` | `{ "endpoint", "token" }` | Performs an async MCP handshake against Swiggy Food or Dineout endpoints |

---

## 📊 Business Impact & Unit Economics Model

| Metric | Solo Student Order (Baseline) | Swiggy Campus Batch & Squad | Ecosystem Impact |
| :--- | :--- | :--- | :--- |
| **Average Order Value (AOV)** | `₹175` | `₹640` (pooled / squad) | **`+265%` AOV lift per dispatch** |
| **Last-Mile Rider Trips (per 4 orders)** | `4` separate trips | `1` batched gate trip | **`75%` reduction in rider trips** |
| **Average Gate Dwell Time** | `~9.0 mins` | `~2.5 mins` (Unified QR) | **`72%` faster rider turnaround** |
| **Promotional Discount Burn** | High coupon dependency | `₹0` (funded by batching) | **Sustainable margin expansion** |

---

## 🚀 Local Installation & Setup

### Prerequisites
- **Python 3.10+** installed on your system.
- A valid **Google Gemini API Key** (`GEMINI_API_KEY`).
- *(Optional)* A **Swiggy MCP OAuth 2.1 Bearer Token** for live tool execution against `https://mcp.swiggy.com/food` or `https://mcp.swiggy.com/dineout`.

### Step-by-Step Guide

1. **Clone the repository**
   ```bash
   git clone [https://github.com/](https://github.com/)<your-username>/swiggy-campus-batch-ai.git
   cd swiggy-campus-batch-ai
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv

   # Windows (PowerShell):
   venv\Scripts\Activate.ps1

   # macOS / Linux:
   source venv/bin/activate
   ```

3. **Install required Python packages**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables** *(Never commit `.env` to Git)*
   - Create a `.env` file in the root directory (matching `.env.example`):
     ```env
     GEMINI_API_KEY=your_actual_gemini_api_key_here
     ```

5. **Launch the application**
   ```bash
   python backend.py
   ```
   - The Uvicorn server starts at **`http://127.0.0.1:8000`**.
   - Open **`http://127.0.0.1:8000`** in your browser to test the Crave AI builder, Hostel Gate Batch pool, Gate Pass QR, Dineout Squad planner, and MCP console.

---

## 🔒 Competition Compliance Notice
This project was built as a functional prototype for **Swiggy Food for Thought 2.0**. Per competition terms and usage guidelines, this repository and its walkthrough materials are maintained privately and must not be publicly published or showcased without prior approval from Swiggy.
