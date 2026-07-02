import os
import json
import shutil
import glob
from datetime import datetime

# Paths configuration
WORKSPACE_DIR = "/Users/chawarat.r/Documents/workspaces/772-CCMS_Support"
ARCHIVE_DIR = os.path.join(WORKSPACE_DIR, "archive")
DOWNLOADS_DIR = "/Users/chawarat.r/Downloads"
DOWNLOADS_ARCHIVE_DIR = os.path.join(DOWNLOADS_DIR, "archive")
OBSIDIAN_ASSISTANT_DIR = "/Users/chawarat.r/Documents/Obsidian Vault/Note/Assistant"
CARD_TEMPLATES_MD_PATH = os.path.join(OBSIDIAN_ASSISTANT_DIR, "Card_Templates.md")
DASHBOARD_MD_PATH = os.path.join(OBSIDIAN_ASSISTANT_DIR, "Dashboard.md")

def parse_mumps_json(mumps_str):
    chars = []
    in_string = False
    escape = False
    for char in mumps_str:
        if char == '"' and not escape:
            in_string = not in_string
            chars.append(char)
        elif char == '\\' and in_string:
            escape = not escape
            chars.append(char)
        else:
            escape = False
            if not in_string:
                if char == '=':
                    chars.append(':')
                elif char == '|':
                    chars.append(',')
                else:
                    chars.append(char)
            else:
                chars.append(char)
    json_str = "".join(chars)
    return json.loads(json_str)

def process_raw_dump():
    dump_path = os.path.join(WORKSPACE_DIR, "raw_dump.txt")
    if not os.path.exists(dump_path):
        print("[-] raw_dump.txt not found in workspace. Skipping parsing.")
        return False, []

    print("[+] Parsing raw_dump.txt...")
    templates = []
    
    with open(dump_path, 'r', encoding='utf-8') as f:
        in_block = False
        current_lines = []
        current_key = None
        for line in f:
            line = line.strip()
            if line.startswith("---START-"):
                current_key = line.replace("---START-", "").rstrip("-")
                in_block = True
                current_lines = []
            elif line == "-END-":
                in_block = False
                data_str = "".join(current_lines)
                try:
                    parsed_data = parse_mumps_json(data_str)
                    templates.append(parsed_data)
                except Exception as e:
                    print(f"[-] Error parsing template {current_key}: {e}")
            elif in_block:
                current_lines.append(line)

    # Save to json in workspace
    json_out_path = os.path.join(WORKSPACE_DIR, "card_templates.json")
    with open(json_out_path, 'w', encoding='utf-8') as f:
        json.dump(templates, f, ensure_ascii=False, indent=2)
    print(f"[+] Saved structured card templates to {json_out_path}")

    # Generate Markdown documentation for Obsidian
    generate_markdown_doc(templates)
    return True, templates

def generate_markdown_doc(templates):
    print("[+] Generating Card_Templates.md...")
    os.makedirs(OBSIDIAN_ASSISTANT_DIR, exist_ok=True)
    
    # Sort templates by Card ID
    templates.sort(key=lambda x: x.get("S1", ""))
    
    md = []
    md.append("# 💳 Card Product Templates (YottaDB Dump)")
    md.append(f"> 📅 **อัปเดตล่าสุด:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    md.append(f"> 📂 **แหล่งที่มา:** `raw_dump.txt` (ประมวลผลเป็น JSON)")
    md.append("")
    md.append("## 📊 ข้อมูลสรุป (Summary)")
    
    total = len(templates)
    # Count by product type
    prod_types = {}
    for t in templates:
        pt = t.get("S2", {}).get("15", "N/A")
        prod_types[pt] = prod_types.get(pt, 0) + 1
        
    md.append(f"- **จำนวนเทมเพลตทั้งหมด:** {total} รายการ")
    md.append("- **การกระจายตามประเภทผลิตภัณฑ์ (Product Type):**")
    for pt, count in sorted(prod_types.items()):
        md.append(f"  - **{pt}:** {count} รายการ")
    md.append("")
    
    md.append("## 📋 รายชื่อเทมเพลตบัตรเดบิตทั้งหมด")
    md.append("| ID | ชื่อบัตร (Card Name) | BIN / Code | ประเภท (Type) | ระบบ (Platform) | ค่าธรรมเนียมแรกเข้า / รายปี | วันที่สร้าง |")
    md.append("| :--- | :--- | :--- | :---: | :---: | :--- | :---: |")
    
    for t in templates:
        s2 = t.get("S2", {})
        s4 = t.get("S4", {})
        s6 = t.get("S6", {})
        
        tid = t.get("S1", "")
        name = s2.get("4", "-")
        bin_code = s2.get("2", "-")
        ptype = s2.get("15", "-")
        platform = s2.get("17", "-")
        created_at = s6.get("3", "-")
        
        # Parse fees
        fee_list = s4.get("1", [])
        fee_str = "-"
        if fee_list:
            fees = []
            for f in fee_list:
                f_name = f.get("2", "ค่าธรรมเนียม")
                f_issue = f.get("3", 0)
                f_annual = f.get("4", 0)
                fees.append(f"แรกเข้า {f_issue} / รายปี {f_annual} ({f_name})")
            fee_str = "<br>".join(fees)
            
        md.append(f"| `{tid}` | **{name}** | {bin_code} | `{ptype}` | `{platform}` | {fee_str} | {created_at} |")
        
    md.append("\n---\n*จัดทำโดย: Antigravity AI Assistant*")
    
    with open(CARD_TEMPLATES_MD_PATH, 'w', encoding='utf-8') as f:
        f.write("\n".join(md))
    print(f"[+] Card_Templates.md created at {CARD_TEMPLATES_MD_PATH}")

def update_dashboard():
    if not os.path.exists(DASHBOARD_MD_PATH):
        print("[-] Dashboard.md not found in Assistant folder. Skipping update.")
        return
        
    print("[+] Updating Dashboard.md to include link to Card_Templates.md...")
    with open(DASHBOARD_MD_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
        
    quick_links_pattern = "## 📅 เมนูด่วน (Quick Links)"
    if quick_links_pattern in content and "Card_Templates.md" not in content:
        # We insert the link right under Inbox.md link
        inbox_link = "- [📥 กล่องบันทึกด่วน (Inbox)](./Inbox.md)"
        new_link = inbox_link + "\n- [💳 รายการเทมเพลตบัตร (Card Templates)](./Card_Templates.md)"
        updated_content = content.replace(inbox_link, new_link)
        
        with open(DASHBOARD_MD_PATH, 'w', encoding='utf-8') as f:
            f.write(updated_content)
        print("[+] Dashboard.md updated successfully.")
    else:
        print("[*] Dashboard already has link or pattern was not matched.")

def archive_files():
    # Workspace archive
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    
    files_to_archive = [
        "raw_dump.txt",
        "jira_import_Y26W02_CRPDISABLE.csv",
        "project_schedule copy.html"
    ]
    
    print("[+] Archiving raw workspace files...")
    for f in files_to_archive:
        src = os.path.join(WORKSPACE_DIR, f)
        if os.path.exists(src):
            dst = os.path.join(ARCHIVE_DIR, f)
            try:
                shutil.move(src, dst)
                print(f"  [->] Archived {f} to {ARCHIVE_DIR}/")
            except Exception as e:
                print(f"  [-] Failed to archive {f}: {e}")
                
    # Downloads archive
    os.makedirs(DOWNLOADS_ARCHIVE_DIR, exist_ok=True)
    print("[+] Cleaning up Downloads folder...")
    
    patterns = [
        os.path.join(DOWNLOADS_DIR, "tasks*.json"),
        os.path.join(DOWNLOADS_DIR, "tasks*.json.crdownload"),
        os.path.join(DOWNLOADS_DIR, "CCMSP*")
    ]
    
    for pat in patterns:
        for fpath in glob.glob(pat):
            fname = os.path.basename(fpath)
            dst = os.path.join(DOWNLOADS_ARCHIVE_DIR, fname)
            try:
                shutil.move(fpath, dst)
                print(f"  [->] Moved downloaded file {fname} to {DOWNLOADS_ARCHIVE_DIR}/")
            except Exception as e:
                print(f"  [-] Failed to move downloaded file {fname}: {e}")

def main():
    print("=========================================")
    print(" Inbox Organization & Workspace Cleanup ")
    print("=========================================")
    
    parsed, templates = process_raw_dump()
    if parsed:
        update_dashboard()
    
    archive_files()
    print("[+] Done!")

if __name__ == '__main__':
    main()
