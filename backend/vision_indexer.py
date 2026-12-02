import os
import time
import json
from pathlib import Path
import numpy as np
from PIL import Image
from google import genai
from dotenv import load_dotenv

from note_generator import create_handwritten_note

# Load GEMINI_API_KEY from root .env file (D:\multimodal-video-rag\.env)
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def call_with_retry(fn, max_retries: int = 3):
    """Automatically waits and retries when hitting the Gemini 15 RPM free-tier limit."""
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                wait_sec = 30
                print(f"Rate limit hit (15 RPM). Waiting {wait_sec}s before retry {attempt + 1}/{max_retries}...")
                time.sleep(wait_sec)
            else:
                raise e
    raise RuntimeError("Max retries exceeded due to Gemini API rate limit.")

def analyze_frame_with_vision(image_path: str) -> str:
    """Extracts visible text, code, formulas, and diagrams from a video frame."""
    img = Image.open(image_path)
    prompt = (
        "Analyze this video frame concisely. Extract any visible text, code snippets, "
        "formulas, UI elements, or diagrams. Describe what is happening visually in 2-3 sentences."
    )
    def _run():
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=[img, prompt]
        )
        return response.text.strip()

    result = call_with_retry(_run)
    time.sleep(4.2)  # Stay safely within the 15 requests/min free-tier quota
    return result

def get_embedding(text: str) -> list[float]:
    """Generates vector embeddings for text chunks and queries."""
    def _run():
        result = client.models.embed_content(
            model="gemini-embedding-001",
            contents=text
        )
        return result.embeddings[0].values

    return call_with_retry(_run)

def build_multimodal_index(video_id: str, transcript: list, frames: list, index_path: str):
    """Combines timestamped audio transcripts and visual frame descriptions into one searchable index."""
    records = []

    print("\nIndexing audio segments...")
    for seg in transcript:
        if len(seg["text"]) < 5:
            continue
        emb = get_embedding(seg["text"])
        records.append({
            "video_id": video_id,
            "type": "audio",
            "start": seg["start"],
            "end": seg["end"],
            "content": seg["text"],
            "frame_path": None,
            "embedding": emb
        })

    # Sample up to 20 evenly spaced unique keyframes for long videos
    if len(frames) > 20:
        step = len(frames) // 20
        frames = frames[::step][:20]

    print(f"Analyzing & indexing {len(frames)} visual keyframes with Vision AI...")
    for frame in frames:
        print(f" -> Vision AI reading frame at {frame['timestamp']}s...")
        visual_desc = analyze_frame_with_vision(frame["path"])
        emb = get_embedding(visual_desc)
        records.append({
            "video_id": video_id,
            "type": "visual",
            "start": frame["timestamp"],
            "end": frame["timestamp"] + 2.0,
            "content": visual_desc,
            "frame_path": frame["path"],
            "embedding": emb
        })

    os.makedirs(os.path.dirname(index_path), exist_ok=True)
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
    return len(records)

def search_video_index(query: str, index_path: str, top_k: int = 4):
    """Retrieves top timestamped matches via cosine similarity and generates a grounded answer."""
    with open(index_path, "r", encoding="utf-8") as f:
        records = json.load(f)

    if not records:
        return {"answer": "No indexed audio or visual data found in this video.", "timestamps": []}

    query_emb = np.array(get_embedding(query))
    scored = []
    for rec in records:
        rec_emb = np.array(rec["embedding"])
        score = float(np.dot(query_emb, rec_emb) / (np.linalg.norm(query_emb) * np.linalg.norm(rec_emb)))
        scored.append((score, rec))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_matches = [
        {
            "score": round(s, 3),
            "type": r["type"],
            "start": r["start"],
            "end": r["end"],
            "content": r["content"],
            "frame_path": r["frame_path"]
        }
        for s, r in scored[:top_k]
    ]

    context = "\n".join([f"[{m['start']}s - {m['type'].upper()}]: {m['content']}" for m in top_matches])
    answer_prompt = f"""Answer the user's question using ONLY the video context below. 
Always cite exact timestamps like [12.5s].

Context:
{context}

Question: {query}"""
    
    ans = call_with_retry(
        lambda: client.models.generate_content(model="gemini-3.5-flash-lite", contents=answer_prompt)
    )
    return {"answer": ans.text, "timestamps": top_matches}

def summarize_video_index(video_id: str, index_path: str, language: str = "english"):
    """Generates structured study notes (Definition, Key Features, Diagram, Explanation) in English or Tanglish."""
    with open(index_path, "r", encoding="utf-8") as f:
        records = json.load(f)

    if not records:
        return {"summary": "No content found to summarize.", "note_image_url": None}

    records.sort(key=lambda x: x["start"])
    timeline_text = "\n".join(
        [f"[{r['start']}s - {r['type'].upper()}]: {r['content']}" for r in records]
    )

    if language.lower() == "tanglish":
        lang_instruction = (
            "Write strictly in natural, easy-to-understand Tanglish (Tamil words written in English script, "
            "keeping technical keywords in English). Example style: 'Indha video-la namma X pathi paaka porom...'"
        )
    else:
        lang_instruction = (
            "Write in clear, concise, exam-ready standard English."
        )

    summary_prompt = f"""Analyze the exact video timeline below and extract structured study notes strictly from the video content.
{lang_instruction}

Return ONLY valid JSON with this exact structure (no markdown code fences):
{{
  "title": "Short topic title from the video",
  "definition": "Clear 2-3 sentence definition of the main concept taught in the video",
  "key_features": [
    "Key point or feature 1 from the video",
    "Key point or feature 2 from the video",
    "Key point or feature 3 from the video",
    "Key point or feature 4 from the video"
  ],
  "diagram_nodes": [
    "Step/Block 1",
    "Step/Block 2",
    "Step/Block 3"
  ],
  "explanation": "Clear 4-5 sentence step-by-step explanation of how the concept/code in the video works"
}}

Video Timeline:
{timeline_text}"""

    ans = call_with_retry(
        lambda: client.models.generate_content(
            model="gemini-3.5-flash-lite", contents=summary_prompt
        )
    )

    raw_text = ans.text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        note_data = json.loads(raw_text)
    except Exception:
        note_data = {
            "title": video_id,
            "definition": raw_text[:250],
            "key_features": ["Extracted from video audio and visual frames."],
            "diagram_nodes": ["Input Video", "Processing", "Output"],
            "explanation": raw_text
        }

    # Generate handwritten notebook image with Definition, Key Features, Diagram & Explanation
    create_handwritten_note(video_id, note_data, language=language.lower())

    formatted_summary = (
        f"1. Definition:\n{note_data.get('definition', '')}\n\n"
        f"2. Key Features:\n" + "\n".join([f"• {f}" for f in note_data.get("key_features", [])]) + "\n\n"
        f"3. Flow / Architecture:\n" + " -> ".join(note_data.get("diagram_nodes", [])) + "\n\n"
        f"4. Explanation:\n{note_data.get('explanation', '')}"
    )

    return {
        "summary": formatted_summary,
        "note_image_url": f"http://localhost:8000/media/notes/{video_id}_{language.lower()}_notes.png"
    }