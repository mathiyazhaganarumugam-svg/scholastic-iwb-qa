import streamlit as st
import os
import re
import gc
import time
import io
import warnings
import zipfile
from urllib.parse import urlparse
from datetime import datetime
import fitz  # PyMuPDF
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
from playwright.sync_api import sync_playwright
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

st.set_page_config(
    page_title="Scholastic IWB QA Tool",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap');

    .stApp {
        background-color: #f8fafc !important;
        color: #0f172a !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
    }
    #MainMenu, footer {visibility: hidden;}
    header[data-testid="stHeader"] {background: transparent !important;}
    [data-testid="stActionButtonIcon"], [data-testid="stBaseButton-headerNoPadding"] a {display: none !important;}

    .block-container {
        padding-top: 2.2rem !important;
        padding-bottom: 3rem !important;
        max-width: 1100px !important;
    }
    .saas-header {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 20px 28px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 24px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .header-left { display: flex; align-items: center; gap: 14px; }
    .app-icon {
        background: linear-gradient(135deg, #2563eb 0%, #4f46e5 100%);
        color: #ffffff; width: 46px; height: 46px; border-radius: 12px;
        display: flex; align-items: center; justify-content: center;
        font-size: 22px; font-weight: 700;
    }
    .app-title { font-size: 21px; font-weight: 800; color: #0f172a; margin: 0; }
    .app-subtitle { font-size: 13.5px; color: #64748b; margin: 3px 0 0 0; }
    .status-badge {
        background: #ecfdf5; border: 1px solid #a7f3d0; color: #059669;
        padding: 6px 14px; border-radius: 999px; font-size: 12px; font-weight: 700;
        display: flex; align-items: center; gap: 7px;
    }
    .status-dot { width: 8px; height: 8px; background: #10b981; border-radius: 50%; }
    .upload-header { font-size: 14.5px; font-weight: 700; color: #1e293b; margin-bottom: 8px; }
    [data-testid="stFileUploader"] {
        background-color: #ffffff !important; border: 1.5px dashed #cbd5e1 !important;
        border-radius: 14px !important; padding: 14px !important;
    }
    .file-pill-card {
        background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px;
        padding: 12px 16px; margin-top: 10px; display: flex; align-items: center; justify-content: space-between;
    }
    .file-left { display: flex; align-items: center; gap: 12px; }
    .badge-pdf {
        background: #fef2f2; color: #dc2626; border: 1px solid #fecaca;
        font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 700; padding: 5px 9px; border-radius: 8px;
    }
    .badge-zip {
        background: #eff6ff; color: #2563eb; border: 1px solid #bfdbfe;
        font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 700; padding: 5px 9px; border-radius: 8px;
    }
    .file-title { font-size: 13.5px; font-weight: 600; color: #0f172a; }
    .file-sub { font-size: 11.5px; color: #64748b; font-family: 'JetBrains Mono', monospace; }
    .verified-tag { background: #ecfdf5; color: #059669; font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 999px; }
    .kpi-wrapper { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: 22px 0; }
    .kpi-card { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px; padding: 16px 20px; }
    .kpi-title { font-size: 12px; font-weight: 600; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; }
    .kpi-number { font-size: 26px; font-weight: 800; margin-top: 4px; font-family: 'JetBrains Mono', monospace; }
    .checklist-card { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px; overflow: hidden; margin-top: 12px; }
    .chk-row { display: flex; justify-content: space-between; align-items: center; padding: 12px 18px; border-bottom: 1px solid #f1f5f9; font-size: 13.5px; color: #1e293b; }
    .chk-row:last-child { border-bottom: none; }
    .chk-active { background-color: #eff6ff; font-weight: 600; color: #1d4ed8; }
    .pill-done { background: #ecfdf5; color: #059669; padding: 3px 10px; border-radius: 999px; font-size: 11.5px; font-weight: 700; }
    .pill-run { background: #dbeafe; color: #2563eb; padding: 3px 10px; border-radius: 999px; font-size: 11.5px; font-weight: 700; }
    .pill-wait { background: #f1f5f9; color: #64748b; padding: 3px 10px; border-radius: 999px; font-size: 11.5px; font-weight: 600; }
    div.stButton > button[kind="primary"], div.stDownloadButton > button[kind="primary"] {
        background-color: #2563eb !important; color: #ffffff !important; border: none !important;
        border-radius: 10px !important; font-weight: 600 !important; padding: 0.65rem 1.5rem !important;
    }
</style>
""", unsafe_allow_html=True)

if "qa_results" not in st.session_state:
    st.session_state.qa_results = None
if "last_run_meta" not in st.session_state:
    st.session_state.last_run_meta = None

st.markdown("""
<div class="saas-header">
    <div class="header-left">
        <div class="app-icon">📘</div>
        <div>
            <div class="app-title">Scholastic IWB QA Tool</div>
            <div class="app-subtitle">Upload Input PDF & Output EPUB/ZIP to run automated QA checks and download Excel report</div>
        </div>
    </div>
    <div class="status-badge">
        <span class="status-dot"></span>
        <span>Ready for QA</span>
    </div>
</div>
""", unsafe_allow_html=True)

def format_size(bytes_val):
    return f"{bytes_val / (1024 * 1024):.2f} MB"

def render_checklist(steps_state):
    html = '<div class="checklist-card">'
    for title, status in steps_state:
        if status == "DONE":
            icon, badge, cls = "✅", '<span class="pill-done">Completed</span>', "chk-row"
        elif status == "RUNNING":
            icon, badge, cls = "🔄", '<span class="pill-run">In Progress...</span>', "chk-row chk-active"
        else:
            icon, badge, cls = "⏳", '<span class="pill-wait">Pending</span>', "chk-row"
        html += f'<div class="{cls}"><div style="display:flex;align-items:center;gap:10px;"><span>{icon}</span><span>{title}</span></div><div>{badge}</div></div>'
    html += '</div>'
    return html

def generate_multisheet_excel(issues, meta):
    wb = Workbook()
    categories = ["Pagination", "TOC", "Alt Text", "Functionality", "NVDA Accessibility"]

    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    err_fill = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
    err_font = Font(color="991B1B", bold=True)
    warn_fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
    warn_font = Font(color="92400E", bold=True)
    pass_fill = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
    pass_font = Font(color="166534", bold=True)
    thin_border = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1')
    )

    ws_sum = wb.active
    ws_sum.title = "Summary"
    ws_sum.append(["Scholastic IWB QA Validation Summary"])
    ws_sum["A1"].font = Font(size=14, bold=True, color="0F172A")
    ws_sum.append(["Package File", meta["file_name"]])
    ws_sum.append(["Validated On", meta["started_at"]])
    ws_sum.append(["Processing Time", meta["duration"]])
    ws_sum.append([])

    ws_sum.append(["Category", "Errors", "Warnings", "Status"])
    for cell in ws_sum[6]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    for cat in categories:
        cat_issues = [i for i in issues if i["Category"] == cat]
        err_cnt = sum(1 for i in cat_issues if i["Severity"] == "ERROR")
        warn_cnt = sum(1 for i in cat_issues if i["Severity"] == "WARNING")
        status = "FAIL" if err_cnt > 0 else ("WARNING" if warn_cnt > 0 else "PASS")
        ws_sum.append([cat, err_cnt, warn_cnt, status])
        row_idx = ws_sum.max_row
        st_cell = ws_sum.cell(row=row_idx, column=4)
        st_cell.alignment = Alignment(horizontal="center")
        if status == "FAIL":
            st_cell.fill, st_cell.font = err_fill, err_font
        elif status == "WARNING":
            st_cell.fill, st_cell.font = warn_fill, warn_font
        else:
            st_cell.fill, st_cell.font = pass_fill, pass_font

    for col_letter, width in [("A", 26), ("B", 18), ("C", 18), ("D", 18)]:
        ws_sum.column_dimensions[col_letter].width = width

    for cat in categories:
        ws = wb.create_sheet(title=cat)
        headers = ["S.No", "Severity", "File Name", "Element / Reference", "Issue Description"]
        ws.append(headers)
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="left", vertical="center")

        cat_items = [i for i in issues if i["Category"] == cat]
        if not cat_items:
            ws.append([1, "PASS", "All Files", "-", f"No issues found in {cat}."])
            ws.cell(row=2, column=2).fill = pass_fill
            ws.cell(row=2, column=2).font = pass_font
        else:
            for idx, item in enumerate(cat_items, start=1):
                ws.append([idx, item["Severity"], item["File"], item["Element / Reference"], item["Description"]])
                r_idx = ws.max_row
                sev_cell = ws.cell(row=r_idx, column=2)
                if item["Severity"] == "ERROR":
                    sev_cell.fill, sev_cell.font = err_fill, err_font
                elif item["Severity"] == "WARNING":
                    sev_cell.fill, sev_cell.font = warn_fill, warn_font
                for c in range(1, 6):
                    ws.cell(row=r_idx, column=c).border = thin_border
                    ws.cell(row=r_idx, column=c).alignment = Alignment(wrap_text=True, vertical="top")

        for col_letter, width in [("A", 8), ("B", 14), ("C", 22), ("D", 28), ("E", 65)]:
            ws.column_dimensions[col_letter].width = width

    output = io.BytesIO()
    wb.save(output)
    return output.getvalue()

def check_unclicked_answer_leaks_static(soup, fname, log_issue, results):
    """
    Detects answers that are prematurely visible BEFORE clicking (Initial Default State):
    1. ansBlock missing 'student-hide' class on page load
    2. Nested child spans inside student-hide missing aria-hidden='true' or having inline visible color/opacity overrides
       (e.g., <span aria-hidden="true">5<span>x</span></span> where inner <span> leaks 'x' visibly!)
    """
    ans_blocks = soup.find_all(attrs=lambda a: a and ('ansBlock' in a or 'ansblock' in a))
    for blk in ans_blocks:
        ans_id = blk.get('ansBlock') or blk.get('ansblock') or 'unknown_ansBlock'
        classes = blk.get('class') or []
        pressed = blk.get('aria-pressed')
        ans_text = blk.get_text(strip=True)

        # Case 1: Answer block doesn't even have 'student-hide' initially or is already pressed
        if 'student-hide' not in classes or pressed == 'true':
            log_issue(
                "Functionality", "ERROR", fname, ans_id,
                f"[Initial State Leak] Answer '{ans_text}' ({ans_id}) is already revealed before clicking (missing 'student-hide' or aria-pressed='true')."
            )
            results["error"] += 1
            continue

        # Case 2: Nested child elements inside student-hide missing aria-hidden="true" or overriding style
        # In Scholastic template, top-level visual spans inside ansBlock must have aria-hidden="true"
        # and nested spans inside them can inherit CSS color/visibility unless properly styled.
        direct_spans = blk.find_all('span', recursive=False)
        for sp in direct_spans:
            if sp.get('aria-hidden') != 'true' and 'text-hidden' not in (sp.get('class') or []):
                log_issue(
                    "Functionality", "ERROR", fname, ans_id,
                    f"[Initial State Leak] Answer text '{sp.get_text(strip=True)}' inside {ans_id} is missing aria-hidden='true' and may appear visible before click."
                )
                results["error"] += 1

            # Check nested child spans inside visual span (like <span>5<span>x</span></span>)
            nested_spans = sp.find_all('span')
            for nsp in nested_spans:
                nsp_txt = nsp.get_text(strip=True)
                nsp_classes = nsp.get('class') or []
                nsp_style = (nsp.get('style') or '').lower()
                if nsp_txt and ('color' in nsp_style or 'opacity' in nsp_style or 'visibility' in nsp_style or len(nsp_classes) > 0):
                    # Flag nested styled spans inside student-hide blocks that can leak text before click
                    if nsp.get('aria-hidden') != 'true':
                        log_issue(
                            "Functionality", "WARNING", fname, ans_id,
                            f"[Potential Pre-Click Answer Leak] Nested <span class='{' '.join(nsp_classes)}'> containing '{nsp_txt}' inside {ans_id} may remain visible before clicking."
                        )
                        results["warning"] += 1

def audit_nvda_and_reading_order_static(soup, fname, css_map, log_issue, results):
    issues_before = len(results["issues"])

    # 1. Landmark Order Check
    landmarks = [el.name for el in soup.find_all(['header', 'main', 'footer'])]
    if 'header' in landmarks and 'main' in landmarks and landmarks.index('header') > landmarks.index('main'):
        log_issue("NVDA Accessibility", "ERROR", fname, "Landmark Order", "Reading Order Error: <header> appears after <main> in DOM; NVDA reads main content before header.")
        results["error"] += 1
    if 'footer' in landmarks and 'main' in landmarks and landmarks.index('footer') < landmarks.index('main'):
        log_issue("NVDA Accessibility", "ERROR", fname, "Landmark Order", "Reading Order Error: <footer> appears before <main> in DOM; NVDA reads page number before questions.")
        results["error"] += 1

    # 2. Question -> Option -> Answer DOM Sequence & NVDA Labels
    all_nodes = soup.find_all(attrs=lambda attrs: attrs and ('qnum' in attrs or 'qNum' in attrs or 'ansblock' in attrs or 'ansBlock' in attrs))
    last_q_prefix = None
    seen_prefixes = set()

    for node in all_nodes:
        q_num = node.get('qNum') or node.get('qnum')
        ans_block = node.get('ansBlock') or node.get('ansblock')

        if q_num:
            if re.match(r"^pg_\d+$", q_num):
                continue
            base_q = q_num.split('#')[0]
            if last_q_prefix and base_q != last_q_prefix and base_q in seen_prefixes:
                log_issue("NVDA Accessibility", "ERROR", fname, q_num, f"Reading Order Error: '{q_num}' appears out of sequence after '{last_q_prefix}'. NVDA reads questions out of order.")
                results["error"] += 1
            last_q_prefix = base_q
            seen_prefixes.add(base_q)

            aria_lbl = (node.get('aria-label') or '').strip()
            txt = node.get_text(strip=True)
            if not aria_lbl and not txt:
                log_issue("NVDA Accessibility", "ERROR", fname, q_num, f"NVDA Label Missing: Trigger '{q_num}' has no text or aria-label for screen reader.")
                results["error"] += 1

        if ans_block:
            if last_q_prefix and not ans_block.startswith(last_q_prefix):
                log_issue("NVDA Accessibility", "ERROR", fname, ans_block, f"Reading Order Error: Answer block '{ans_block}' appears under '{last_q_prefix}' in DOM. NVDA reads wrong answer sequence.")
                results["error"] += 1

            aria_lbl = (node.get('aria-label') or '').strip()
            sr_el = node.find(class_='text-hidden')
            sr_txt = sr_el.get_text(strip=True) if sr_el else node.get_text(strip=True)

            if not aria_lbl:
                log_issue("NVDA Accessibility", "WARNING", fname, ans_block, f"NVDA Warning: Answer block '{ans_block}' missing aria-label='reveal Answer'.")
                results["warning"] += 1
            if not sr_txt:
                log_issue("NVDA Accessibility", "ERROR", fname, ans_block, f"NVDA Content Missing: Answer block '{ans_block}' has empty answer text.")
                results["error"] += 1

    # 3. Visual Top-to-Bottom CSS Position vs DOM Reading Order Check
    main_tag = soup.find('main') or soup
    q_triggers = main_tag.find_all(attrs={"qNum": True}) + main_tag.find_all(attrs={"qnum": True})
    prev_top = -1.0
    prev_q = ""

    for q_el in q_triggers:
        q_id = q_el.get('qNum') or q_el.get('qnum') or ""
        if re.match(r"^pg_\d+$", q_id):
            continue
        el_id = q_el.get('id')
        style_str = q_el.get('style', '')
        top_val = None

        m_inline = re.search(r'top\s*:\s*([\d.]+)px', style_str)
        if m_inline:
            top_val = float(m_inline.group(1))
        elif el_id and el_id in css_map:
            top_val = css_map[el_id]

        if top_val is not None:
            if prev_top != -1.0 and top_val < (prev_top - 25.0):
                log_issue("NVDA Accessibility", "WARNING", fname, q_id, f"Visual vs NVDA Reading Order Mismatch: '{q_id}' (top:{top_val}px) is visually above '{prev_q}' (top:{prev_top}px), but comes later in DOM reading order.")
                results["warning"] += 1
            prev_top = top_val
            prev_q = q_id

    if len(results["issues"]) == issues_before:
        results["pass"] += 1

def safe_trigger_click(locator_el):
    try:
        locator_el.click(force=True, timeout=1000)
        return True, None
    except Exception:
        try:
            locator_el.dispatch_event("click", timeout=1000)
            return True, None
        except Exception as e2:
            return False, str(e2).splitlines()[0]

def reset_page_answers(page):
    page.evaluate("""() => {
        document.querySelectorAll('[qNum]').forEach(el => {
            if (el.getAttribute('aria-expanded') === 'true') el.click();
        });
        document.querySelectorAll('[ansBlock]').forEach(el => {
            el.classList.add('student-hide');
            if (el.hasAttribute('aria-pressed')) el.setAttribute('aria-pressed', 'false');
        });
    }""")

# =====================================================================
# MAIN USER WORKSPACE
# =====================================================================
col1, col2 = st.columns(2, gap="large")
with col1:
    st.markdown('<div class="upload-header">📄 Step 1: Upload Input PDF (Optional)</div>', unsafe_allow_html=True)
    pdf_file = st.file_uploader("Upload Input PDF", type=["pdf"], label_visibility="collapsed")
    if pdf_file:
        st.markdown(f"""
        <div class="file-pill-card">
            <div class="file-left">
                <span class="badge-pdf">PDF</span>
                <div>
                    <div class="file-title">{pdf_file.name}</div>
                    <div class="file-sub">{format_size(pdf_file.size)}</div>
                </div>
            </div>
            <span class="verified-tag">✓ Loaded</span>
        </div>
        """, unsafe_allow_html=True)

with col2:
    st.markdown('<div class="upload-header">📦 Step 2: Upload Output File (.EPUB or .ZIP)</div>', unsafe_allow_html=True)
    output_file = st.file_uploader("Upload Output Package", type=["epub", "zip"], label_visibility="collapsed")
    if output_file:
        st.markdown(f"""
        <div class="file-pill-card">
            <div class="file-left">
                <span class="badge-zip">EPUB / ZIP</span>
                <div>
                    <div class="file-title">{output_file.name}</div>
                    <div class="file-sub">{format_size(output_file.size)}</div>
                </div>
            </div>
            <span class="verified-tag">✓ Ready</span>
        </div>
        """, unsafe_allow_html=True)

st.write("")
btn_col, _ = st.columns([2.2, 5.8])
run_btn = btn_col.button("🚀 Step 3: Run QA Validation", type="primary", width="stretch")

if run_btn:
    if not output_file:
        st.error("Please upload an Output (.epub or .zip) file first.")
    else:
        start_ts = time.time()
        started_str = datetime.now().strftime("%d %b %Y, %I:%M %p")

        status_banner = st.empty()
        progress_bar = st.progress(0.0)
        checklist_area = st.empty()

        steps = [
            ["Checking Pagination & Page Count", "PENDING"],
            ["Validating Table of Contents (TOC) Links", "PENDING"],
            ["Checking Image Alt Text & Footer Page Markers", "PENDING"],
            ["Auditing NVDA Screen Reader & Reading Order", "PENDING"],
            ["Testing Pre-Click Visibility & Click-to-Reveal Functionality", "PENDING"],
            ["Preparing Category-Wise Excel Report", "PENDING"]
        ]

        def update_progress(active_idx, pct, msg):
            elapsed = time.time() - start_ts
            for i in range(len(steps)):
                steps[i][1] = "DONE" if i < active_idx else ("RUNNING" if i == active_idx else "PENDING")

            status_banner.markdown(f"""
            <div style="display:flex; justify-content:space-between; align-items:center; margin:14px 0 6px 0; padding:10px 14px; background:#eff6ff; border:1px solid #bfdbfe; border-radius:10px;">
                <span style="color:#1d4ed8; font-weight:600; font-size:13.5px;">🔄 {msg}</span>
                <span style="font-family:'JetBrains Mono', monospace; color:#1e40af; font-weight:700; font-size:13px;">
                    {int(pct*100)}% &nbsp;|&nbsp; ⏱️ {elapsed:.2f}s
                </span>
            </div>
            """, unsafe_allow_html=True)
            progress_bar.progress(min(pct, 1.0))
            checklist_area.markdown(render_checklist(steps), unsafe_allow_html=True)

        results = {"pass": 0, "error": 0, "warning": 0, "issues": []}

        def log_issue(category, severity, file_name, element_id, description):
            results["issues"].append({
                "Category": category,
                "Severity": severity,
                "File": file_name,
                "Element / Reference": element_id,
                "Description": description
            })

        try:
            zip_bytes = io.BytesIO(output_file.getvalue())
            with zipfile.ZipFile(zip_bytes, 'r') as zf:
                all_names = zf.namelist()
                zip_lookup = {n.lstrip('./'): n for n in all_names}

                xhtml_names = sorted([
                    n for n in all_names
                    if n.lower().endswith('.xhtml') and 'toc' not in n.lower() and 'nav' not in n.lower()
                ])
                toc_names = sorted([
                    n for n in all_names
                    if 'toc' in n.lower() or n.lower().endswith('.ncx') or 'nav' in n.lower()
                ])

                css_top_map = {}
                for n in all_names:
                    if n.lower().endswith('.css'):
                        css_txt = zf.read(n).decode('utf-8', errors='ignore')
                        for m in re.finditer(r'#([a-zA-Z0-9_-]+)\s*\{[^}]*?top\s*:\s*([\d.]+)px', css_txt):
                            css_top_map[m.group(1)] = float(m.group(2))

                # 1. Pagination
                update_progress(0, 0.12, "Checking pagination parity...")
                if pdf_file:
                    with fitz.open(stream=pdf_file.getvalue(), filetype="pdf") as pdf_doc:
                        pdf_pages = len(pdf_doc)
                    if pdf_pages != len(xhtml_names):
                        log_issue("Pagination", "ERROR", "Package Root", "Page Count", f"Page count mismatch: Input PDF has {pdf_pages} pages, Output has {len(xhtml_names)} pages.")
                        results["error"] += 1
                    else:
                        results["pass"] += 1

                # 2. TOC
                update_progress(1, 0.25, "Validating TOC navigation links...")
                if not toc_names:
                    log_issue("TOC", "ERROR", "Package Root", "TOC File", "No TOC file (toc.ncx / nav.xhtml) found in package.")
                    results["error"] += 1
                else:
                    all_names_set = set(all_names)
                    for toc_name in toc_names:
                        toc_content = zf.read(toc_name).decode('utf-8', errors='ignore')
                        toc_soup = BeautifulSoup(toc_content, 'lxml')
                        links = toc_soup.find_all('a') or toc_soup.find_all('content')
                        toc_dir = os.path.dirname(toc_name)
                        for link in links:
                            href = link.get('href') or link.get('src')
                            if href:
                                target_file = href.split('#')[0]
                                target_id = href.split('#')[1] if '#' in href else None
                                resolved = os.path.normpath(os.path.join(toc_dir, target_file)).replace('\\', '/')
                                if resolved.startswith('./'):
                                    resolved = resolved[2:]
                                if resolved not in all_names_set:
                                    log_issue("TOC", "ERROR", os.path.basename(toc_name), href, f"Broken file link '{href}'.")
                                    results["error"] += 1
                                elif target_id:
                                    target_html = zf.read(resolved).decode('utf-8', errors='ignore')
                                    if f'id="{target_id}"' not in target_html:
                                        log_issue("TOC", "ERROR", os.path.basename(toc_name), href, f"Broken anchor ID '#{target_id}' in '{target_file}'.")
                                        results["error"] += 1
                    results["pass"] += 1

                # 3 & 4. Alt Text, Footer Markers, Pre-Click Leaks & NVDA Reading Order
                update_progress(2, 0.40, "Checking Alt Text, Pre-Click Leaks & NVDA Reading Order...")
                for xname in xhtml_names:
                    fname = os.path.basename(xname)
                    html_str = zf.read(xname).decode('utf-8', errors='ignore')
                    soup = BeautifulSoup(html_str, 'lxml')

                    footer_pg = soup.find('footer')
                    pg_trigger = footer_pg.find(attrs={"qNum": re.compile(r"^pg_\d+$")}) if footer_pg else None
                    if not pg_trigger:
                        log_issue("Pagination", "WARNING", fname, "footer > qNum", "Footer Page Number trigger (qNum='pg_X') is missing.")
                        results["warning"] += 1

                    for img in soup.find_all('img'):
                        alt = img.get('alt')
                        src = img.get('src', 'unknown')
                        role = img.get('role', '')
                        if alt is None:
                            log_issue("Alt Text", "ERROR", fname, src, f"Missing 'alt' attribute for image '{src}'.")
                            results["error"] += 1
                        elif alt.strip() == "" and role not in ['presentation', 'none']:
                            log_issue("Alt Text", "WARNING", fname, src, f"Empty 'alt' attribute for image '{src}'.")
                            results["warning"] += 1

                    check_unclicked_answer_leaks_static(soup, fname, log_issue, results)
                    audit_nvda_and_reading_order_static(soup, fname, css_top_map, log_issue, results)

                gc.collect()
                update_progress(4, 0.55, "Testing Pre-Click Visibility & Interactive Clicks...")

                # 5. Lightweight Playwright Check (With CSS enabled to verify actual computed visibility before & after click!)
                with sync_playwright() as p:
                    chromium_path = "/usr/bin/chromium" if os.path.exists("/usr/bin/chromium") else None
                    browser = p.chromium.launch(
                        executable_path=chromium_path,
                        headless=True,
                        args=[
                            "--no-sandbox",
                            "--disable-dev-shm-usage",
                            "--disable-gpu",
                            "--disable-extensions",
                            "--no-zygote"
                        ]
                    )
                    context = browser.new_context()

                    def handle_lightweight_route(route):
                        req_type = route.request.resource_type
                        if req_type in ["image", "font", "media"]:
                            route.abort()
                            return
                        parsed = urlparse(route.request.url)
                        rel_path = parsed.path.lstrip('/')
                        if rel_path in zip_lookup:
                            raw_bytes = zf.read(zip_lookup[rel_path])
                            if rel_path.lower().endswith('.xhtml'):
                                ctype = "text/html; charset=utf-8"
                            elif rel_path.lower().endswith('.css'):
                                ctype = "text/css; charset=utf-8"
                            else:
                                ctype = "application/javascript"
                            route.fulfill(status=200, body=raw_bytes, content_type=ctype)
                        else:
                            route.abort()

                    context.route("http://iwb.local/**", handle_lightweight_route)
                    page = context.new_page()

                    for idx, xname in enumerate(xhtml_names):
                        fname = os.path.basename(xname)
                        pct = 0.55 + (0.38 * ((idx + 1) / max(len(xhtml_names), 1)))
                        update_progress(4, pct, f"Checking answer visibility & clicks on {fname} ({idx+1}/{len(xhtml_names)})...")

                        virtual_url = f"http://iwb.local/{xname.lstrip('./')}"
                        page.goto(virtual_url, wait_until="domcontentloaded")
                        page.wait_for_timeout(60)

                        # A. Check BEFORE clicking: Is any child span inside .student-hide visibly rendered by CSS?
                        leaked_answers = page.evaluate("""() => {
                            const leaks = [];
                            document.querySelectorAll('[ansBlock].student-hide').forEach(blk => {
                                const ansId = blk.getAttribute('ansBlock') || 'unknown';
                                const spans = blk.querySelectorAll('span');
                                for (const sp of spans) {
                                    // Ignore screen-reader-only .text-hidden spans (usually 1px clip)
                                    if (sp.classList.contains('text-hidden') || sp.closest('.text-hidden')) continue;
                                    const directText = Array.from(sp.childNodes)
                                        .filter(n => n.nodeType === Node.TEXT_NODE)
                                        .map(n => n.textContent.trim())
                                        .join('');
                                    if (!directText) continue;

                                    const style = window.getComputedStyle(sp);
                                    const isVisible = (
                                        style.display !== 'none' &&
                                        style.visibility !== 'hidden' &&
                                        parseFloat(style.opacity || '1') > 0.05 &&
                                        style.color !== 'rgba(0, 0, 0, 0)' &&
                                        style.color !== 'transparent'
                                    );
                                    if (isVisible) {
                                        leaks.push({ ansId, text: directText, color: style.color });
                                        break;
                                    }
                                }
                            });
                            return leaks;
                        }""")

                        for leak in leaked_answers:
                            log_issue(
                                "Functionality", "ERROR", fname, leak["ansId"],
                                f"[Answer Visible Before Click] Text '{leak['text']}' inside '{leak['ansId']}' is visibly rendered (color: {leak['color']}) before clicking!"
                            )
                            results["error"] += 1

                        qnum_count = page.locator("[qNum]").count()
                        ans_count = page.locator("[ansBlock]").count()
                        if qnum_count == 0 and ans_count == 0:
                            continue

                        # B. Check Click-to-Reveal on Page, Question, Option Triggers
                        for i in range(qnum_count):
                            reset_page_answers(page)
                            el = page.locator("[qNum]").nth(i)
                            q_val = el.get_attribute("qNum") or f"qNum_{i}"
                            label = (el.inner_text() or "").strip().replace('\n', ' ') or q_val

                            if re.match(r"^pg_\d+$", q_val):
                                t_type, expected_prefix = "Page Number", f"{q_val}_"
                            elif "#" in q_val:
                                t_type, expected_prefix = "Option Number", q_val
                            else:
                                t_type, expected_prefix = "Question Number", q_val

                            clicked, click_err = safe_trigger_click(el)
                            if not clicked:
                                log_issue("Functionality", "ERROR", fname, q_val, f"[{t_type}] '{label}' ({q_val}) click failed ({click_err}).")
                                results["error"] += 1
                                continue

                            page.wait_for_timeout(35)
                            new_exp = el.get_attribute("aria-expanded")
                            matching_ans = page.locator(f"[ansBlock^='{expected_prefix}']")
                            match_count = matching_ans.count()

                            if match_count == 0:
                                if new_exp == "true":
                                    results["pass"] += 1
                                else:
                                    log_issue("Functionality", "WARNING", fname, q_val, f"[{t_type}] '{label}' ({q_val}) has 0 ansBlock elements and aria-expanded='{new_exp}'.")
                                    results["warning"] += 1
                            else:
                                revealed = sum(
                                    1 for j in range(match_count)
                                    if "student-hide" not in (matching_ans.nth(j).get_attribute("class") or "")
                                    or matching_ans.nth(j).get_attribute("aria-pressed") == "true"
                                )
                                if revealed == match_count and new_exp == "true":
                                    results["pass"] += 1
                                else:
                                    log_issue("Functionality", "ERROR", fname, q_val, f"[{t_type}] '{label}' ({q_val}) clicked -> Revealed {revealed}/{match_count} answers (aria-expanded='{new_exp}').")
                                    results["error"] += 1

                        # C. Check Individual Answer Box Clicks
                        reset_page_answers(page)
                        ans_blocks = page.locator("[ansBlock]")
                        for i in range(ans_blocks.count()):
                            ans_el = ans_blocks.nth(i)
                            ans_id = ans_el.get_attribute("ansBlock") or f"ansBlock_{i}"

                            clicked, click_err = safe_trigger_click(ans_el)
                            if not clicked:
                                log_issue("Functionality", "ERROR", fname, ans_id, f"[Answer Box] '{ans_id}' click failed ({click_err}).")
                                results["error"] += 1
                                continue

                            page.wait_for_timeout(30)
                            pressed = ans_el.get_attribute("aria-pressed")
                            cls = ans_el.get_attribute("class") or ""

                            if pressed == "true" or "student-hide" not in cls:
                                results["pass"] += 1
                            else:
                                log_issue("Functionality", "ERROR", fname, ans_id, f"[Answer Box] '{ans_id}' clicked, but answer content remained hidden.")
                                results["error"] += 1

                    context.close()
                    browser.close()
                gc.collect()

            # 6. Excel Report Generation
            update_progress(5, 0.96, "Creating category-wise Excel report...")
            total_duration = time.time() - start_ts

            for s in steps:
                s[1] = "DONE"
            progress_bar.progress(1.0)
            status_banner.markdown(f"""
            <div style="display:flex; justify-content:space-between; align-items:center; margin:14px 0 6px 0; padding:12px 16px; background:#ecfdf5; border:1px solid #a7f3d0; border-radius:10px;">
                <span style="color:#059669; font-weight:700; font-size:14px;">✅ QA Validation Completed Successfully</span>
                <span style="font-family:'JetBrains Mono', monospace; color:#047857; font-weight:700; font-size:13px;">
                    100% &nbsp;|&nbsp; ⏱️ Total Time: {total_duration:.2f}s
                </span>
            </div>
            """, unsafe_allow_html=True)
            checklist_area.markdown(render_checklist(steps), unsafe_allow_html=True)

            st.session_state.qa_results = results
            st.session_state.last_run_meta = {
                "file_name": output_file.name,
                "started_at": started_str,
                "duration": f"{total_duration:.2f}s"
            }

        except Exception as fatal_err:
            st.error(f"Validation error: {fatal_err}")

# =====================================================================
# SUMMARY KPI CARDS, DOWNLOAD EXCEL & CATEGORY TABS
# =====================================================================
if st.session_state.qa_results:
    res = st.session_state.qa_results
    meta = st.session_state.last_run_meta

    st.markdown(f"""
    <div class="kpi-wrapper">
        <div class="kpi-card">
            <div class="kpi-title">Passed Checks</div>
            <div class="kpi-number" style="color:#059669;">{res['pass']}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">Errors Found</div>
            <div class="kpi-number" style="color:#dc2626;">{res['error']}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">Warnings</div>
            <div class="kpi-number" style="color:#d97706;">{res['warning']}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">Processing Time</div>
            <div class="kpi-number" style="color:#2563eb;">{meta['duration']}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    excel_bytes = generate_multisheet_excel(res["issues"], meta)
    st.download_button(
        label="📥 Download Category-Wise Error Report (.xlsx)",
        data=excel_bytes,
        file_name=f"QA_Report_{os.path.splitext(meta['file_name'])[0]}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary"
    )

    st.write("")
    st.markdown("#### Category-Wise Issue Preview")
    cats = ["Pagination", "TOC", "Alt Text", "Functionality", "NVDA Accessibility"]
    cat_tabs = st.tabs([
        f"{c} ({sum(1 for i in res['issues'] if i['Category'] == c)})"
        for c in cats
    ])
    for tab, cat_name in zip(cat_tabs, cats):
        with tab:
            cat_rows = [
                {
                    "Severity": i["Severity"],
                    "File Name": i["File"],
                    "Element / Reference": i["Element / Reference"],
                    "Issue Description": i["Description"]
                }
                for i in res["issues"] if i["Category"] == cat_name
            ]
            if cat_rows:
                st.dataframe(cat_rows, width="stretch", hide_index=True)
            else:
                st.success(f"No issues found in {cat_name}.")
