import streamlit as st
import google.generativeai as genai
import os
import json
import time
import subprocess
import shutil
import tempfile
import glob
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

st.set_page_config(page_title="AI Audio Intake (Chunking)", page_icon="🧩")
st.title("🎙️ ระบบถอดบทเรียน (Chunking Pipeline)")
st.info("System: หั่นไฟล์เสียง -> ถอดทีละท่อน -> รวมข้อความ -> สรุป JSON (รองรับไฟล์ยาวไม่จำกัด)")

# ==============================================================================
# 1. SETUP
# ==============================================================================
with st.sidebar:
    st.header("⚙️ Configuration")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        api_key = st.text_input("Gemini API Key", type="password")
    
    if shutil.which("ffmpeg"):
        st.success("✅ FFmpeg: Ready")
    else:
        st.error("⛔ FFmpeg: Not Found (จำเป็นต้องใช้ในโหมดนี้)")
        st.stop()

# ==============================================================================
# 2. HELPER: SPLIT AUDIO (FFMPEG)
# ==============================================================================
def split_audio(input_path, output_dir, segment_time=600):
    """
    หั่นไฟล์เสียงเป็นท่อนๆ ละ 10 นาที (600 วินาที)
    โดยใช้ FFmpeg segment muxer
    """
    # Pattern ชื่อไฟล์ output: part_000.mp3, part_001.mp3, ...
    output_pattern = os.path.join(output_dir, "part_%03d.mp3")
    
    command = [
        "ffmpeg", "-y", "-i", input_path,
        "-f", "segment",          # โหมดหั่นไฟล์
        "-segment_time", str(segment_time), # เวลาต่อท่อน (วินาที)
        "-c", "copy",             # copy stream เลย (เร็วมาก ไม่ต้อง encode ใหม่)
        "-reset_timestamps", "1",
        output_pattern
    ]
    
    try:
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # คืนค่ารายการไฟล์ที่หั่นเสร็จแล้ว (เรียงตามชื่อ)
        chunks = sorted(glob.glob(os.path.join(output_dir, "part_*.mp3")))
        return chunks
    except Exception as e:
        print(f"Split Error: {e}")
        return []

# ==============================================================================
# 3. HELPER: TRANSCRIBE & EXTRACT
# ==============================================================================
def transcribe_chunk(chunk_path, api_key, model_name="gemini-1.5-flash"):
    """ส่งไฟล์เสียงสั้นๆ ไปถอดความ"""
    genai.configure(api_key=api_key)
    
    # Upload
    audio_file = genai.upload_file(path=chunk_path)
    
    # Wait
    while audio_file.state.name == "PROCESSING":
        time.sleep(2)
        audio_file = genai.get_file(audio_file.name)
        
    if audio_file.state.name == "FAILED":
        raise ValueError("Chunk processing failed")

    # Generate Transcript Only (งานเบา)
    model = genai.GenerativeModel(model_name)
    response = model.generate_content(
        ["Please transcribe this audio to Thai text verbatim. Return only the text.", audio_file],
        request_options={"timeout": 600} 
    )
    
    # Cleanup
    try: genai.delete_file(audio_file.name)
    except: pass
    
    return response.text

def extract_from_text(full_text, api_key):
    """สรุป JSON จากข้อความยาวๆ (Text-to-JSON)"""
    genai.configure(api_key=api_key)
    # ใช้ Model ตัวใหญ่หน่อยเพื่อความแม่นยำในการอ่าน Text ยาว
    model = genai.GenerativeModel("gemini-1.5-flash") 
    
    prompt = f"""
    You are an expert Project Manager Assistant.
    
    INPUT: The following is a transcript from a client meeting (Thai).
    "{full_text[:500000]}" ... (truncated if super long)
    
    TASK: Extract Sales Intake Data into JSON.
    
    OUTPUT JSON format:
    {{
        "client_name": "...",
        "project_code": "...",
        "contact_info": "...",
        "strategic_value": "High/Med/Low",
        "lead_source": "...",
        "budget_context": "...",
        "timeline_context": "...",
        "raw_need": "Summarize technical requirements in Thai"
    }}
    """
    
    response = model.generate_content(
        prompt,
        generation_config={"response_mime_type": "application/json"}
    )
    return json.loads(response.text)

# ==============================================================================
# 4. CORE PROCESS (PIPELINE)
# ==============================================================================
def process_pipeline(uploaded_file, api_key):
    status = st.empty()
    progress = st.progress(0)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        # 1. Save Original
        status.info("🔪 Step 1: Saving & Splitting Audio...")
        ext = os.path.splitext(uploaded_file.name)[1]
        if not ext: ext = ".mp3"
        input_path = os.path.join(temp_dir, f"original{ext}")
        
        with open(input_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
            
        # 2. Split into 10-minute chunks
        chunks = split_audio(input_path, temp_dir, segment_time=600) # 600s = 10 mins
        total_chunks = len(chunks)
        
        if total_chunks == 0:
            raise ValueError("FFmpeg splitting failed.")
            
        st.write(f"✂️ หั่นไฟล์ได้ทั้งหมด: {total_chunks} ท่อน")
        
        # 3. Loop Transcribe
        full_transcript = ""
        
        for i, chunk in enumerate(chunks):
            status.info(f"🎧 Step 2: Transcribing Part {i+1}/{total_chunks}...")
            
            # Retry logic per chunk
            for attempt in range(3):
                try:
                    text = transcribe_chunk(chunk, api_key)
                    full_transcript += f"\n[Part {i+1}] {text}\n"
                    break # Success, next chunk
                except Exception as e:
                    if attempt == 2: st.error(f"Part {i+1} Failed: {e}")
                    time.sleep(2)
            
            # Update Progress
            progress.progress(int(((i+1) / total_chunks) * 80))

        # 4. Final Extract
        status.info("🧠 Step 3: Analyzing Full Text & Extracting JSON...")
        progress.progress(90)
        
        extracted_data = extract_from_text(full_transcript, api_key)
        
        status.success("✅ Done!")
        progress.progress(100)
        
        return {
            "transcript": full_transcript,
            "extracted_data": extracted_data
        }

# ==============================================================================
# 5. UI
# ==============================================================================
uploaded_file = st.file_uploader("📂 อัปโหลดไฟล์เสียง (1 ชม. ขึ้นไปสบายมาก)", type=['mp3', 'wav', 'm4a', 'ogg'])

if uploaded_file and api_key:
    if st.button("🚀 เริ่มทำงาน (Chunking Mode)"):
        try:
            result = process_pipeline(uploaded_file, api_key)
            
            # Save
            with open("text.json", "w", encoding="utf-8") as f:
                json.dump({"transcript": result["transcript"]}, f, ensure_ascii=False, indent=4)
            with open("project_intake.json", "w", encoding="utf-8") as f:
                json.dump(result["extracted_data"], f, ensure_ascii=False, indent=4)
            
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("Full Transcript")
                st.text_area("Text", result["transcript"][:5000], height=400)
            with col2:
                st.subheader("Extracted JSON")
                st.json(result["extracted_data"])
                
        except Exception as e:
            st.error(f"Pipeline Error: {e}")