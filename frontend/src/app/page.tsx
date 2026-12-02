"use client";
import { useState, useRef, useEffect } from "react";

interface TimestampMatch {
  score: number;
  type: "audio" | "visual";
  start: number;
  end: number;
  content: string;
  frame_path: string | null;
}

interface SearchResponse {
  answer?: string;
  timestamps?: TimestampMatch[];
  error?: string;
}

export default function VideoIntelApp() {
  const [videoId, setVideoId] = useState("");
  const [videoUrl, setVideoUrl] = useState("");
  const [totalChunks, setTotalChunks] = useState<number | null>(null);
  const [uploading, setUploading] = useState(false);
  const [loadingMsg, setLoadingMsg] = useState("");

  const [ytUrl, setYtUrl] = useState("");

  const [query, setQuery] = useState("");
  const [searching, setSearching] = useState(false);
  const [result, setResult] = useState<SearchResponse | null>(null);

  const [language, setLanguage] = useState<"english" | "tanglish">("english");
  const [summary, setSummary] = useState("");
  const [noteImageUrl, setNoteImageUrl] = useState("");
  const [summarizing, setSummarizing] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);

  const videoRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    return () => {
      if (typeof window !== "undefined") {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  const speakText = (text: string) => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      alert("Voice synthesis not supported in this browser.");
      return;
    }

    if (isSpeaking) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }

    const cleanText = text
      .replace(/[*#_`•]/g, "")
      .replace(/->/g, " to ")
      .replace(/\[\d+(\.\d+)?s\]/g, "");

    const utterance = new SpeechSynthesisUtterance(cleanText);
    const voices = window.speechSynthesis.getVoices();
    const indianVoice = voices.find((v) => v.lang.includes("en-IN"));
    if (indianVoice) utterance.voice = indianVoice;

    utterance.rate = 0.95;
    utterance.pitch = 1.0;
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);

    window.speechSynthesis.cancel();
    setIsSpeaking(true);
    window.speechSynthesis.speak(utterance);
  };

  const resetWorkspace = () => {
    setResult(null);
    setSummary("");
    setNoteImageUrl("");
    window.speechSynthesis.cancel();
    setIsSpeaking(false);
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setLoadingMsg("Uploading & indexing local MP4 audio + keyframes...");
    resetWorkspace();

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("http://localhost:8000/upload", {
        method: "POST",
        body: formData,
      });
      if (!res.ok) throw new Error("Server error");
      const data = await res.json();
      setVideoId(data.video_id);
      setVideoUrl(data.video_url);
      setTotalChunks(data.total_chunks);
    } catch (err) {
      alert("Upload failed! Check FastAPI terminal for details.");
    } finally {
      setUploading(false);
    }
  };

  const handleYoutubeIndex = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ytUrl.trim()) return;
    setUploading(true);
    setLoadingMsg("Downloading YouTube video & indexing audio + visual frames...");
    resetWorkspace();

    try {
      const res = await fetch("http://localhost:8000/youtube", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: ytUrl.trim() }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "YouTube indexing failed");
      setVideoId(data.video_id);
      setVideoUrl(data.video_url);
      setTotalChunks(data.total_chunks);
      setYtUrl("");
    } catch (err: any) {
      alert(err.message || "YouTube indexing failed! Check FastAPI terminal.");
    } finally {
      setUploading(false);
    }
  };

  const handleSummarize = async (selectedLang: "english" | "tanglish" = language) => {
    if (!videoId) return;
    setSummarizing(true);
    window.speechSynthesis.cancel();
    setIsSpeaking(false);

    try {
      const res = await fetch("http://localhost:8000/summarize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ video_id: videoId, language: selectedLang }),
      });
      const data = await res.json();
      if (data.summary) setSummary(data.summary);
      if (data.note_image_url) {
        setNoteImageUrl(`${data.note_image_url}?t=${Date.now()}`);
      }
    } catch (err) {
      alert("Summarization failed!");
    } finally {
      setSummarizing(false);
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim() || !videoId) return;
    setSearching(true);
    window.speechSynthesis.cancel();
    setIsSpeaking(false);

    try {
      const res = await fetch("http://localhost:8000/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ video_id: videoId, query }),
      });
      const data = await res.json();
      setResult(data);
    } catch (err) {
      alert("Search failed!");
    } finally {
      setSearching(false);
    }
  };

  const jumpToTimestamp = (seconds: number) => {
    if (videoRef.current) {
      videoRef.current.currentTime = seconds;
      videoRef.current.play();
    }
  };

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 p-6 md:p-10">
      <div className="max-w-6xl mx-auto space-y-6">
        {/* Header with YouTube URL Input + Local MP4 Upload */}
        <header className="flex flex-col lg:flex-row justify-between items-start lg:items-center gap-4 border-b border-slate-800 pb-5">
          <div>
            <h1 className="text-2xl font-bold text-cyan-400 tracking-tight">
              Multimodal Video Intelligence Engine
            </h1>
            <p className="text-xs text-slate-400 mt-1">
              YouTube & MP4 Indexing · Timestamp Search · English/Tanglish Notes + Diagram
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5 w-full lg:w-auto">
            {/* YouTube Link Input */}
            <form onSubmit={handleYoutubeIndex} className="flex gap-2 flex-1 sm:w-80">
              <input
                type="url"
                value={ytUrl}
                onChange={(e) => setYtUrl(e.target.value)}
                placeholder="Paste YouTube lecture link..."
                disabled={uploading}
                className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-red-500"
              />
              <button
                type="submit"
                disabled={uploading || !ytUrl.trim()}
                className="bg-red-600 hover:bg-red-500 disabled:opacity-50 px-3.5 py-2 rounded-lg text-xs font-semibold transition shrink-0"
              >
                Index YouTube
              </button>
            </form>

            <span className="text-center text-xs text-slate-500">or</span>

            {/* Local MP4 Upload */}
            <label className="bg-cyan-600 hover:bg-cyan-500 transition px-4 py-2 rounded-lg cursor-pointer text-xs font-semibold text-center shrink-0">
              Upload .MP4
              <input
                type="file"
                accept="video/mp4"
                onChange={handleUpload}
                disabled={uploading}
                className="hidden"
              />
            </label>
          </div>
        </header>

        {!videoUrl && !uploading && (
          <div className="border border-dashed border-slate-800 rounded-2xl p-16 text-center space-y-2 bg-slate-900/40">
            <p className="text-slate-300 font-medium">No video indexed yet</p>
            <p className="text-xs text-slate-500">
              Paste a short YouTube tutorial link above or upload a local .mp4 file to get started.
            </p>
          </div>
        )}

        {uploading && (
          <div className="border border-cyan-900/60 bg-cyan-950/20 rounded-2xl p-12 text-center space-y-2">
            <p className="text-cyan-400 font-semibold animate-pulse">
              {loadingMsg || "Processing video..."}
            </p>
            <p className="text-xs text-slate-400">
              Check your FastAPI terminal for live download, Whisper & Vision AI progress.
            </p>
          </div>
        )}

        {videoUrl && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Left Column: Video Player + Summary + Handwritten Note Image */}
            <div className="lg:col-span-7 space-y-5">
              <div className="bg-slate-900 p-4 rounded-xl border border-slate-800 space-y-3">
                <video
                  ref={videoRef}
                  src={videoUrl}
                  controls
                  className="w-full rounded-lg bg-black aspect-video"
                />
                <div className="flex flex-wrap justify-between items-center gap-3 text-xs text-slate-400 px-1">
                  <span>
                    Video ID: <strong className="text-slate-200">{videoId}</strong>
                  </span>

                  <div className="flex items-center gap-2">
                    <div className="flex bg-slate-950 p-1 rounded-lg border border-slate-700">
                      <button
                        type="button"
                        onClick={() => setLanguage("english")}
                        className={`px-2.5 py-1 rounded-md font-semibold transition ${
                          language === "english"
                            ? "bg-cyan-600 text-white"
                            : "text-slate-400 hover:text-white"
                        }`}
                      >
                        English
                      </button>
                      <button
                        type="button"
                        onClick={() => setLanguage("tanglish")}
                        className={`px-2.5 py-1 rounded-md font-semibold transition ${
                          language === "tanglish"
                            ? "bg-cyan-600 text-white"
                            : "text-slate-400 hover:text-white"
                        }`}
                      >
                        Tanglish
                      </button>
                    </div>

                    <button
                      onClick={() => handleSummarize(language)}
                      disabled={summarizing}
                      className="bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white px-3.5 py-1.5 rounded-md font-semibold transition"
                    >
                      {summarizing ? "Generating..." : "Generate Study Notes"}
                    </button>
                  </div>
                </div>
              </div>

              {summary && (
                <div className="bg-slate-900 p-5 rounded-xl border border-emerald-800/60 space-y-3">
                  <div className="flex justify-between items-center">
                    <h2 className="text-sm font-bold text-emerald-400 uppercase tracking-wider">
                      Video Summary ({language.toUpperCase()})
                    </h2>
                    <button
                      onClick={() => speakText(summary)}
                      className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                        isSpeaking
                          ? "bg-red-600 hover:bg-red-500 text-white"
                          : "bg-slate-800 hover:bg-slate-700 text-emerald-300 border border-emerald-600/40"
                      }`}
                    >
                      {isSpeaking ? "Stop Voice" : "Listen in Voice"}
                    </button>
                  </div>
                  <div className="text-sm text-slate-200 leading-relaxed whitespace-pre-line">
                    {summary}
                  </div>
                </div>
              )}

              {noteImageUrl && (
                <div className="bg-slate-900 p-5 rounded-xl border border-amber-700/50 space-y-3">
                  <div className="flex justify-between items-center">
                    <h2 className="text-sm font-bold text-amber-400 uppercase tracking-wider">
                      Handwritten Note ({language.toUpperCase()})
                    </h2>
                    <a
                      href={noteImageUrl}
                      download={`${videoId}_${language}_notes.png`}
                      target="_blank"
                      rel="noreferrer"
                      className="bg-amber-600 hover:bg-amber-500 text-white px-3 py-1.5 rounded-lg text-xs font-semibold transition"
                    >
                      Download Note Image
                    </a>
                  </div>
                  <div className="rounded-lg overflow-hidden border border-slate-700 bg-white">
                    <img
                      src={noteImageUrl}
                      alt="Handwritten Study Notes with Diagram"
                      className="w-full h-auto"
                    />
                  </div>
                </div>
              )}
            </div>

            {/* Right Column: Semantic Timestamp Search */}
            <div className="lg:col-span-5 bg-slate-900 p-4 rounded-xl border border-slate-800 flex flex-col justify-between min-h-[450px]">
              <div className="space-y-4 overflow-y-auto max-h-[420px] pr-1">
                {!result && (
                  <p className="text-xs text-slate-500 text-center mt-28">
                    Ask a question below about anything spoken or shown on screen.
                  </p>
                )}

                {result?.error && (
                  <div className="bg-red-950/50 border border-red-800 text-red-300 p-3 rounded-lg text-xs">
                    {result.error}
                  </div>
                )}

                {result?.answer && (
                  <div className="bg-slate-800/90 p-4 rounded-lg text-sm leading-relaxed border border-slate-700 space-y-2">
                    <div className="flex justify-between items-center">
                      <p className="font-semibold text-cyan-400 text-xs uppercase tracking-wider">
                        AI Grounded Answer
                      </p>
                      <button
                        onClick={() => speakText(result.answer!)}
                        className="text-[11px] bg-slate-700 hover:bg-slate-600 text-cyan-300 px-2 py-0.5 rounded"
                      >
                        {isSpeaking ? "Stop" : "Read Aloud"}
                      </button>
                    </div>
                    <p className="whitespace-pre-line text-slate-200">{result.answer}</p>
                  </div>
                )}

                {result?.timestamps && result.timestamps.length > 0 && (
                  <div className="space-y-2">
                    <p className="text-xs uppercase tracking-wider text-slate-400 font-medium">
                      Matched Moments (Click to Jump)
                    </p>
                    {result.timestamps.map((t, idx) => (
                      <button
                        key={idx}
                        onClick={() => jumpToTimestamp(t.start)}
                        className="w-full text-left bg-slate-800/50 hover:bg-slate-800 transition p-3 rounded-lg border border-slate-700/80 flex justify-between items-start gap-3 group"
                      >
                        <span className="text-xs text-slate-300 line-clamp-2 group-hover:text-white">
                          {t.content}
                        </span>
                        <span
                          className={`px-2 py-1 rounded text-[11px] font-mono shrink-0 ${
                            t.type === "visual"
                              ? "bg-purple-500/20 text-purple-300 border border-purple-500/30"
                              : "bg-cyan-500/20 text-cyan-300 border border-cyan-500/30"
                          }`}
                        >
                          {t.start}s · {t.type}
                        </span>
                      </button>
                    ))}
                  </div>
                )}
              </div>

              <form onSubmit={handleSearch} className="flex gap-2 pt-3 mt-3 border-t border-slate-800">
                <input
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Ask about speech, slides, or code..."
                  className="flex-1 bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-cyan-500"
                />
                <button
                  type="submit"
                  disabled={searching}
                  className="bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 px-4 py-2 rounded-lg text-sm font-medium transition"
                >
                  {searching ? "..." : "Search"}
                </button>
              </form>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}