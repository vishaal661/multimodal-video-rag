import os
import cv2
import imagehash
from PIL import Image
from faster_whisper import WhisperModel

# 1. Video-la irundhu Audio-va timestamps-oda text-aa maathum
def extract_transcript(video_path: str):
    print("Loading Faster-Whisper model...")
    # CPU-la smooth-aa run aaga 'base' + 'int8' use panrom (8GB RAM-ku safe)
    model = WhisperModel("base", device="cpu", compute_type="int8")
    
    print(f"Transcribing audio from: {video_path}...")
    segments, _ = model.transcribe(video_path, beam_size=5)
    
    transcript_data = []
    for segment in segments:
        entry = {
            "start": round(segment.start, 2),
            "end": round(segment.end, 2),
            "text": segment.text.strip()
        }
        transcript_data.append(entry)
        print(f"[{entry['start']}s -> {entry['end']}s] {entry['text']}")
        
    return transcript_data

# 2. Duplicate frames-a skip panni screen maarura keyframes-a mattum save pannum
def extract_keyframes(video_path: str, output_dir: str, sample_rate_sec: int = 2, hash_threshold: int = 8):
    os.makedirs(output_dir, exist_ok=True)
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    if not fps or fps <= 0:
        fps = 30.0
        
    frame_interval = int(fps * sample_rate_sec)
    prev_hash = None
    saved_frames = []
    frame_count = 0

    print("\nExtracting unique keyframes...")
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
            
        if frame_count % frame_interval == 0:
            timestamp = round(frame_count / fps, 2)
            pil_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            curr_hash = imagehash.phash(pil_img)
            
            # Screen maarirundha mattum save pannu
            if prev_hash is None or (curr_hash - prev_hash) > hash_threshold:
                frame_filename = f"frame_{timestamp}s.jpg"
                frame_path = os.path.join(output_dir, frame_filename)
                cv2.imwrite(frame_path, frame)
                
                saved_frames.append({"timestamp": timestamp, "path": frame_path})
                prev_hash = curr_hash
                print(f"Saved keyframe at {timestamp}s -> {frame_filename}")
                
        frame_count += 1

    cap.release()
    return saved_frames

# Direct-aa test panradhukku
if __name__ == "__main__":
    sample_video = "data/videos/sample.mp4"
    if os.path.exists(sample_video):
        transcript = extract_transcript(sample_video)
        frames = extract_keyframes(sample_video, "data/frames/sample")
        print(f"\nSUCCESS! Total Audio Segments: {len(transcript)} | Unique Frames: {len(frames)}")
    else:
        print(f"Video kaanom! Oru chinna .mp4 video-va '{sample_video}'-la podunga.")