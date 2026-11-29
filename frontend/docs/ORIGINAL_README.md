# 🎯 NextRound AI - AI Interview Copilot

An AI-powered interview preparation platform that analyzes resumes, identifies skill gaps, conducts personalized voice interviews, and generates detailed AI performance reports.

---

## 🚀 Live Demo

🌐 Frontend: https://next-round-ai-frontend.vercel.app/
(currently out of service)

📄 Backend API: https://nextroundai-backend-production.up.railway.app/docs
(currently out of service)

---

## 🚀 Overview

NextRound AI helps candidates prepare for technical interviews through personalized AI-driven interview sessions.

The platform analyzes resumes against job descriptions, identifies missing skills, generates adaptive interview questions, evaluates spoken answers using LLMs, and produces comprehensive interview reports.

---

## ✨ Key Features

### 👤 Candidate Features

- Secure JWT Authentication
- Resume Upload (PDF)
- Job Description Upload
- Resume Analysis
- Job Analysis
- AI Skill Gap Detection
- Hiring Readiness Score
- Personalized Interview Generation
- AI Voice Interview
- Resume Interrupted Interviews
- Interview History
- AI Interview Report
- PDF Report Download
- Profile Dashboard

---

### 🤖 AI Features

- Resume Parsing
- Resume & JD Matching
- Skill Gap Analysis
- Personalized Question Generation
- Dynamic Interview Flow
- Answer Evaluation
- AI Hiring Recommendation
- Overall Performance Analysis
- Personalized Feedback

---

### 🎙️ Interview Features

- Voice-based AI Interview
- Automatic Speech Recognition
- Text-to-Speech Interviewer
- Live Question Highlighting
- Auto Submission
- Adjustable Voice Speed
- Interview Settings
- Real-Time Interview Flow

---

## 🏗️ System Architecture

![Architecture](../public/readme/architecture.png)

---

## 🔄 Workflow

![Workflow](../public/readme/workflow.png)

### AI Interview Workflow

1. User Login
2. Upload Resume
3. Upload Job Description
4. AI Resume Analysis
5. AI Job Analysis
6. Skill Gap Analysis
7. Generate Personalized Interview
8. Voice Interview
9. AI Evaluation
10. Final Interview Report
11. Download PDF

---

## 🖼️ Screenshots

<details>
<summary>Click to View Screenshots ▼</summary>

### Landing Page

![Landing](../public/readme/landing.png)

### Dashboard

![Dashboard](../public/readme/dashboard.png)

### Resume Upload

![Resume](../public/readme/resume-upload.png)

### Job Description

![Job](../public/readme/job-upload.png)

### Skill Gap Analysis

![Analysis](../public/readme/analysis.png)

### AI Generated Interview

![Interview Preview](../public/readme/interview-preview.png)

### Voice Interview

![Interview](../public/readme/interview.png)

### Interview Report

![Report](../public/readme/report.png)

### Interview History

![History](../public/readme/history.png)

### Profile

![Profile](../public/readme/profile.png)

</details>

---

## 🛠️ Tech Stack

### Frontend

Next.js • React • TypeScript • Tailwind CSS • Framer Motion

### Backend

FastAPI • Python • MongoDB • Motor

### AI Stack

LangChain

LangGraph

OpenRouter

OpenAI Compatible APIs

LLMs

Prompt Engineering

Structured Outputs

### Database

MongoDB Atlas

### Cloud Services

Cloudinary

Railway

Vercel

### Other Tools

JWT Authentication

Speech Recognition API

Speech Synthesis API

jsPDF

Git & GitHub

---

## 📂 Project Structure

```text
frontend/
backend/

backend/
├── api/
├── services/
├── repositories/
├── database/
├── schemas/
├── models/

frontend/
├── app/
├── components/
├── services/
├── providers/
├── hooks/
```

---

## 🔐 Environment Variables

```env
MONGO_URI=

OPENROUTER_API_KEY=

PRIMARY_MODEL=

FALLBACK_MODEL_1=

FALLBACK_MODEL_2=

JWT_SECRET_KEY=

CLOUDINARY_CLOUD_NAME=

CLOUDINARY_API_KEY=

CLOUDINARY_API_SECRET=
```

---

## ⚙️ Local Setup

```bash
git clone ...
```

```bash
cd backend

pip install -r requirements.txt

uvicorn app.main:app --reload
```

```bash
cd frontend

npm install

npm run dev
```

---

## 🚀 Deployment

Frontend → Vercel

Backend → Railway

Database → MongoDB Atlas

Cloud Storage → Cloudinary

---

## 🎯 Future Improvements

- AI Resume Optimizer
- AI Cover Letter Generator
- Company-specific Interview Modes
- Live Coding Interviews
- Multi-language Interviews
- Recruiter Dashboard
- Team Interview Analytics

---

## 👨‍💻 Author

**Shivam Sharma**

Built with ❤️ using FastAPI, Next.js, LangChain, LangGraph, OpenRouter, MongoDB, Railway, and Vercel.
