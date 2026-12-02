import streamlit as st
import os
import re
import zipfile
import shutil
import tempfile
import fitz  # PyMuPDF
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

st.set_page_config(page_title="Scholastic IWB QA Tool", layout="wide")
st.title("📘 Scholastic IWB Automated QA Validator")
st.write("Input PDF matrum Output (.epub / .zip) file-ah upload panni Pagination, TOC, Functionality, NVDA & Alt Text check pannunga.")

col1, col2 = st.columns(2)
with col1:
    pdf_file = st.file_uploader("1. Upload Input PDF (Optional)", type=["pdf"])
with col2:
    output_file = st.file_uploader("2. Upload Output File (.epub or .zip)", type=["epub", "zip"])

def run_qa(extract_dir, pdf_path=None):
    logs = {"static": [], "func": [], "pass": 0, "error": 0, "warning": 0}
    xhtml_files, toc_files = [], []

    for root, dirs, files in os.walk(extract_dir):
        for file in files:
            full_path = os.path.join(root, file)
            if file.endswith('.xhtml') and 'toc' not in file.lower() and 'nav' not in file.lower():
                xhtml_files.append(full_path)
            if 'toc' in file.lower() or file.endswith('.ncx') or 'nav' in file.lower():
                toc_files.append(full_path)

    xhtml_files.sort()
    logs["static"].append(f"ℹ️ **Total Output XHTML Pages:** {len(xhtml_files)}")

    # 1. Pagination Check
    if pdf_path:
        pdf_doc = fitz.open(pdf_path)
        pdf_pages = len(pdf_doc)
        logs["static"].append(f"ℹ️ **Input PDF Pages:** {pdf_pages}")
        if pdf_pages != len(xhtml_files):
            logs["static"].append(f"❌ **[PAGINATION ERROR]** PDF ({pdf_pages}) vs Output ({len(xhtml_files)}) page count mismatch!")
            logs["error"] += 1
        else:
            logs["static"].append("✅ **[PASS]** Pagination count matches Input PDF.")
            logs["pass"] += 1

    # 2. Alt Text & Footer Page Check
    for html_path in xhtml_files:
        filename = os.path.basename(html_path)
        with open(html_path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f.read(), 'lxml')
            footer_pg = soup.find('footer')
            pg_trigger = footer_pg.find(attrs={"qNum": re.compile(r"^pg_\d+$")}) if footer_pg else None
            if not pg_trigger:
                logs["static"].append(f"⚠️ **[PAGINATION WARNING]** Footer Page Number trigger (`qNum='pg_X'`) missing in `{filename}`")
                logs["warning"] += 1

            for img in soup.find_all('img'):
                alt = img.get('alt')
                src = img.get('src', 'unknown')
                role = img.get('role', '')
                if alt is None:
                    logs["static"].append(f"❌ **[ALT ERROR]** Missing `alt` attribute for `{src}` in `{filename}`")
                    logs["error"] += 1
                elif alt.strip() == "" and role not in ['presentation', 'none']:
                    logs["static"].append(f"⚠️ **[ALT WARNING]** Empty alt text for `{src}` in `{filename}`")
                    logs["warning"] += 1

    # 3. TOC Check
    if not toc_files:
        logs["static"].append("❌ **[TOC ERROR]** No TOC file (`toc.ncx` / `nav.xhtml`) found!")
        logs["error"] += 1
    else:
        for toc_path in toc_files:
            toc_name = os.path.basename(toc_path)
            with open(toc_path, 'r', encoding='utf-8') as f:
                toc_soup = BeautifulSoup(f.read(), 'lxml')
                links = toc_soup.find_all('a') or toc_soup.find_all('content')
                for link in links:
                    href = link.get('href') or link.get('src')
                    if href:
                        target_file = href.split('#')[0]
                        target_id = href.split('#')[1] if '#' in href else None
                        target_path = os.path.normpath(os.path.join(os.path.dirname(toc_path), target_file))
                        if not os.path.exists(target_path):
                            logs["static"].append(f"❌ **[TOC ERROR]** Broken link in `{toc_name}`: `{href}`")
                            logs["error"] += 1
                        elif target_id:
                            with open(target_path, 'r', encoding='utf-8') as tf:
                                if f'id="{target_id}"' not in tf.read():
                                    logs["static"].append(f"❌ **[TOC ERROR]** Broken anchor ID `#{target_id}` in `{target_file}`")
                                    logs["error"] += 1
        logs["static"].append("✅ **[PASS]** TOC navigation links checked.")
        logs["pass"] += 1

    # 4. Functionality & NVDA Check
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page()

        for html_path in xhtml_files:
            filename = os.path.basename(html_path)
            file_url = f"file:///{os.path.abspath(html_path).replace(os.sep, '/')}"
            page.goto(file_url)
            page.wait_for_load_state("networkidle")

            qnum_count = page.locator("[qNum]").count()
            ans_count = page.locator("[ansBlock]").count()
            if qnum_count == 0 and ans_count == 0:
                continue

            logs["func"].append(f"#### 📄 File: `{filename}` (Triggers: {qnum_count}, Answer Blocks: {ans_count})")

            # Test Page, Question, Option Triggers
            for i in range(qnum_count):
                page.reload()
                page.wait_for_load_state("networkidle")
                el = page.locator("[qNum]").nth(i)
                q_val = el.get_attribute("qNum")
                label = el.inner_text().strip().replace('\n', ' ') or q_val

                if re.match(r"^pg_\d+$", q_val):
                    t_type, expected_prefix = "PAGE NUMBER", f"{q_val}_"
                elif "#" in q_val:
                    t_type, expected_prefix = "OPTION NUMBER", q_val
                else:
                    t_type, expected_prefix = "QUESTION NUMBER", q_val

                if el.get_attribute("tabindex") == "-1":
                    logs["func"].append(f"❌ **[NVDA ERROR]** [{t_type}] `{label}` (`{q_val}`) has `tabindex='-1'` (Unreachable via Tab key)")
                    logs["error"] += 1

                el.click(force=True)
                page.wait_for_timeout(150)
                new_exp = el.get_attribute("aria-expanded")
                matching_ans = page.locator(f"[ansBlock^='{expected_prefix}']")
                match_count = matching_ans.count()
                revealed = sum(1 for j in range(match_count) if "student-hide" not in (matching_ans.nth(j).get_attribute("class") or "") or matching_ans.nth(j).get_attribute("aria-pressed") == "true")

                if match_count > 0 and revealed == match_count and new_exp == "true":
                    logs["func"].append(f"✅ **[PASS]** [{t_type}] `{label}` (`{q_val}`) -> `aria-expanded='true'`, Revealed {revealed}/{match_count} answers.")
                    logs["pass"] += 1
                else:
                    logs["func"].append(f"❌ **[FUNC ERROR]** [{t_type}] `{label}` (`{q_val}`) -> `aria-expanded='{new_exp}'`, Revealed {revealed}/{match_count} answers.")
                    logs["error"] += 1

            # Test Individual Answer Blocks
            page.reload()
            page.wait_for_load_state("networkidle")
            ans_blocks = page.locator("[ansBlock]")
            for i in range(ans_blocks.count()):
                ans_el = ans_blocks.nth(i)
                ans_id = ans_el.get_attribute("ansBlock")
                if ans_el.get_attribute("tabindex") == "-1":
                    logs["func"].append(f"❌ **[NVDA ERROR]** [ANSWER BOX] `{ans_id}` has `tabindex='-1'`")
                    logs["error"] += 1

                ans_el.click(force=True)
                page.wait_for_timeout(100)
                pressed = ans_el.get_attribute("aria-pressed")
                cls = ans_el.get_attribute("class") or ""
                sr_text = ans_el.locator(".text-hidden").inner_text().strip() if ans_el.locator(".text-hidden").count() > 0 else ""

                if pressed == "true" or "student-hide" not in cls:
                    logs["func"].append(f"✅ **[PASS]** [ANSWER BOX] `{ans_id}` -> Visible | NVDA reads: `{sr_text}`")
                    logs["pass"] += 1
                else:
                    logs["func"].append(f"❌ **[FUNC ERROR]** [ANSWER BOX] `{ans_id}` failed to reveal.")
                    logs["error"] += 1

        browser.close()
    return logs

if st.button("🚀 Run QA Verification", type="primary"):
    if not output_file:
        st.error("Please upload Output (.epub or .zip) file first!")
    else:
        with st.spinner("Running Pagination, TOC, Functionality & NVDA checks..."):
            with tempfile.TemporaryDirectory() as tmpdir:
                pdf_path = None
                if pdf_file:
                    pdf_path = os.path.join(tmpdir, "input.pdf")
                    with open(pdf_path, "wb") as f:
                        f.write(pdf_file.read())

                out_path = os.path.join(tmpdir, output_file.name)
                with open(out_path, "wb") as f:
                    f.write(output_file.read())

                extract_dir = os.path.join(tmpdir, "extracted")
                with zipfile.ZipFile(out_path, 'r') as z:
                    z.extractall(extract_dir)

                results = run_qa(extract_dir, pdf_path)

                m1, m2, m3 = st.columns(3)
                m1.metric("✅ Passed", results["pass"])
                m2.metric("❌ Errors", results["error"])
                m3.metric("⚠️ Warnings", results["warning"])

                tab1, tab2 = st.tabs(["1️⃣ Pagination, TOC & Alt Text", "2️⃣ Functionality & NVDA Screen Reader"])
                with tab1:
                    for item in results["static"]:
                        st.markdown(item)
                with tab2:
                    for item in results["func"]:
                        st.markdown(item)
