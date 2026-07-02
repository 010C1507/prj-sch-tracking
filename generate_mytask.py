import json
import os
import glob
from datetime import datetime

# Define paths
WORKSPACE_DIR = '/Users/chawarat.r/Documents/workspaces/772-CCMS_Support'
TASKS_JSON_PATH = os.path.join(WORKSPACE_DIR, 'tasks.json')
TASKS_JS_PATH = os.path.join(WORKSPACE_DIR, 'tasks.js')
OBSIDIAN_DIR = '/Users/chawarat.r/Documents/Obsidian Vault/Note/MyTask'
MYTASK_MD_PATH = os.path.join(OBSIDIAN_DIR, 'MyTask.md')

def get_latest_downloaded_file():
    downloads_dir = '/Users/chawarat.r/Downloads'
    # Find all tasks files
    files = (glob.glob(os.path.join(downloads_dir, 'tasks*.json')) + 
             glob.glob(os.path.join(downloads_dir, 'tasks*.json.crdownload')))
    if not files:
        return None
    # Sort by modification time (newest first)
    files.sort(key=os.path.getmtime, reverse=True)
    return files[0]

def main():
    print("Starting backup and markdown generation...")
    
    # 1. Find the latest exported json
    download_path = get_latest_downloaded_file()
    if not download_path or not os.path.exists(download_path):
        print("Error: No exported tasks file found in Downloads.")
        return
        
    print(f"Reading exported file from: {download_path}")
    with open(download_path, 'r', encoding='utf-8') as f:
        tasks = json.load(f)

    # Migrate legacy 16-week schedules to 48-week schedules
    for t in tasks:
        sch = t.get('schedule', [])
        if not sch:
            t['schedule'] = [''] * 48
        elif len(sch) == 16:
            new_sch = [''] * 48
            for i in range(16):
                new_sch[20 + i] = sch[i]
            t['schedule'] = new_sch
        elif len(sch) < 48:
            t['schedule'] = sch + [''] * (48 - len(sch))
        
    print(f"Successfully loaded and migrated {len(tasks)} tasks from exported file.")

    # 2. Overwrite tasks.json in workspace
    with open(TASKS_JSON_PATH, 'w', encoding='utf-8') as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)
    print(f"Updated {TASKS_JSON_PATH}")

    # 3. Overwrite tasks.js in workspace (Fallback format)
    with open(TASKS_JS_PATH, 'w', encoding='utf-8') as f:
        f.write("// Fallback tasks data for opening project_schedule.html directly without a local server\n")
        f.write("window.tasksFallback = ")
        json.dump(tasks, f, ensure_ascii=False, indent=2)
        f.write(";\n")
    print(f"Updated {TASKS_JS_PATH}")

    # 4. Generate MyTask.md
    WEEKS = []
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    for m in months:
        for w in ["W1", "W2", "W3", "W4"]:
            WEEKS.append(f"{m} {w}")

    now = datetime.now()
    month_idx = now.month - 1
    day = now.day
    
    if 0 <= month_idx <= 11:
        if 1 <= day <= 7:
            week_idx = 0
        elif 8 <= day <= 14:
            week_idx = 1
        elif 15 <= day <= 21:
            week_idx = 2
        else:
            week_idx = 3
        current_week_idx = (month_idx * 4) + week_idx
    else:
        current_week_idx = -1

    def format_schedule(sch):
        parts = []
        for idx, val in enumerate(sch):
            if idx < len(WEEKS) and val and str(val).strip():
                clean_val = str(val).strip()
                is_today = False
                if idx == current_week_idx:
                    try:
                        if int(clean_val) == day:
                            is_today = True
                    except ValueError:
                        pass
                
                if is_today:
                    parts.append(f"{WEEKS[idx]}: 🚨 **{clean_val} (DUE TODAY!)**")
                else:
                    parts.append(f"{WEEKS[idx]}: **{clean_val}**")
        return "<br>".join(parts) if parts else "-"

    def format_text(txt):
        if not txt:
            return "-"
        # Replace newlines with <br> for markdown table cell compatibility
        return str(txt).replace('\n', '<br>')

    def get_status_emoji(status):
        status_map = {
            'Done': '🟢 Done',
            'Dev': '🟡 Dev',
            'Test': '🔵 Test',
            'RA': '🟣 RA',
            'Wait': '⏳ Wait',
            'UAT-SignOff': '🌐 UAT-SignOff',
            'uat-signoff': '🌐 UAT-SignOff',
            'Cancel': '❌ Cancel',
            'Reject': '🚫 Reject',
            '': '⚪ (No Status)'
        }
        return status_map.get(status, f"❓ {status}")

    # Calculate status counts
    status_counts = {}
    for t in tasks:
        s = t.get('status', '')
        status_counts[s] = status_counts.get(s, 0) + 1

    md = []
    md.append("# 📋 CCMS Project Schedule & Daily Backup")
    md.append(f"> 📅 **Backup Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    md.append(f"> 📁 **Source:** `tasks.json` (Exported from Project_Schedule.html)")
    md.append("")
    
    # Calculate due today count
    due_today_count = 0
    for t in tasks:
        sch = t.get('schedule', [])
        if current_week_idx != -1 and current_week_idx < len(sch):
            val = sch[current_week_idx]
            if val and str(val).strip():
                clean_val = str(val).strip()
                try:
                    if int(clean_val) == day:
                        due_today_count += 1
                except ValueError:
                    pass

    # Summary Dashboard
    md.append("## 📊 Summary Dashboard")
    md.append(f"> 🚨 **Due Today Tasks:** **{due_today_count}**")
    md.append("")
    md.append("| Status | Count |")
    md.append("| :--- | ---: |")
    # Sort statuses logically
    ordered_statuses = ['Done', 'Dev', 'Test', 'RA', 'Wait', 'UAT-SignOff', '', 'Cancel', 'Reject']
    for s in ordered_statuses:
        count = status_counts.get(s, 0)
        # Combine UAT-SignOff and uat-signoff counts if both exist
        if s == 'UAT-SignOff':
            count += status_counts.get('uat-signoff', 0)
        md.append(f"| {get_status_emoji(s)} | {count} |")
    md.append("")

    # Active / Pending Tasks (everything except Done, Cancel, Reject)
    active_statuses = {'Dev', 'Test', 'RA', 'Wait', 'UAT-SignOff', 'uat-signoff', ''}
    active_tasks = [t for t in tasks if t.get('status', '') in active_statuses]
    
    md.append("## 🔥 Active & Pending Tasks")
    if active_tasks:
        md.append("| Status | Project / Task | Category | Assignee | Scheduled Weeks | Remark |")
        md.append("| :---: | :--- | :--- | :--- | :--- | :--- |")
        for t in active_tasks:
            status_str = get_status_emoji(t.get('status', ''))
            prj_str = format_text(t.get('prj', ''))
            cat_str = t.get('category', '-')
            assignee_str = format_text(t.get('assignee', '-'))
            sched_str = format_schedule(t.get('schedule', []))
            remark_str = format_text(t.get('remark', '-'))
            md.append(f"| {status_str} | {prj_str} | {cat_str} | {assignee_str} | {sched_str} | {remark_str} |")
    else:
        md.append("*No active tasks found.*")
    md.append("")

    # Tasks by Category
    md.append("## 📁 Tasks by Category")
    
    # Get unique categories
    categories = sorted(list(set(t.get('category', 'Uncategorized') for t in tasks)))
    for cat in categories:
        cat_tasks = [t for t in tasks if t.get('category') == cat]
        md.append(f"### 📌 {cat} ({len(cat_tasks)})")
        md.append("| Status | Project / Task | Assignee | Scheduled Weeks | Remark |")
        md.append("| :---: | :--- | :--- | :--- | :--- |")
        for t in cat_tasks:
            status_str = get_status_emoji(t.get('status', ''))
            prj_str = format_text(t.get('prj', ''))
            assignee_str = format_text(t.get('assignee', '-'))
            sched_str = format_schedule(t.get('schedule', []))
            remark_str = format_text(t.get('remark', '-'))
            md.append(f"| {status_str} | {prj_str} | {assignee_str} | {sched_str} | {remark_str} |")
        md.append("")

    # Ensure output directory exists
    os.makedirs(os.path.dirname(MYTASK_MD_PATH), exist_ok=True)
    
    # Write the markdown file
    with open(MYTASK_MD_PATH, 'w', encoding='utf-8') as f:
        f.write("\n".join(md))
        
    print(f"Created/Updated {MYTASK_MD_PATH} successfully!")

if __name__ == '__main__':
    main()
