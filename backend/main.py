import os
import shutil
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from extractor import extract_transcript, extract_keyframes
from vision_indexer import build_multimodal_index, search_video_index, summarize_video_index
from youtube_loader import download_youtube_video

app = FastAPI(title="Multimodal Video Intelligence API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("data/videos", exist_ok=True)
os.makedirs("data/frames", exist_ok=True)
os.makedirs("data/indexes", exist_ok=True)
os.makedirs("data/notes", exist_ok=True)

app.mount("/media", StaticFiles(directory="data"), name="media")

class YoutubeRequest(BaseModel):
    url: str

class SearchRequest(BaseModel):
    video_id: str
    query: str

class SummarizeRequest(BaseModel):
    video_id: str
    language: str = "english"

@app.get("/")
def health_check():
    return {"status": "Multimodal Video RAG Backend Running"}

@app.post("/upload")
async def upload_video(file: UploadFile = File(...)):
    video_id = os.path.splitext(file.filename)[0].replace(" ", "_")
    video_path = f"data/videos/{video_id}.mp4"
    frames_dir = f"data/frames/{video_id}"
    index_path = f"data/indexes/{video_id}.json"

    with open(video_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    transcript = extract_transcript(video_path)
    frames = extract_keyframes(video_path, frames_dir)
    total_chunks = build_multimodal_index(video_id, transcript, frames, index_path)

    return {
        "status": "indexed",
        "video_id": video_id,
        "video_url": f"http://localhost:8000/media/videos/{video_id}.mp4",
        "total_chunks": total_chunks
    }

@app.post("/youtube")
async def process_youtube(req: YoutubeRequest):
    try:
        video_id, video_path, title = download_youtube_video(req.url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"YouTube download failed: {str(e)}")

    frames_dir = f"data/frames/{video_id}"
    index_path = f"data/indexes/{video_id}.json"

    transcript = extract_transcript(video_path)
    frames = extract_keyframes(video_path, frames_dir)
    total_chunks = build_multimodal_index(video_id, transcript, frames, index_path)

    return {
        "status": "indexed",
        "video_id": video_id,
        "title": title,
        "video_url": f"http://localhost:8000/media/videos/{video_id}.mp4",
        "total_chunks": total_chunks
    }

@app.post("/search")
async def search_video(req: SearchRequest):
    index_path = f"data/indexes/{req.video_id}.json"
    if not os.path.exists(index_path):
        return {"error": "Video index not found"}
    return search_video_index(req.query, index_path)

@app.post("/summarize")
async def summarize_video(req: SummarizeRequest):
    index_path = f"data/indexes/{req.video_id}.json"
    if not os.path.exists(index_path):
        return {"error": "Video index not found"}
    return summarize_video_index(req.video_id, index_path, req.language)