# 🏥 AI Health Guardian
### Intelligent Health Insurance Analysis & Assistance Platform

![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python)
![Angular](https://img.shields.io/badge/Angular-TypeScript-red?logo=angular)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)
![BM25](https://img.shields.io/badge/Retrieval-BM25-purple)
![Status](https://img.shields.io/badge/Status-Active%20Development-orange)

**AI Health Guardian** is a full-stack health insurance assistance platform designed to help consumers understand insurance policies, analyze hospital bills, review claim decisions, compare insurance documents, and prepare claim-related information.

The platform combines **document processing, rule-based analysis, BM25 information retrieval, and a hybrid conversational assistant** to make complex insurance information easier to understand.

It focuses on providing transparent, evidence-aware insights with references to the original documents.

---

## 🎯 Project Objective

Health insurance documents often contain complex terminology, exclusions, waiting periods, financial conditions, and claim settlement details.

Understanding these documents can be challenging for consumers.

AI Health Guardian aims to simplify this process by providing a centralized platform for:

- Understanding insurance policy conditions
- Identifying important exclusions and waiting periods
- Reviewing hospital billing calculations
- Analyzing insurance claim deductions
- Comparing information across multiple documents
- Preparing claim reconsideration requests
- Answering insurance-related questions

> **Important:** AI Health Guardian provides informational assistance. It does not guarantee insurance coverage, determine claim eligibility, or replace professional advice or insurer decisions.

---

## ✨ Key Features

### 📄 1. Insurance Policy Analyzer

Upload a health insurance policy PDF to extract and review important information.

**Capabilities:**
- Insurance company identification
- Policy number extraction
- Sum insured identification
- Policy start and end dates
- Waiting-period detection
- Co-payment information
- Room-rent conditions
- Exclusion identification
- Source page references

The analyzer helps users locate relevant policy information without manually reviewing every page.

### 🤖 2. Policy Question Answering

Ask questions about an uploaded insurance policy.

**Features:**
- BM25-based document retrieval
- Relevant policy passage identification
- Source page references
- Question-based document searching
- Evidence-aware responses

**Example questions:**

- What is the waiting period?
- What does my policy say about cataract surgery?
- What is the room-rent limit?
- Are dental treatments mentioned in the exclusions?

The system retrieves relevant passages rather than inventing policy conditions.

---

### 🏥 3. Hospital Bill Analyzer

Analyze hospital bills to identify potential billing discrepancies.

**Capabilities:**
- Hospital information extraction
- Itemized expense analysis
- Calculated versus stated total comparison
- Potential duplicate charge detection
- Quantity and unit-rate verification
- Missing information identification
- Billing review alerts
- Downloadable PDF reports

The analyzer highlights charges that may require clarification.

---

### 💰 4. Insurance Claim Analyzer

Review insurance claim settlement and rejection documents.

**Capabilities:**
- Claim information extraction
- Claim status identification
- Claimed amount analysis
- Approved amount analysis
- Deduction breakdown
- Financial reconciliation
- Requested document identification
- Review warnings
- Suggested insurer clarification questions
- Downloadable PDF reports

The system helps consumers understand information contained in insurer decisions.

---

### 🔗 5. Combined Claim Review

Analyze three related documents together:

1. Insurance policy
2. Hospital bill
3. Claim settlement or rejection letter

**Capabilities:**
- Cross-document information comparison
- Extracted policy identifier checks
- Consolidated financial summary
- Document consistency verification
- Deduction-related policy findings
- Waiting-period review
- Exclusion review
- Requested document identification
- Downloadable consolidated reports

This module provides a unified view of information extracted from multiple insurance documents.

---

### 📋 6. Claim Readiness Checker

Help users prepare documents before submitting an insurance claim.

**Features:**
- Claim document checklist
- Document availability tracking
- Missing document identification
- Readiness assessment
- Preparation guidance

Actual document requirements depend on the insurer and claim type.

---

### 📝 7. Claim Appeal Assistant

Assist users in preparing structured insurance claim reconsideration letters.

**Capabilities:**
- Claim information collection
- Disputed deduction documentation
- Supporting information organization
- Reconsideration letter generation
- PDF download
- TXT download

Generated letters should be reviewed and verified before submission.

---

### ⚖️ 8. Insurance Policy Comparison

Compare two health insurance policies side by side.

**Comparison fields include:**
- Insurance company
- Policy number
- Sum insured
- Policy start date
- Policy end date
- Waiting period
- Co-payment
- Room-rent limit
- Exclusions

**Features:**
- Two-PDF upload
- Extracted field comparison
- Matching field identification
- Different field identification
- Unverified field identification
- Source page references
- Comparison summary
- Downloadable PDF comparison report

The comparison focuses on extracted policy wording and does not automatically recommend one policy over another.

---

## 💬 Hybrid Insurance Chatbot

AI Health Guardian includes a hybrid conversational assistant built using **rule-based knowledge and BM25 retrieval**.

The chatbot is designed to support both general insurance questions and document-specific information retrieval.

### Core Capabilities

| Capability | Description |
|---|---|
| Insurance Knowledge | Explains common insurance terminology |
| Consumer Guidance | Provides structured claim-related guidance |
| Platform Assistance | Explains how to use AI Health Guardian |
| Spelling Correction | Recognizes selected spelling mistakes |
| Fuzzy Matching | Matches similar insurance-related terms |
| Conversation Context | Supports basic follow-up instructions |
| Document Retrieval | Searches uploaded policies using BM25 |
| Source References | Displays retrieved passages with page numbers |

### Example Conversation

**User:**
What is co-payment?

**Assistant:**
Co-payment is the portion of an admissible insurance claim that the policyholder must pay.

**User:**
Explain simply.

**Assistant:**
Co-payment means you pay part of an eligible medical bill, while the insurer pays the remaining eligible amount according to your policy.

### Document-Aware Conversation

**User:**
What is my policy waiting period?

**Assistant:**
Please upload your insurance policy PDF so I can retrieve relevant passages.

After a document is uploaded, the chatbot searches the extracted content using BM25 and returns potentially relevant passages with page references.

### Technical Approach

The chatbot does not currently depend on a generative large language model.

Instead, it uses:

- Predefined insurance knowledge
- Intent and keyword matching
- Fuzzy string matching
- Basic conversation history
- BM25 document retrieval
- Structured responses

This approach prioritizes transparency and document-grounded information.

---

## 🛠️ Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| Angular | Frontend application |
| TypeScript | Application logic |
| HTML5 | User interface |
| SCSS | Responsive styling |
| Angular Router | Multi-page navigation |
| Angular Signals | Reactive state management |
| Angular HttpClient | Backend API communication |

### Backend

| Technology | Purpose |
|---|---|
| Python | Backend development |
| FastAPI | REST API framework |
| Pydantic | Request and response validation |
| BM25 | Document information retrieval |
| ReportLab | PDF report generation |
| Uvicorn | ASGI application server |

### Development Tools

- Visual Studio Code
- Git
- GitHub
- PowerShell
- FastAPI Swagger UI

---

## 🏗️ System Architecture

```text
                    USER
                      |
                      v
              Angular Frontend
                      |
          +-----------+-----------+
          |                       |
          v                       v
   Document Analysis       Hybrid Chatbot
          |                       |
          v                       v
      FastAPI REST API <----------+
          |
          +--------------------------+
          |            |             |
          v            v             v
     PDF Processing  Rule Engine  BM25 Retrieval
          |            |             |
          +------------+-------------+
                       |
                       v
              Structured Results
                       |
                       v
               Angular Interface
                       |
                       v
                PDF / TXT Reports
```

---

## 📁 Project Structure

```text
AI-Health-Guardian/
│
├── backend/
│   ├── server.py
│   ├── main.py
│   ├── insurance_chatbot.py
│   ├── insurance_chatbot_api.py
│   ├── policy_comparison.py
│   ├── policy_comparison_api.py
│   ├── policy_comparison_pdf.py
│   ├── policy_comparison_download_api.py
│   └── ...
│
├── frontend/
│   ├── src/
│   │   └── app/
│   │       ├── dashboard/
│   │       ├── policy-analyzer/
│   │       ├── hospital-bill/
│   │       ├── claim-analyzer/
│   │       ├── combined-review/
│   │       ├── claim-readiness/
│   │       ├── claim-appeal/
│   │       ├── policy-comparison/
│   │       ├── ai-chatbot/
│   │       ├── services/
│   │       ├── app.ts
│   │       ├── app.html
│   │       └── app.routes.ts
│   │
│   └── package.json
│
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

Install the following tools:

- Python
- Node.js and npm
- Angular CLI
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/TheAnalyst07/AI-Health-Guardian.git
```

```bash
cd AI-Health-Guardian
```

### 2. Backend Setup

Open the backend directory:

```powershell
cd backend
```

Create a Python virtual environment:

```powershell
python -m venv venv
```

Activate it:

```powershell
.\venv\Scripts\Activate.ps1
```

Install the backend dependencies using the project's dependency configuration.

Start FastAPI:

```powershell
python -m uvicorn server:app --reload --host 127.0.0.1 --port 8000
```

Backend URL:

```text
http://127.0.0.1:8000
```

Swagger API documentation:

```text
http://127.0.0.1:8000/docs
```

### 3. Frontend Setup

Open another terminal:

```powershell
cd frontend
```

Install dependencies:

```powershell
npm install
```

Start Angular:

```powershell
npx ng serve
```

Frontend URL:

```text
http://localhost:4200
```

### 4. Open the Application

Visit:

```text
http://localhost:4200/dashboard
```

Select a tool from the dashboard to begin.

---

## 🔌 Key API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Backend health check |
| POST | `/analyze-policy` | Insurance policy analysis |
| POST | `/ask-policy` | Policy question answering |
| POST | `/hospital-bill/analyze` | Hospital bill analysis |
| POST | `/claim/analyze` | Insurance claim analysis |
| POST | `/combined-claim/analyze` | Combined document review |
| POST | `/claim-readiness/analyze` | Claim readiness analysis |
| POST | `/claim-appeal/analyze` | Claim appeal assistance |
| POST | `/policy-comparison/compare-pdfs` | Compare uploaded policies |
| POST | `/policy-comparison/download-pdf` | Download comparison report |
| POST | `/insurance-chatbot/chat` | Hybrid chatbot |
| GET | `/insurance-chatbot/health` | Chatbot health check |

For the complete API specification, refer to FastAPI Swagger UI.

---

## 🧪 Testing

The project is being developed and tested incrementally.

Development testing includes:

- PDF upload validation
- Policy field extraction
- Hospital bill calculations
- Claim financial reconciliation
- Policy comparison
- PDF report correction
- BM25 passage retrieval
- Source reference verification
- API response validation

Some workflows require further integration and edge-case testing before production deployment.

---

## 🗺️ Development Roadmap

### Implemented Features

- [x] Insurance Policy Analyzer
- [x] BM25 Policy Question Answering
- [x] Hospital Bill Analyzer
- [x] Insurance Claim Analyzer
- [x] Combined Claim Review
- [x] Claim Readiness Checker
- [x] Claim Appeal Assistant
- [x] Insurance Policy Comparison
- [x] Comparison PDF Download
- [x] Multi-page Angular Dashboard
- [x] Hybrid Insurance Chatbot
- [x] Basic Spelling Correction
- [x] Basic Conversation Context

### Planned Improvements

- [ ] Improve BM25 retrieval relevance
- [ ] Enhance conversational context handling
- [ ] Improve document-specific follow-up questions
- [ ] Add secure temporary document sessions
- [ ] Reduce repeated PDF processing
- [ ] Improve automated test coverage
- [ ] Optimize Angular bundle size
- [ ] Refine responsive UI and accessibility
- [ ] Evaluate approved LLM integration options

---

## 🔐 Privacy and Security

Health insurance documents may contain sensitive personal and financial information.

AI Health Guardian is currently a development-stage application.

Before production use, additional safeguards are needed, including:

- Secure document handling
- Appropriate access controls
- Sensitive information protection
- Secure temporary file management
- Data retention policies
- Production security testing

**Do not upload real patient records or confidential insurance documents to an unapproved deployment.**

---

## ⚠️ Disclaimer

AI Health Guardian is an educational and informational software project.

Its automated analysis and retrieved document passages may be incomplete or inaccurate.

The application does not:

- Guarantee insurance coverage
- Determine claim eligibility
- Approve or reject claims
- Replace insurer decisions
- Provide professional medical, legal, or financial advice

Users should verify all information against original documents and relevant insurer requirements.

---

## 👨‍💻 Developer

**Soumyadeep Roy**

Computer Science and Engineering Graduate | Full-Stack Developer | AI/GenAI Enthusiast

**Technical Interests:**
- Full-Stack Application Development
- Artificial Intelligence
- Natural Language Processing
- Document Intelligence
- Information Retrieval
- Backend API Development

**GitHub:** [@TheAnalyst07](https://github.com/TheAnalyst07)

---

## ⭐ Support

If you find this project interesting, consider giving the repository a star.

Feedback, suggestions, and constructive contributions are welcome.

---

<p align="center">
  <strong>AI Health Guardian</strong><br>
  Making Health Insurance Information Easier to Understand
</p>
