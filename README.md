# 🤖 NextRound AI - AI-Powered Interview Preparation Platform

An end-to-end AI interview preparation platform that helps job seekers analyze their resumes, compare them against job descriptions, identify skill gaps, and practice personalized AI-powered mock interviews with detailed performance reports.

---

## 🚀 Overview

NextRound AI streamlines the interview preparation process by combining Generative AI, LLMs, and AI-powered evaluation into a single platform.

Users can upload their resume, paste a job description, receive AI-generated insights, identify missing skills, practice realistic mock interviews, and obtain comprehensive feedback to improve their hiring readiness.

---

## ✨ Key Features

### 👤 User Features

- Secure JWT Authentication
- Resume Upload & AI Analysis
- Job Description Upload & Analysis
- Skill Gap Detection
- Personalized AI Mock Interviews
- Voice-Based Interview Experience
- AI Interview Reports
- Interview History
- Profile Dashboard
- Theme & Interview Settings

### 🤖 AI Features

- Resume Skill Extraction
- Job Requirement Analysis
- Resume vs Job Skill Matching
- Missing Skills Detection
- AI Interview Question Generation
- AI Answer Evaluation
- Personalized Feedback
- Hiring Readiness Score
- Improvement Recommendations

### 🌐 Platform Features

- Modern SaaS UI
- Responsive Dashboard
- Dark & Light Theme
- Voice Interaction
- Cloud Resume Storage
- Secure Authentication
- Role-Based APIs
- MongoDB Data Persistence

---

## 🏗️ System Architecture

> Architecture diagram will be added soon.

---

## 🔄 Workflow

> Workflow diagram will be added soon.

### Interview Workflow

1. User registers or logs in.
2. Upload resume (PDF).
3. AI analyzes the resume.
4. User uploads a Job Description.
5. AI analyzes job requirements.
6. Resume and Job Description are compared.
7. Skill Gap Analysis is generated.
8. Personalized AI interview is created.
9. User completes the voice-based interview.
10. AI evaluates every response.
11. Final interview report is generated with scores and recommendations.

---

## 🛠️ Tech Stack

### Frontend

<p align="left">
  <img src="https://skillicons.dev/icons?i=nextjs,react,ts,tailwind" />
</p>

### Backend & Database

<p align="left">
  <img src="https://skillicons.dev/icons?i=python,fastapi,mongodb" />
</p>

### AI & Machine Learning

<p align="left">
  <img src="https://skillicons.dev/icons?i=pytorch" />
</p>

### Additional AI Technologies

- 🤖 Large Language Models (OpenRouter)
- 🧠 LangChain
- 🔄 LangGraph
- 🤗 Hugging Face
- 📄 PDF Processing
- 🎤 Speech Recognition API
- 🔊 Browser Text-to-Speech
- ☁️ Cloudinary
- 🔐 JWT Authentication

### Tools & Deployment

<p align="left">
  <img src="https://skillicons.dev/icons?i=git,github,vercel" />
</p>

---

## 📂 Project Structure

```bash
frontend/
├── app/
├── components/
├── services/
├── hooks/
├── lib/

backend/
├── api/
├── services/
├── repositories/
├── schemas/
├── models/
├── core/
├── database/
```

---

## 🔐 Environment Variables

### Frontend (.env.local)

```env
NEXT_PUBLIC_API_URL=
```

### Backend (.env)

```env
OPENROUTER_API_KEY=

PRIMARY_MODEL=

FALLBACK_MODEL_1=

FALLBACK_MODEL_2=

MONGO_URI=

JWT_SECRET=

CLOUDINARY_CLOUD_NAME=

CLOUDINARY_API_KEY=

CLOUDINARY_API_SECRET=
```

---

## ⚙️ Local Setup

Clone the repository:

```bash
git clone https://github.com/yourusername/nextround-ai.git
```

Install frontend dependencies:

```bash
cd frontend
npm install
```

Install backend dependencies:

```bash
cd backend
pip install -r requirements.txt
```

Run the backend:

```bash
uvicorn app.main:app --reload
```

Run the frontend:

```bash
npm run dev
```

Open:

```text
http://localhost:3000
```

---

## 🎯 Future Improvements

- Real-time AI Voice Conversation
- AI Resume Builder
- Multi-language Interviews
- Coding Interview Support
- Live Interview Analytics
- Company-specific Interview Preparation
- Interview Sharing
- Recruiter Dashboard
- Email Reports
- Docker Deployment

---

## 👨‍💻 Author

**Shivam Sharma**

Built as a full-stack AI interview preparation platform using Next.js, FastAPI, MongoDB, LangChain, LangGraph, Hugging Face, OpenRouter LLMs, Cloudinary, and Tailwind CSS.