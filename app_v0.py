import streamlit as st
import whisper
import tempfile
import os
import time

# --- Page Config ---
st.set_page_config(
    page_title="AI Speech to Text Pro V2",
    page_icon="🎙️",
    layout="centered"
)

# --- Custom CSS ---
st.markdown("""
    <style>
    .big-font {font-size:20px !important; color: #333;}
    .stTabs [data-baseweb="tab-list"] { gap: 24px; }
    .stTabs [data-baseweb="tab"] { height: 50px; white-space: pre-wrap; background-color: #f0f2f6; border-radius: 4px 4px 0px 0px; gap: 1px; padding-top: 10px; padding-bottom: 10px; }
    .stTabs [aria-selected="true"] { background-color: #ffffff; border-bottom: 2px solid #4CAF50; }
    </style>
    """, unsafe_allow_html=True)

# --- 1. Load Model (Cached) ---
@st.cache_resource
def load_model():
    # ใช้ Base model เหมือนเดิม (ปรับเป็น 'small' หรือ 'medium' ได้ตามความแรงเครื่อง)
    model = whisper.load_model("medium")
    return model

# --- 2. Transcription Helper ---
def process_audio(model, audio_file_path):
    """ฟังก์ชันกลางสำหรับสั่ง Model ถอดความ"""
    try:
        # Transcribe
        result = model.transcribe(audio_file_path)
        return result["text"], None
    except Exception as e:
        return None, str(e)

# --- Main App ---
def main():
    st.title("🎙️ AI Speech-to-Text Pro")
    st.markdown("ถอดความเสียงภาษาไทย/อังกฤษ รองรับทั้ง **อัดเสียงสด** และ **อัปโหลดไฟล์**")
    
    # Load Model
    with st.spinner("กำลังเตรียม AI Model..."):
        model = load_model()

    # --- UI Layout: Tabs ---
    tab1, tab2 = st.tabs(["🔴 อัดเสียงสด (Record)", "📂 อัปโหลดไฟล์ (Upload)"])

    # === TAB 1: อัดเสียงสด ===
    with tab1:
        st.subheader("บันทึกเสียงของคุณ")
        audio_value = st.audio_input("กดปุ่มสีแดงเพื่อเริ่มพูด")

        if audio_value:
            # สร้าง Temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_file:
                tmp_file.write(audio_value.read())
                tmp_path = tmp_file.name
            
            # โชว์เครื่องเล่นเสียง
            st.audio(audio_value)
            
            if st.button("📝 แปลงเสียงที่อัด", type="primary", key="btn_record"):
                run_transcription(model, tmp_path)

    # === TAB 2: อัปโหลดไฟล์ ===
    with tab2:
        st.subheader("อัปโหลดไฟล์เสียง/วิดีโอ")
        st.info("รองรับไฟล์: mp3, wav, m4a, mp4 (ขนาดไม่เกิน 200MB)")
        
        uploaded_file = st.file_uploader("ลากไฟล์มาวางที่นี่", type=['mp3', 'wav', 'm4a', 'mp4', 'mpeg'])

        if uploaded_file is not None:
            # แสดง Audio Player
            st.audio(uploaded_file)
            
            # สร้าง Temp file สำหรับไฟล์อัปโหลด
            # ต้องดูนามสกุลไฟล์เดิมเพื่อให้ ffmpeg ทำงานถูก
            file_extension = os.path.splitext(uploaded_file.name)[1]
            with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as tmp_file:
                tmp_file.write(uploaded_file.read())
                tmp_path = tmp_file.name
            
            if st.button("📝 แปลงไฟล์อัปโหลด", type="primary", key="btn_upload"):
                run_transcription(model, tmp_path)

# --- Common Transcription Execution ---
def run_transcription(model, file_path):
    """รัน UI process สำหรับการถอดความ"""
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    status_text.text("⏳ กำลังอ่านไฟล์...")
    progress_bar.progress(20)
    time.sleep(0.3)
    
    status_text.text("🤖 AI กำลังถอดความ (อาจใช้เวลาขึ้นอยู่กับความยาว)...")
    progress_bar.progress(50)
    
    text_result, error = process_audio(model, file_path)
    
    # Cleanup Temp File (สำคัญมาก กันขยะล้นเครื่อง)
    if os.path.exists(file_path):
        os.remove(file_path)

    if error:
        st.error(f"เกิดข้อผิดพลาด: {error}")
        progress_bar.progress(0)
    else:
        progress_bar.progress(100)
        status_text.text("✅ เสร็จสมบูรณ์!")
        
        st.success("ถอดความเรียบร้อย")
        st.markdown("---")
        st.markdown(f'<div class="big-font">{text_result}</div>', unsafe_allow_html=True)
        
        # Download Button
        st.download_button(
            label="📥 ดาวน์โหลดผลลัพธ์ (.txt)",
            data=text_result,
            file_name="transcription_result.txt",
            mime="text/plain"
        )

if __name__ == "__main__":
    main()