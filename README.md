# Multimodal Video Intelligence Engine

An end-to-end Multimodal RAG & Study Note Generation system that indexes both **spoken audio** and **visual screen content** (slides, code, diagrams) from YouTube links or local MP4 files.

## Key Features
- **Multimodal Indexing:** Extracts timestamped audio transcripts (`faster-whisper` / YouTube Captions) and deduplicated visual keyframes (`OpenCV` + perceptual hashing + `Gemini Vision`).
- **Semantic Timestamp Search:** Vector similarity search (`gemini-embedding-001`) that answers questions with exact clickable timestamps (`[12.5s]`) to jump directly to the relevant video moment.
- **Bilingual Study Notes (English & Tanglish):** Generates structured exam-ready notes (**Definition, Key Features, Flow Diagram, Explanation**).
- **Handwritten Note Image Generator:** Dynamically renders ruled-notebook study sheets with hand-drawn flow diagrams using `Pillow`.
- **Voice Read-Aloud:** Built-in browser speech synthesis (`Web Speech API`) for hands-free listening.

## Tech Stack
- **Backend:** Python, FastAPI, Google GenAI SDK (`gemini-3.5-flash-lite`, `gemini-embedding-001`), Faster-Whisper, OpenCV, Pillow, `yt-dlp`
- **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS

## Local Setup

### 1. Backend
```bash
cd backend
python -m venv ../venv
../venv/Scripts/activate
pip install -r requirements.txt