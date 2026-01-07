import streamlit as st
import dspy
import datetime
import os
import re

# ==============================================================================
# 1. PAGE CONFIGURATION
# ==============================================================================

st.set_page_config(
    page_title="QMS Phase 2-3 Workflow",
    page_icon="🛠️",
    layout="wide"
)

# Initialize Session State
if 'step_group' not in st.session_state:
    st.session_state.step_group = "Setup"
if 'project_data' not in st.session_state:
    # Default mock data for [OT4] Project Charter to allow independent testing
    st.session_state.project_data = {
        "project_code": "TMD-PM2.5-P1",
        "charter_summary": "โครงการพัฒนาระบบเตือนภัย PM2.5 ล่วงหน้า 5 วัน ด้วย AI และ Big Data",
        "key_stakeholders": "กรมอุตุฯ, คพ., ประชาชน",
        "budget": "48 ล้านบาท"
    }
if 'artifacts' not in st.session_state:
    st.session_state.artifacts = {}

# ==============================================================================
# 2. SETUP (DSPy)
# ==============================================================================

@st.cache_resource
def setup_dspy(api_key):
    lm = dspy.LM('ollama_chat/gemma3:27b', api_base=f'http://192.168.24.30:11435',cache=True)
    dspy.configure(lm=lm)
    return lm

with st.sidebar:
    st.header("⚙️ Configuration")
    api_key = st.text_input("Gemini API Key", type="password")
    if api_key:
        try:
            setup_dspy(api_key)
            st.success("DSPy Connected")
        except:
            st.error("Connection Failed")
    
    st.divider()
    st.markdown("### เมนูหลัก (Process Groups)")
    
    # Navigation Groups
    groups = [
        "Setup ([OT4] Charter)",
        "1. Design & Requirements (P10, P2.5, P2.4)",
        "2. Marketing Assets (P2.1, P2.2, P2.3)",
        "3. Technical Architecture (P3.9, P3.10)",
        "4. Quality & Testing (P10.1)",
        "5. HR & Services (P15, P11, P10.4)"
    ]
    selection = st.radio("เลือกกลุ่มงาน:", groups)
    
    # Mapping selection to state
    if "Setup" in selection: st.session_state.step_group = "Setup"
    elif "1." in selection: st.session_state.step_group = "Design"
    elif "2." in selection: st.session_state.step_group = "Marketing"
    elif "3." in selection: st.session_state.step_group = "Tech"
    elif "4." in selection: st.session_state.step_group = "Quality"
    elif "5." in selection: st.session_state.step_group = "HR"

# ==============================================================================
# 3. DSPY SIGNATURES
# ==============================================================================

# --- Group 1: Design ---
class GenerateWorkshopFindings(dspy.Signature):
    """
    [P10] สร้างสรุปผลการประชุม Workshop (Requirement Gathering)
    Input: Project Charter [OT4]
    Output: Workshop Findings [OT10] (User Needs, Pain Points, Functional Req)
    **ตอบภาษาไทย Markdown**
    Please include a **Logistic Checklist** section at the end (e.g., Room booking, Equipment, Catering).
    """
    charter_context = dspy.InputField(desc="ข้อมูลจาก Project Charter")
    workshop_notes = dspy.InputField(desc="บันทึกดิบจากการประชุม")
    findings_doc = dspy.OutputField(desc="เอกสารสรุปผล Workshop")

class GenerateUXResearch(dspy.Signature):
    """
    [P2.5] วิเคราะห์ UX Research และสร้าง User Personas
    Input: Workshop Findings [OT10]
    Output: User Personas [OT2.5]
    **ตอบภาษาไทย Markdown**
    Please include a **Logistic Checklist** section at the end (e.g., Interview scheduling, Recording tools, Consent forms).
    """
    findings_context = dspy.InputField()
    target_groups = dspy.InputField(desc="กลุ่มเป้าหมายหลัก")
    personas_doc = dspy.OutputField(desc="เอกสาร User Personas และ User Journey")

class GenerateUIDesignSpec(dspy.Signature):
    """
    [P2.4] สร้างรายละเอียดการออกแบบ UI (UI Mockup Specs)
    Input: User Personas [OT2.5]
    Output: UI Mockup Descriptions [OT2.4]
    **ตอบภาษาไทย Markdown**
    Please include a **Logistic Checklist** section at the end (e.g., Design tool licenses, Asset library access).
    """
    personas_context = dspy.InputField()
    design_requirements = dspy.InputField(desc="ความต้องการด้านดีไซน์ (สี, สไตล์)")
    ui_spec_doc = dspy.OutputField(desc="รายละเอียดหน้าจอ UI และ Flow การใช้งาน")

# --- Group 2: Marketing ---
class GenerateMarketingContent(dspy.Signature):
    """
    [P2.1/P2.2/P2.3] สร้างเนื้อหาการตลาด (Slide, Poster, Video Script)
    Input: Project Charter [OT4]
    Output: Marketing Asset Content
    **ตอบภาษาไทย Markdown**
    Please include a **Logistic Checklist** section at the end (e.g., Printing vendor, Stock photo licenses, Recording equipment).
    """
    charter_context = dspy.InputField()
    asset_type = dspy.InputField(desc="ประเภทสื่อ: Slide Deck, Poster, หรือ Video Script")
    key_message = dspy.InputField(desc="ข้อความหลักที่ต้องการสื่อสาร")
    content_doc = dspy.OutputField(desc="เนื้อหาสำหรับสื่อนั้นๆ")

# --- Group 3: Tech ---
class GenerateSysArch(dspy.Signature):
    """
    [P3.9] ออกแบบสถาปัตยกรรมระบบ (System Architecture)
    Input: UI Design [OT2.4] (เพื่อดู Flow)
    Output: Architecture Diagram Description [OT3.9]
    **ตอบภาษาไทย Markdown**
    Please include a **Logistic Checklist** section at the end (e.g., Cloud account access, Diagramming tool access).
    """
    ui_context = dspy.InputField()
    tech_stack = dspy.InputField(desc="เทคโนโลยีที่ใช้ (เช่น Cloud, Language)")
    arch_doc = dspy.OutputField(desc="คำอธิบาย Architecture (C4 Model หรือ Component Diagram)")

class GenerateDBSchema(dspy.Signature):
    """
    [P3.10] ออกแบบฐานข้อมูล (Database Schema)
    Input: System Arch [OT3.9]
    Output: ER Diagram / Schema [OT3.10]
    
    กรณี Application Database: ให้สร้าง ER Diagram แบบ Normalized (3NF) สำหรับ PostgreSQL
    กรณี Data Warehouse: ให้สร้าง Star Schema (Fact/Dimension Tables) สำหรับ Analytics (e.g. Parquet/BigQuery)
    
    **ตอบภาษาไทย Markdown**
    Please include a **Logistic Checklist** section at the end (e.g., Database access credentials, Migration tools).
    """
    arch_context = dspy.InputField()
    db_type = dspy.InputField(desc="ประเภทฐานข้อมูล: Application DB หรือ Data Warehouse")
    data_requirements = dspy.InputField(desc="ข้อมูลที่ต้องจัดเก็บ")
    schema_doc = dspy.OutputField(desc="ตารางฐานข้อมูลและ ERD (Mermaid Format)")

# --- Group 4: Quality ---
class GenerateTestPlan(dspy.Signature):
    """
    [P10.1] สร้างแผนการทดสอบ (Test Plan)
    Input: UI Design [OT2.4], Charter [OT4]
    Output: Test Strategy [OT10.1]
    
    **Critical Requirement:**
    Please generate exactly **30 Test Cases** in a table format.
    Columns: Test Case ID, Description, Preconditions, Input Data, Expected Result.
    Cover: Functional, UI/UX, Security, and Performance scenarios based on the context.
    
    **ตอบภาษาไทย Markdown**
    Please include a **Logistic Checklist** section at the end (e.g., Test devices, Environment setup, Test data preparation).
    """
    charter_context = dspy.InputField()
    ui_context = dspy.InputField()
    test_scope = dspy.InputField(desc="ขอบเขตการทดสอบ (Unit, Integ, UAT)")
    test_plan_doc = dspy.OutputField(desc="เอกสารแผนการทดสอบและ 30 Test Cases")

# --- Group 5: HR & Services ---
class GenerateHRDocs(dspy.Signature):
    """
    [P11/P10.4] สร้างเอกสาร HR (ประกาศรับสมัครงาน, Onboarding)
    Input: Charter [OT4], Hiring Form [FM11]
    Output: HR Documents
    **ตอบภาษาไทย Markdown**
    Please include a **Logistic Checklist** section at the end (e.g., Laptop preparation, Email creation, Access card).
    """
    charter_context = dspy.InputField()
    doc_type = dspy.InputField(desc="ประเภทเอกสาร: Hiring (JD) หรือ Onboarding Checklist")
    role_details = dspy.InputField(desc="ตำแหน่งและรายละเอียดงาน")
    hr_doc = dspy.OutputField(desc="เนื้อหาเอกสาร HR")

class GenerateServicePlan(dspy.Signature):
    """
    [P15] สร้างแผนการจัด Workshop/Service Onsite
    Input: Charter [OT4]
    Output: Event Onsite Plan [OT15]
    **ตอบภาษาไทย Markdown**
    Please include a **Logistic Checklist** section at the end (e.g., Travel arrangements, Accommodation, Venue booking).
    """
    charter_context = dspy.InputField()
    event_details = dspy.InputField(desc="รายละเอียดกิจกรรม สถานที่ จำนวนคน")
    service_doc = dspy.OutputField(desc="แผนการจัดงานและกำหนดการ")

# ==============================================================================
# 4. HELPER FUNCTIONS
# ==============================================================================

def save_artifact(filename, content):
    os.makedirs("artifacts_phase2_3", exist_ok=True)
    filepath = os.path.join("artifacts_phase2_3", filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    return filepath

def get_context(key, default=""):
    return st.session_state.project_data.get(key, default)

# ==============================================================================
# 5. MAIN APP LOGIC
# ==============================================================================

st.title("🏗️ QMS Workflow: Phase 2 & 3")

# --- SETUP GROUP ---
if st.session_state.step_group == "Setup":
    st.subheader("📌 ตั้งค่าเริ่มต้น (Setup Phase 1 Context)")
    st.info("นำเข้าข้อมูลจาก Project Charter [OT4] โดยการอัปโหลดไฟล์ที่ได้จาก Phase 1")

    # --- FILE UPLOADER LOGIC ---
    uploaded_file = st.file_uploader("📂 อัปโหลดไฟล์ Project Charter (.md)", type=["md"])
    
    if uploaded_file is not None:
        content = uploaded_file.read().decode("utf-8")
        
        # Simple Parsing Logic to extract key fields from Charter Markdown
        # Extract Codename
        project_code_match = re.search(r"\|\s*รหัสเรียกขาน \(Codename\)\s*\|\s*(.*?)\s*\|", content)
        if not project_code_match:
             # Fallback English pattern just in case
             project_code_match = re.search(r"\|\s*Codename\s*\|\s*(.*?)\s*\|", content)

        # Extract Stakeholders
        stakeholders_match = re.search(r"## ผู้มีส่วนได้ส่วนเสียหลัก \(Key Stakeholders\)\s*\n([\s\S]*?)(?=\n##|$)", content)

        # Update Session State
        if project_code_match:
            st.session_state.project_data["project_code"] = project_code_match.group(1).strip()
        
        if stakeholders_match:
            st.session_state.project_data["key_stakeholders"] = stakeholders_match.group(1).strip()
            
        # Store full content as summary/context
        st.session_state.project_data["charter_summary"] = content
        
        st.success(f"✅ อ่านไฟล์สำเร็จ! โหลดข้อมูลโครงการ: {st.session_state.project_data.get('project_code')}")
    # ---------------------------

    with st.form("setup_form"):
        p_code = st.text_input("Project Code", value=get_context("project_code"))
        summary = st.text_area("Charter Summary (Context for AI)", value=get_context("charter_summary"), height=300)
        stakeholders = st.text_input("Key Stakeholders", value=get_context("key_stakeholders"))
        submitted = st.form_submit_button("บันทึก Context")
        
    if submitted:
        st.session_state.project_data.update({
            "project_code": p_code,
            "charter_summary": summary,
            "key_stakeholders": stakeholders
        })
        st.success("บันทึกข้อมูลเริ่มต้นเรียบร้อย")

# --- GROUP 1: DESIGN ---
elif st.session_state.step_group == "Design":
    st.header("🎨 1. Design & Requirements")
    tab1, tab2, tab3 = st.tabs(["P10 Workshop", "P2.5 UX Research", "P2.4 UI Design"])
    
    # P10 Workshop
    with tab1:
        st.subheader("P10: Workshop (Requirement Gathering)")
        notes = st.text_area("บันทึกการประชุม (Workshop Notes)", "ประชุมระดมสมองกับกรมอุตุฯ ต้องการหน้าจอ Dashboard ที่ดูง่าย แจ้งเตือนผ่าน Line ได้")
        if st.button("Generate [OT10] Findings", key="btn_p10") and api_key:
            with st.spinner("AI กำลังสรุปผล Workshop..."):
                logic = dspy.ChainOfThought(GenerateWorkshopFindings)
                res = logic(charter_context=str(st.session_state.project_data), workshop_notes=notes)
                st.markdown(res.findings_doc)
                st.session_state.project_data["ot10_findings"] = res.findings_doc
                save_artifact(f"OT10_Workshop_{get_context('project_code')}.md", res.findings_doc)

    # P2.5 UX Research
    with tab2:
        st.subheader("P2.5: UX Research")
        if "ot10_findings" not in st.session_state.project_data:
            st.warning("กรุณาทำ P10 ให้เสร็จก่อน")
        else:
            targets = st.text_input("กลุ่มเป้าหมาย (Target Users)", "ผู้บริหาร, เจ้าหน้าที่เวรพยากรณ์, ประชาชนทั่วไป")
            if st.button("Generate [OT2.5] Personas", key="btn_p25") and api_key:
                with st.spinner("AI กำลังวิเคราะห์ Persona..."):
                    logic = dspy.ChainOfThought(GenerateUXResearch)
                    res = logic(findings_context=st.session_state.project_data["ot10_findings"], target_groups=targets)
                    st.markdown(res.personas_doc)
                    st.session_state.project_data["ot25_personas"] = res.personas_doc
                    save_artifact(f"OT2.5_Personas_{get_context('project_code')}.md", res.personas_doc)

    # P2.4 UI Design
    with tab3:
        st.subheader("P2.4: UX/UI Design Specs")
        if "ot25_personas" not in st.session_state.project_data:
            st.warning("กรุณาทำ P2.5 ให้เสร็จก่อน")
        else:
            style = st.text_input("Design Style", "Clean, Modern, เน้นโทนสีฟ้า-ขาว, รองรับ Mobile")
            if st.button("Generate [OT2.4] UI Specs", key="btn_p24") and api_key:
                with st.spinner("AI กำลังออกแบบ UI Specs..."):
                    logic = dspy.ChainOfThought(GenerateUIDesignSpec)
                    res = logic(personas_context=st.session_state.project_data["ot25_personas"], design_requirements=style)
                    st.markdown(res.ui_spec_doc)
                    st.session_state.project_data["ot24_uispecs"] = res.ui_spec_doc
                    save_artifact(f"OT2.4_UISpecs_{get_context('project_code')}.md", res.ui_spec_doc)

# --- GROUP 2: MARKETING ---
elif st.session_state.step_group == "Marketing":
    st.header("📢 2. Marketing Assets")
    asset_type = st.selectbox("เลือกประเภทสื่อ:", ["P2.1 Slide Proposal", "P2.2 Poster", "P2.3 Video Script"])
    
    key_msg = st.text_area("Key Message / Theme", "นวัตกรรม AI เพื่อลมหายใจที่สะอาดของคนไทย")
    
    if st.button(f"Generate {asset_type}", key="btn_mkt") and api_key:
        with st.spinner("AI กำลังสร้าง Content..."):
            logic = dspy.ChainOfThought(GenerateMarketingContent)
            res = logic(
                charter_context=str(st.session_state.project_data),
                asset_type=asset_type,
                key_message=key_msg
            )
            st.markdown(res.content_doc)
            # Map Output ID based on selection
            oid = "OT2.1" if "Slide" in asset_type else "OT2.2" if "Poster" in asset_type else "OT2.3"
            save_artifact(f"{oid}_{asset_type.split()[1]}_{get_context('project_code')}.md", res.content_doc)

# --- GROUP 3: Tech ---
elif st.session_state.step_group == "Tech":
    st.header("⚙️ 3. Technical Architecture")
    tab1, tab2 = st.tabs(["P3.9 System Arch", "P3.10 DB Schema"])
    
    # P3.9 Sys Arch
    with tab1:
        st.subheader("P3.9: System Architecture")
        # Fallback if UI specs missing
        ui_ctx = st.session_state.project_data.get("ot24_uispecs", "No UI Specs (Using Charter Context)")
        
        stack = st.text_input("Tech Stack", "Google Cloud Platform, Python (FastAPI), React, PostgreSQL")
        if st.button("Generate [OT3.9] Architecture", key="btn_p39") and api_key:
            with st.spinner("AI Architect กำลังทำงาน..."):
                logic = dspy.ChainOfThought(GenerateSysArch)
                res = logic(ui_context=ui_ctx, tech_stack=stack)
                st.markdown(res.arch_doc)
                st.session_state.project_data["ot39_arch"] = res.arch_doc
                save_artifact(f"OT3.9_Arch_{get_context('project_code')}.md", res.arch_doc)

    # P3.10 DB Schema
    with tab2:
        st.subheader("P3.10: Database Schema")
        if "ot39_arch" not in st.session_state.project_data:
            st.warning("กรุณาทำ P3.9 ให้เสร็จก่อน")
        else:
            db_type_sel = st.selectbox("เลือกประเภทฐานข้อมูล (Database Type)", 
                                     ["Application Database (e.g. PostgreSQL, Relational)", 
                                      "Data Warehouse (e.g. Star Schema, Parquet, BigQuery)"])
            
            data_req = st.text_area("ข้อมูลที่จัดเก็บ", "User Profile, Sensor Data (PM2.5), Forecast Logs, User Subscriptions")
            
            if st.button("Generate [OT3.10] Schema", key="btn_p310") and api_key:
                with st.spinner(f"Data Engineer กำลังออกแบบ {db_type_sel}..."):
                    logic = dspy.ChainOfThought(GenerateDBSchema)
                    res = logic(
                        arch_context=st.session_state.project_data["ot39_arch"], 
                        db_type=db_type_sel,
                        data_requirements=data_req
                    )
                    st.markdown(res.schema_doc)
                    save_artifact(f"OT3.10_Schema_{get_context('project_code')}.md", res.schema_doc)

# --- GROUP 4: QUALITY ---
elif st.session_state.step_group == "Quality":
    st.header("✅ 4. Quality & Testing")
    st.subheader("P10.1: Test Plan")
    
    scope = st.text_area("ขอบเขตการทดสอบ", "Functional Test, Load Testing (รองรับ 10,000 users), Security Scan")
    
    if st.button("Generate [OT10.1] Test Strategy", key="btn_p101") and api_key:
        with st.spinner("QA Lead กำลังวางแผนทดสอบ..."):
            logic = dspy.ChainOfThought(GenerateTestPlan)
            # Use UI specs if avail, else Charter
            ui_ctx = st.session_state.project_data.get("ot24_uispecs", "N/A")
            
            res = logic(
                charter_context=str(st.session_state.project_data),
                ui_context=ui_ctx,
                test_scope=scope
            )
            st.markdown(res.test_plan_doc)
            save_artifact(f"OT10.1_TestPlan_{get_context('project_code')}.md", res.test_plan_doc)

# --- GROUP 5: HR & SERVICES ---
elif st.session_state.step_group == "HR":
    st.header("👥 5. HR & Services")
    process = st.selectbox("เลือกกระบวนการ:", ["P11 Hiring", "P10.4 Onboarding", "P15 Workshop Service"])
    
    if process == "P11 Hiring":
        role = st.text_input("ตำแหน่งที่เปิดรับ", "Senior AI Engineer")
        if st.button("Generate [OT11] Job Description", key="btn_p11") and api_key:
            with st.spinner("HR กำลังร่าง JD..."):
                logic = dspy.ChainOfThought(GenerateHRDocs)
                res = logic(
                    charter_context=str(st.session_state.project_data),
                    doc_type="Hiring (Job Description)",
                    role_details=role
                )
                st.markdown(res.hr_doc)
                save_artifact(f"OT11_JD_{get_context('project_code')}.md", res.hr_doc)

    elif process == "P10.4 Onboarding":
        new_hire = st.text_input("ชื่อพนักงานใหม่/ตำแหน่ง", "นายสมชาย (AI Engineer)")
        if st.button("Generate [OT10.4] Onboarding Checklist", key="btn_p104") and api_key:
            with st.spinner("Admin กำลังเตรียม Checklist..."):
                logic = dspy.ChainOfThought(GenerateHRDocs)
                res = logic(
                    charter_context=str(st.session_state.project_data),
                    doc_type="Onboarding Checklist",
                    role_details=new_hire
                )
                st.markdown(res.hr_doc)
                save_artifact(f"OT10.4_Onboard_{get_context('project_code')}.md", res.hr_doc)

    elif process == "P15 Workshop Service":
        details = st.text_area("รายละเอียดงาน Event", "งานเปิดตัวโครงการที่โรงแรมเซ็นทารา แกรนด์, ผู้เข้าร่วม 100 คน, ต้องการจัดเบรคและอาหารกลางวัน")
        if st.button("Generate [OT15] Event Plan", key="btn_p15") and api_key:
            with st.spinner("Organizer กำลังวางแผนงาน..."):
                logic = dspy.ChainOfThought(GenerateServicePlan)
                res = logic(
                    charter_context=str(st.session_state.project_data),
                    event_details=details
                )
                st.markdown(res.service_doc)
                save_artifact(f"OT15_Event_{get_context('project_code')}.md", res.service_doc)