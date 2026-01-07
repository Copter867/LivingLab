import streamlit as st
import google.generativeai as genai
import os
import json
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

st.set_page_config(page_title="AI Audio Intake (Gemini Native)", page_icon="🎙️")
st.title("🎙️ ระบบถอดบทเรียน (Gemini 1.5 Flash)")
st.info("System: Upload -> Gemini Cloud Processing (ไม่ใช้พื้นที่เครื่อง)")

# ==============================================================================
# 1. SETUP API KEY
# ==============================================================================
with st.sidebar:
    st.header("⚙️ Configuration")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        api_key = st.text_input("Gemini API Key", type="password")
        
    st.divider()
    st.caption("✅ วิธีนี้รองรับไฟล์ใหญ่สูงสุด 9 ชั่วโมง")
    st.caption("✅ ไม่ต้องใช้ FFmpeg ในเครื่อง")
    st.caption("✅ ไม่เปลืองพื้นที่ Hard Disk")

# ==============================================================================
# 2. CORE FUNCTION: GEMINI NATIVE UPLOAD
# ==============================================================================
def process_audio_direct(file_obj, api_key):
    genai.configure(api_key=api_key)
    
    # 1. Upload directly from memory/temp (saves disk space)
    # เราต้อง save ลง temp ชั่วคราวเพื่อให้ library google อ่านได้
    # แต่เราจะลบทันทีที่ upload เสร็จ
    
    temp_filename = "temp_upload_file" + os.path.splitext(file_obj.name)[1]
    with open(temp_filename, "wb") as f:
        f.write(file_obj.getbuffer())
        
    try:
        st.toast("กำลังอัปโหลดขึ้น Google Cloud...", icon="☁️")
        audio_file = genai.upload_file(path=temp_filename)
        
        # ลบไฟล์ในเครื่องทิ้งทันทีเมื่อ upload เสร็จ เพื่อคืนพื้นที่
        os.remove(temp_filename)
        
        # 2. Wait for processing
        progress_text = "Google กำลังประมวลผลไฟล์เสียง..."
        my_bar = st.progress(0, text=progress_text)
        
        while audio_file.state.name == "PROCESSING":
            time.sleep(2)
            audio_file = genai.get_file(audio_file.name)
            my_bar.progress(50, text="รอ AI ฟังไฟล์เสียง...")
            
        if audio_file.state.name == "FAILED":
            raise ValueError("Google Cloud ประมวลผลไฟล์ล้มเหลว")
            
        my_bar.progress(80, text="กำลังถอดความและสรุปข้อมูล...")

        # 3. Generate Content
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        prompt = """
        You are an expert Project Manager Assistant. 
        Listen to this meeting recording carefully (Thai Language).
        
        Task 1: Generate a detailed verbatim transcript.
        Task 2: Extract key information for Sales Intake.
        
        Output format: JSON only.
        {
            "transcript": "Full text of the meeting...",
            "extracted_data": {
                "client_name": "...",
                "project_code": "...",
                "contact_info": "...",
                "strategic_value": "High/Med/Low",
                "lead_source": "...",
                "budget_context": "...",
                "timeline_context": "...",
                "raw_need": "Summarize technical requirements in Thai"
            }
        }
        """
        
        response = model.generate_content(
            [prompt, audio_file],
            generation_config={"response_mime_type": "application/json"}
        )
        
        my_bar.progress(100, text="เสร็จสมบูรณ์!")
        
        # Cleanup Cloud File
        try:
            genai.delete_file(audio_file.name)
        except:
            pass
            
        return json.loads(response.text)
        
    except Exception as e:
        # ถ้า error ก็พยายามลบไฟล์ temp ทิ้ง
        if os.path.exists(temp_filename):
            os.remove(temp_filename)
        raise e

# ==============================================================================
# 3. MAIN UI
# ==============================================================================
uploaded_file = st.file_uploader("📂 อัปโหลดไฟล์เสียง (รับไฟล์ใหญ่ได้)", type=['mp3', 'wav', 'm4a', 'ogg'])

if uploaded_file and api_key:
    if st.button("🚀 เริ่มทำงาน"):
        try:
            with st.spinner("⏳ กำลังทำงาน..."):
                result_json = process_audio_direct(uploaded_file, api_key)

            # Save Results
            if result_json:
                with open("text.json", "w", encoding="utf-8") as f:
                    json.dump({"transcript": result_json.get("transcript", "")}, f, ensure_ascii=False, indent=4)
                
                with open("project_intake.json", "w", encoding="utf-8") as f:
                    json.dump(result_json.get("extracted_data", {}), f, ensure_ascii=False, indent=4)

                st.success("✅ เสร็จสมบูรณ์!")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.subheader("Transcript")
                    st.text_area("Text", result_json.get("transcript", "")[:2000] + "...", height=400)
                with col2:
                    st.subheader("Extracted JSON")
                    st.json(result_json.get("extracted_data", {}))
                    
        except Exception as e:
            st.error(f"เกิดข้อผิดพลาด: {str(e)}")
            st.warning("คำแนะนำ: เช็คพื้นที่ว่างใน Drive C: ของคุณด้วย (ควรเหลืออย่างน้อย 1GB)")