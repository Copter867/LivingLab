import streamlit as st
import dspy
import datetime
import os
from typing import List, Optional
from dotenv import load_dotenv
from pydantic import BaseModel, Field # <--- เพิ่มบรรทัดนี้

# Load environment variables from .env file
load_dotenv()

# ==============================================================================
# 1. PAGE CONFIGURATION & SESSION STATE
# ==============================================================================

st.set_page_config(
    page_title="AI QMS Workflow Engine v1.0",
    page_icon="🚀",
    layout="wide"
)

# Initialize Session State
if 'step' not in st.session_state:
    st.session_state.step = 1
if 'project_data' not in st.session_state:
    st.session_state.project_data = {}
if 'artifacts' not in st.session_state:
    st.session_state.artifacts = {}
if 'submission_sent' not in st.session_state:
    st.session_state.submission_sent = False

# ==============================================================================
# 2. SETUP & CONFIGURATION (Sidebar)
# ==============================================================================

@st.cache_resource
def setup_dspy(api_key):
    try:
        lm = dspy.LM('gemini/gemini-2.5-flash', api_key=api_key, chache=False)
        # lm = dspy.LM('ollama_chat/gemma3:27b', api_base=f'http://192.168.24.30:11435',cache=True)
        dspy.configure(lm=lm)
        return True
    except Exception as e:
        return str(e)

with st.sidebar:
    st.header("⚙️ System Configuration")
    
    env_api_key = os.getenv("GEMINI_API_KEY")
    
    if env_api_key:
        st.success("API Key loaded from .env")
        api_key = env_api_key
        is_connected = setup_dspy(api_key)
    else:
        api_key = st.text_input("Gemini API Key", type="password", help="Or create a .env file with GEMINI_API_KEY=...")
        if api_key:
            status = setup_dspy(api_key)
            if status is True:
                st.success("DSPy Connected")
                is_connected = True
            else:
                st.error(f"Connection Failed: {status}")
                is_connected = False
        else:
            st.warning("Waiting for API Key...")
            is_connected = False

    st.divider()
    
    # Project Summary Widget
    st.markdown("### 📁 Project Summary")
    data = st.session_state.project_data
    if data.get("project_code"):
        st.caption(f"**Code:** {data.get('project_code')}")
        st.caption(f"**Client:** {data.get('client_name')}")
        st.caption(f"**Status:** Step {st.session_state.step}/4")
        if data.get("qualification_score"):
             st.caption(f"**Score:** {data.get('qualification_score')}/10")
    else:
        st.caption("No active project.")

    st.divider()
    if st.button("🔄 Reset Workflow"):
        st.session_state.step = 1
        st.session_state.project_data = {}
        st.session_state.artifacts = {}
        st.session_state.submission_sent = False
        st.rerun()

# ==============================================================================
# 3. DSPY SIGNATURES (Enhanced Inputs)
# ==============================================================================

class AnalyzeLead(dspy.Signature):
    """
    Analyze sales intake data.

    CRITICAL INSTRUCTION:
    1. Think step-by-step (Reasoning) first.
    2. Then output the result in strict JSON format.
    3. The JSON MUST contain these exact keys: 'bant_analysis', 'strategic_fit', 'qualification_score', 'refined_requirements'.
    4. Do NOT use Markdown code blocks (like ```json ... ```). Just output the raw JSON string after the reasoning.
    5. Output language: Thai.
    """

    # ---------- Inputs ----------
    client_name = dspy.InputField(desc="Client Name")
    contact_info = dspy.InputField(desc="Contact Person & Role")
    strategic_value = dspy.InputField(desc="Strategic Importance (High/Med/Low)")
    raw_need = dspy.InputField(desc="Raw emails/notes")
    budget_context = dspy.InputField()
    timeline_context = dspy.InputField()

    # ---------- Outputs ----------
    # หมายเหตุ: ลบ field 'reasoning' ออก เพราะ ChainOfThought จะสร้างให้เองอัตโนมัติ
    bant_analysis = dspy.OutputField(desc="BANT Analysis (Thai)")
    strategic_fit = dspy.OutputField(desc="Why this fits/doesn't fit company strategy (Thai)")
    qualification_score = dspy.OutputField(desc="0-10 Score (Integer only)")
    refined_requirements = dspy.OutputField(desc="Technical Summary (Thai)")

class DraftSOW(dspy.Signature):
    """
    Draft a professional Statement of Work (SOW).
    Must include 'Out of Scope' and 'Assumptions' sections to protect the company.
    **Output in Thai Markdown.**
    """
    client_name = dspy.InputField()
    refined_requirements = dspy.InputField()
    tech_stack = dspy.InputField(desc="Proposed Technologies")
    scope_notes = dspy.InputField(desc="In-Scope Items")
    out_of_scope = dspy.InputField(desc="Explicitly Out-of-Scope Items")
    assumptions = dspy.InputField(desc="Project Assumptions")
    milestones = dspy.InputField()
    commercial_terms = dspy.InputField()

    sow_content = dspy.OutputField(desc="Full SOW Markdown (Thai)")

class GenerateCharter(dspy.Signature):
    """
    PMO Approver for Project Charter (P4).
    Review SOW and generate Charter with GO/NO-GO decision.

    # Context
    ## Process Flow Summary
    
    **Legend:**
    * **JD Codes:** See **Role Reference** table below.
    * **Phases:** 1=Initiation, 2=Design, 3=Governance, 4=Execution, 5=Closure.
    
    | Phase | ID | Process | Responsible | Previous | Output File |
    | :--- | :--- | :--- | :--- | :--- | :--- |
    | **1** | P1.1 | Sales Intake | JD07 | *Inquiry* | Lead Info |
    | **1** | P14 | Contracting | JD06, JD05 | P1.1 | Signed SOW |
    | **1** | P1.2 | Submit Proposal | JD06 | P14 | Submission Proof |
    | **3** | P4 | Project Approval | JD01 | P14 | **Charter (GO)** |
    | **2** | P10 | Scoping Workshop | JD01 | P4 | Requirements |
    | **2** | P2.5 | UX Research | JD03, JD04 | P10 | Personas |
    | **2** | P2.4 | Core Design (UI) | JD03 | P4 | Mockups |
    | **2** | P2.1 | Proposal Slides | JD03, JD05 | P4 | Slide Deck |
    | **2** | P2.2 | Marketing Poster | JD03, JD05 | P4 | Poster |
    | **2** | P2.3 | Promo Video | JD03, JD05 | P4 | Video File |
    | **2** | P3.9 | System Arch. | JD02, JD15 | P2.4 | Blueprint |
    | **2** | P3.10| DB Schema | JD13 | P3.9 | ER Diagram |
    | **3** | P3.14| Tech Review (TAR) | JD02, JD15 | P3.10 | **Approved Spec**|
    | **3** | P10.1| Test Planning | JD10 | P2.4 | Test Cases |
    | **4** | P3.12| Infra Setup (IaC) | JD15 | P3.14 | Cloud Env. |
    | **4** | P3.7 | CI/CD Setup | JD15 | P3.12 | Pipelines |
    | **4** | P15 | Service Workshop | JD01 | P4 | Onsite Event |
    | **4** | P9 | Staff Training | JD08 | P4 | Certifications |
    | **4** | P11 | Hiring | JD08 | P4 | New Hire Rec |
    | **4** | P10.4| Onboarding | JD08, JD09 | P11 | Task Assign |
    | **4** | P5 | Product Research | JD04, JD02 | P4 | Research Rpt |
    | **4** | P3.1 | App Dev | JD12 | P10.1 | Source Code |
    | **4** | P3.2 | Data Pipeline | JD13 | P3.14 | ETL Pipeline |
    | **4** | P3.4 | Dashboard | JD12, JD13 | P3.2 | Viz DB |
    | **4** | P3.3 | Data Quality | JD13, JD10 | P3.2 | Clean Data |
    | **4** | P3.8 | AI Training | JD14 | P3.3 | Model Weights |
    | **4** | P3.5 | Knowledge Graph | JD14 | P3.3 | Ontology |
    | **4** | P3.6 | Agentic Service | JD14 | P3.3 | AI Agent |
    | **4** | P3.11| Security Test | JD15 | P3.7 | Pen-Test Rpt |
    | **4** | P3.13| QA & Bug Fix | JD10 | P10.1 | **Release Cand.**|
    | **5** | P10.3| Documentation | JD09, JD01 | P10.1 | Manuals |
    | **5** | P12 | Delivery (UAT) | JD01 | P3.13 | **Signed UAT** |
    | **5** | P7 | Revenue Mgmt | JD11 | P12 | Invoice |
    | **5** | P8 | Expense Mgmt | JD11 | P4 | Cost Report |
    | **5** | P13 | Support (Case) | JD01 | *Issue* | Ticket Log |
    | **5** | P6 | Audit (QMS) | JD16 | P13 | Lessons/CAPA |
    | **5** | P10.2| Compliance | JD11 | P8 | Audit Rec |
    
    ---
    
    ## Role Reference Table
    
    | Code | Role Title |
    | :--- | :--- |
    | **JD01** | Project Manager (PM) |
    | **JD02** | Tech Lead |
    | **JD03** | Designer (UX/UI) |
    | **JD04** | Product Owner (PO) |
    | **JD05** | Presales Eng. |
    | **JD06** | Sales Exec. |
    | **JD07** | Sales Coord. |
    | **JD08** | HR Specialist |
    | **JD09** | Admin Assistant |
    | **JD10** | QA Engineer |
    | **JD11** | Financial Officer |
    | **JD12** | Full Stack Dev |
    | **JD13** | Data Engineer |
    | **JD14** | AI Engineer |
    | **JD15** | Infra Engineer |
    | **JD16** | QMS Manager |

    # CRITICAL: Output MUST follow this EXACT Markdown template

    ## Project Charter: {Codename}

    | Key | Value |
    | :--- | :--- |
    | Project Name | {Project Name} |
    | Codename | {2-3 short words as unique human readable name in English} |
    | Requestby | {Client Name} |
    | Due date | {Date} |

    ### Goals
    {Paragraphs describing the goals}

    ### Objectives
    * {Objective 1}
    * {Objective 2}
    * {Objective 3}
    ...

    ### Scope
    * {Bullet points of scope}

    ### Deliverables
    * {Deliverable 1}
        * {Component 1.1}
            * {Spec or Acceptance Criteria}
            ...
    * {Deliverable 2}
        ...

    ### Plan
    1. {Phase 1}
        * {Task}
        ...
    2. {Phase 2}
        ...

    ### Handover Mechanism
    please check Process Flow Summary in the context

    ### Key Stakeholders
    * {Stakeholder 1}
    * {Stakeholder 2}

    ### High-Level Budget (Estimation)
    #### Manday
    | Role | Day | Deliverables (including preparation and management) |
    | :--- | :--- | :--- |
    | {Role} | {Days} | {Deliverables} |

    #### Expense
    | Item | Quantity | Unit | Unit Price | Total |
    | :--- | :--- | :--- | :--- | :--- |
    | {Item} | {Qty} | {Unit} | {Price} | {Total} |

    ### Key Risks and Constrains
    * {Risk 1}
    * {Risk 2}
    ...

    ### Logistics Checklist
    - [ ] {Item 1}
    - [ ] {Item 2}
    - [ ] {Item 3}
    ...

    ### Approval
    * **Managing Director:** __________________
    * **CEO:** ___Wasit___
    """
    sow_content = dspy.InputField()
    project_sponsor = dspy.InputField(desc="Executive Sponsor")
    success_metrics = dspy.InputField(desc="Key Performance Indicators")
    assigned_pm = dspy.InputField()
    start_date = dspy.InputField()

    risk_analysis = dspy.OutputField(desc="Risk and Mitigation Analysis in nested bullet points (Thai)")
    decision = dspy.OutputField(desc="'GO' or 'NO-GO'")
    charter_content = dspy.OutputField(desc="Full Charter Markdown based on the template (Thai)")

    

# ==============================================================================
# 4. HELPER FUNCTIONS
# ==============================================================================

def get_filename(process_id, artifact_type, project_code, version="v1"):
    date_str = datetime.datetime.now().strftime("%Y%m%d")
    return f"{date_str}_{process_id}_{artifact_type}_{project_code}_{version}.md"

def save_artifact(filename, content):
    os.makedirs("artifacts", exist_ok=True)
    filepath = os.path.join("artifacts", filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    return filepath

# ==============================================================================
# 5. WORKFLOW STEPS (UI)
# ==============================================================================

st.title("🚀 ระบบ AI บริหารจัดการคุณภาพ (QMS Workflow Engine)")

# --- STEP 1: SALE REQUEST ---
if st.session_state.step == 1:
    st.subheader("🔹 ขั้นตอนที่ 1: รับเรื่องการขาย (P1.1 Sale Request Intake)")
    
    data = st.session_state.project_data
    
    default_need = """โครงการ: พัฒนาระบบรายงานการเตือนภัยฝุ่นละออง PM2.5 (ระยะที่ 1)
วัตถุประสงค์: ยกระดับจากการเฝ้าระวัง (Reactive) เป็น "การพยากรณ์เชิงรุก" (Proactive Forecasting) ล่วงหน้า 120 ชั่วโมง (5 วัน)
องค์ประกอบหลัก:
1. บูรณาการ Big Data: ข้อมูลอุตุนิยมวิทยา, การหยั่งอากาศชั้นบน, จุดความร้อนจากดาวเทียม และข้อมูล PM2.5 ภาคพื้นดิน
2. การสร้างแบบจำลองขั้นสูง: พัฒนาและปรับเทียบแบบจำลอง 'GEFS-Chem' ให้เข้ากับบริบทประเทศไทย
3. ระบบสนับสนุนการตัดสินใจ: แจ้งเตือนล่วงหน้า 5 วันสำหรับผู้กำหนดนโยบาย
4. API และ Dashboard สาธารณะ: เชื่อมต่อ 'Thai Disaster Alert' ผ่าน RESTful API และ Web Dashboard สำหรับผู้บริหาร
เป้าหมาย: ลดความคลาดเคลื่อนของการพยากรณ์ให้น้อยกว่า 25%, ความพร้อมใช้งานระบบ >99.5%"""

    with st.form("intake_form"):
        st.markdown("#### 1. General Information")
        col1, col2, col3 = st.columns(3)
        with col1:
            project_code = st.text_input("รหัสโครงการ (Project Code)", value=data.get("project_code", "TMD-PM2.5-P1"))
        with col2:
            client_name = st.text_input("ชื่อลูกค้า (Client Name)", value=data.get("client_name", "กรมอุตุนิยมวิทยา"))
        with col3:
             strategic_val = st.selectbox("Strategic Value", ["High", "Medium", "Low"], 
                                       index=["High", "Medium", "Low"].index(data.get("strategic_value", "High")))

        st.markdown("#### 2. Contact & Qualification")
        col4, col5 = st.columns(2)
        with col4:
            contact_info = st.text_input("Contact Person (Name/Role)", value=data.get("contact_info", "คุณสมชาย (ผอ. กองเฝ้าระวัง)"))
            budget = st.text_input("งบประมาณ/อำนาจตัดสินใจ", value=data.get("budget_context", "48,000,000 บาท (งบประมาณที่ได้รับอนุมัติ)"))
        with col5:
            lead_source = st.selectbox("ที่มาของลูกค้า (Lead Source)", ["เว็บไซต์", "การแนะนำ", "ติดต่อโดยตรง"], 
                                     index=0)
            timeline = st.text_input("ระยะเวลา (Timeline)", value=data.get("timeline_context", "8 เดือน"))
            
        st.markdown("### รายละเอียดความต้องการ (Context)")
        raw_need = st.text_area("ความต้องการลูกค้า / ปัญหาที่พบ", height=200, 
                               value=data.get("raw_need", default_need))
        
        submitted = st.form_submit_button("วิเคราะห์ Lead และสร้างเอกสาร P1.1")
        
    if submitted and api_key:
        with st.spinner("AI กำลังวิเคราะห์คะแนน BANT..."):
            analyze = dspy.ChainOfThought(AnalyzeLead)
            result = analyze(
                client_name=client_name,
                contact_info=contact_info,
                strategic_value=strategic_val,
                raw_need=raw_need,
                budget_context=budget,
                timeline_context=timeline
            )
            
            st.session_state.project_data.update({
                "project_code": project_code,
                "client_name": client_name,
                "strategic_value": strategic_val,
                "contact_info": contact_info,
                "lead_source": lead_source,
                "budget_context": budget,
                "timeline_context": timeline,
                "raw_need": raw_need,
                "refined_requirements": result.refined_requirements,
                "qualification_score": result.qualification_score,
                "bant_analysis": result.bant_analysis
            })
            
            # Save Artifact in Thai
            artifact_content = f"""# DEL-P1.1 บันทึกคุณสมบัติการขาย (Sales Qualification Record)
**รหัสโครงการ:** {project_code}
**วันที่:** {datetime.datetime.now().isoformat()}

## การวิเคราะห์โดย AI
* **คะแนนความเหมาะสม:** {result.qualification_score}/10
* **วิเคราะห์ BANT:** {result.bant_analysis}
* **ความเหมาะสมเชิงกลยุทธ์:** {result.strategic_fit}

## สรุปความต้องการ (Refined Requirements)
{result.refined_requirements}
"""
            fname = get_filename("P1.1", "SalesQual", project_code)
            path = save_artifact(fname, artifact_content)
            st.session_state.artifacts['p1_1'] = path
            st.success("วิเคราะห์ข้อมูลสำเร็จ!")

    # Persistent Preview & Navigation
    if "refined_requirements" in st.session_state.project_data:
        st.markdown(f"**คะแนนความเหมาะสม:** {st.session_state.project_data['qualification_score']}/10")
        st.markdown("### ตัวอย่างสรุปความต้องการ")
        st.info(st.session_state.project_data['refined_requirements'])
        
        if st.button("ดำเนินการต่อ ขั้นตอนที่ 2 →"):
            st.session_state.step = 2
            st.rerun()

# --- STEP 2: SOW DRAFTING ---
elif st.session_state.step == 2:
    col_back, col_title = st.columns([1, 6])
    with col_back:
        if st.button("← ย้อนกลับ"):
            st.session_state.step = 1
            st.rerun()
    with col_title:
        st.subheader("🔹 ขั้นตอนที่ 2: ร่างขอบเขตงาน (P14 SOW Drafting)")
    
    data = st.session_state.project_data
    
    st.info(f"**กำลังร่าง SOW สำหรับ:** {data.get('client_name')} (อ้างอิง: {data.get('project_code')})")
    with st.expander("ดูสรุปความต้องการจากขั้นตอนที่ 1", expanded=False):
        st.markdown(data.get('refined_requirements', ''))
        
    default_scope = """- ออกแบบสถาปัตยกรรมระบบ (Data Lake & Microservices)
- พัฒนาระบบนำเข้าข้อมูล (Data Ingestion) แบบ Real-time จากสถานี คพ. และ อุตุฯ
- ติดตั้งและปรับเทียบแบบจำลอง GEFS-Chem (บนระบบ High-Performance Computing)
- คำนวณดัชนีขั้นสูง (PBLH, VRATE)
- พัฒนา Web Dashboard แสดงผลแผนที่ความละเอียดสูงและจุดความร้อน (Hotspots)
- พัฒนา API Gateway (RESTful JSON, Authentication)
- ติดตั้งโครงสร้างพื้นฐาน Cloud และ HPC"""

    with st.form("sow_form"):
        st.markdown("#### 1. Technical Scope")
        tech_stack = st.text_input("Tech Stack / Tools", value=data.get("tech_stack", "Python, HPC, GEFS-Chem, RESTful API, React"))
        scope_notes = st.text_area("รายการขอบเขตงาน (Scope Items)", 
                                   value=data.get("scope_notes", default_scope),
                                   height=150)
        
        st.markdown("#### 2. Constraints (Critical for Contract)")
        c1, c2 = st.columns(2)
        with c1:
            out_of_scope = st.text_area("⛔ Out of Scope", height=100, 
                                      value=data.get("out_of_scope", "- การจัดซื้อ Hardware (ใช้ของเดิมที่มี)\n- การดูแลรักษาระบบหลังหมดประกัน 1 ปี"))
        with c2:
            assumptions = st.text_area("🤔 Assumptions", height=100, 
                                     value=data.get("assumptions", "- ลูกค้าจัดเตรียม Server และ Network ให้พร้อม\n- ข้อมูลดิบมีความสมบูรณ์ > 90%"))

        st.markdown("#### 3. Commercials")
        col1, col2 = st.columns(2)
        with col1:
            milestones = st.text_area("งวดการชำระเงิน (Milestones)", value=data.get("milestones", "งวดที่ 1: 7.2 ล้านบาท (ออกแบบพื้นฐาน), งวดที่ 2: 16.8 ล้านบาท (ปรับเทียบ/ทดสอบ), งวดที่ 3: 24.0 ล้านบาท (เปิดใช้งานจริง)"))
        with col2:
            commercial_terms = st.text_area("เงื่อนไขทางการค้า (Commercial Terms)", value=data.get("commercial_terms", "รวม 48 ล้านบาท (จ้างเหมาบริการ) รวมค่าอบรมและถ่ายทอดเทคโนโลยี"))
            
        submitted = st.form_submit_button("ร่างเอกสาร SOW")
        
    if submitted:
        with st.spinner("AI Architect กำลังร่าง SOW..."):
            drafter = dspy.ChainOfThought(DraftSOW)
            result = drafter(
                client_name=data['client_name'],
                refined_requirements=data['refined_requirements'],
                tech_stack=tech_stack,
                scope_notes=scope_notes,
                out_of_scope=out_of_scope,
                assumptions=assumptions,
                milestones=milestones,
                commercial_terms=commercial_terms
            )
            
            st.session_state.project_data.update({
                "tech_stack": tech_stack,
                "scope_notes": scope_notes,
                "out_of_scope": out_of_scope,
                "assumptions": assumptions,
                "milestones": milestones,
                "commercial_terms": commercial_terms,
                "sow_content": result.sow_content
            })
            
            fname = get_filename("P14", "SOW", data['project_code'])
            path = save_artifact(fname, result.sow_content)
            st.session_state.artifacts['p14'] = path
            st.success("ร่าง SOW สำเร็จ!")
            
    if 'sow_content' in st.session_state.project_data:
        st.markdown("### ตัวอย่างเอกสาร SOW")
        st.markdown(st.session_state.project_data['sow_content'], unsafe_allow_html=False)
        
        # --- SKIP STEP 3 LOGIC ---
        if st.button("อนุมัติและไปที่กฎบัตรโครงการ (ข้ามขั้นตอนที่ 3) →"):
            st.session_state.step = 4
            st.rerun()

# --- STEP 3: SUBMISSION (SKIPPED) ---
elif st.session_state.step == 3:
    # Logic is essentially skipped, but kept in case user manually sets state, 
    # or just reroutes immediately.
    st.session_state.step = 4
    st.rerun()

# --- STEP 4: CHARTER GATE ---
elif st.session_state.step == 4:
    col_back, col_title = st.columns([1, 6])
    with col_back:
        # Changed Back button to go to Step 2
        if st.button("← ย้อนกลับ"):
            st.session_state.step = 2
            st.rerun()
    with col_title:
        st.subheader("🔹 ขั้นตอนที่ 4: กฎบัตรโครงการ (P4 Project Charter Gate)")
    
    st.markdown("PMO (AI Agent) จะตรวจสอบ SOW ที่ลงนามแล้ว เพื่อสร้าง Project Charter")
    
    data = st.session_state.project_data
    
    with st.form("charter_form"):
        col1, col2 = st.columns(2)
        with col1:
            assigned_pm = st.text_input("ผู้จัดการโครงการ (PM)", value=data.get("assigned_pm", "สมชาย ใจดี"))
            project_sponsor = st.text_input("ผู้สนับสนุนโครงการ (Sponsor)", value=data.get("project_sponsor", "รองอธิบดีกรมฯ"))
        with col2:
            default_date = datetime.date.today()
            if "start_date" in data:
                default_date = data["start_date"] 
            start_date = st.date_input("วันที่เริ่มโครงการ", value=default_date)
            success_metrics = st.text_area("ตัวชี้วัดความสำเร็จ (KPIs)", value=data.get("success_metrics", "1. ความแม่นยำ > 80%\n2. ระบบพร้อมใช้งาน 99.9%"))
            
        submitted = st.form_submit_button("สร้าง Charter และประเมินความเสี่ยง")
        
    if submitted:
        with st.spinner("PMO Agent กำลังตรวจสอบ..."):
            approver = dspy.ChainOfThought(GenerateCharter)
            result = approver(
                sow_content=data.get('sow_content', ''),
                project_sponsor=project_sponsor,
                success_metrics=success_metrics,
                assigned_pm=assigned_pm,
                start_date=str(start_date)
            )
            
            st.session_state.project_data.update({
                "assigned_pm": assigned_pm,
                "project_sponsor": project_sponsor,
                "success_metrics": success_metrics,
                "start_date": start_date,
                "charter_content": result.charter_content
            })
            
            fname = get_filename("P4", "Charter", data.get('project_code'))
            save_artifact(fname, result.charter_content)
            
            st.divider()
            if "GO" in result.decision.upper():
                st.success(f"### ผลการตัดสินใจ: {result.decision}")
            else:
                st.error(f"### ผลการตัดสินใจ: {result.decision}")
                
            st.write(f"**วิเคราะห์ความเสี่ยง:** {result.risk_analysis}")
            
            with st.expander("ดู Project Charter ฉบับเต็ม"):
                st.markdown(result.charter_content)
            
            st.success("เสร็จสิ้นกระบวนการ Phase 1!")