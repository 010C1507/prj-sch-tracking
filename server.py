import http.server
import json
import os
import sys

PORT = 8000

# Paths configuration
OBSIDIAN_ASSISTANT_DIR = "/Users/chawarat.r/Documents/Obsidian Vault/Note/Assistant"
DASHBOARD_MD_PATH = os.path.join(OBSIDIAN_ASSISTANT_DIR, "Dashboard.md")
TASKS_MD_PATH = os.path.join(OBSIDIAN_ASSISTANT_DIR, "Tasks.md")
SCHEDULE_MD_PATH = os.path.join(OBSIDIAN_ASSISTANT_DIR, "Schedule.md")
INBOX_MD_PATH = os.path.join(OBSIDIAN_ASSISTANT_DIR, "Inbox.md")

# Helper functions to read files
def read_file_content(path):
    if not os.path.exists(path):
        return ""
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

# Parsing functions
def parse_dashboard_md():
    if not os.path.exists(DASHBOARD_MD_PATH):
        return {"today_events": [], "upcoming_events": [], "high_priority_tasks": []}
    
    content = read_file_content(DASHBOARD_MD_PATH)
    sections = {"today_events": [], "upcoming_events": [], "high_priority_tasks": []}
    
    current_section = None
    lines = content.split('\n')
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
            
        if stripped.startswith('### 🔔 นัดหมายวันนี้'):
            current_section = 'today_events'
            continue
        elif stripped.startswith('### 📅 นัดหมายที่กำลังจะมาถึง') or stripped.startswith('### 📅 นัดหมายที่กำลังจะมา'):
            current_section = 'upcoming_events'
            continue
        elif stripped.startswith('### 📝 งานที่ต้องทำด่วน'):
            current_section = 'high_priority_tasks'
            continue
        elif stripped.startswith('##') or stripped.startswith('---'):
            current_section = None
            continue
            
        if current_section:
            if current_section == 'high_priority_tasks':
                if stripped.startswith('- [ ]') or stripped.startswith('- [x]'):
                    completed = stripped.startswith('- [x]')
                    task_text = stripped[5:].strip()
                    sections[current_section].append({"text": task_text, "completed": completed})
            else:
                if stripped.startswith('- '):
                    event_text = stripped[2:].strip()
                    sections[current_section].append(event_text)
                    
    return sections

def parse_tasks_md():
    if not os.path.exists(TASKS_MD_PATH):
        return {"todo": [], "in_progress": [], "completed": []}
        
    content = read_file_content(TASKS_MD_PATH)
    sections = {"todo": [], "in_progress": [], "completed": []}
    current_section = None
    lines = content.split('\n')
    
    current_task = None
    for line in lines:
        stripped = line.strip()
        if not stripped and not line.startswith('  ') and not line.startswith('\t'):
            continue
            
        if '🔴 งานที่ต้องทำ' in line or 'To Do' in line:
            current_section = 'todo'
            current_task = None
            continue
        elif '🟡 กำลังดำเนินการ' in line or 'In Progress' in line:
            current_section = 'in_progress'
            current_task = None
            continue
        elif '🟢 เสร็จสิ้นแล้ว' in line or 'Completed' in line:
            current_section = 'completed'
            current_task = None
            continue
        elif line.startswith('##') or line.startswith('---'):
            current_section = None
            current_task = None
            continue
            
        if current_section:
            if stripped.startswith('- [ ]') or stripped.startswith('- [x]'):
                completed = stripped.startswith('- [x]')
                task_text = stripped[5:].strip()
                current_task = {"text": task_text, "completed": completed, "subnotes": []}
                sections[current_section].append(current_task)
            elif (line.startswith('  ') or line.startswith('\t')) and current_task:
                if stripped:
                    current_task["subnotes"].append(line)
            elif stripped:
                current_task = None
                
    return sections

def parse_schedule_md():
    if not os.path.exists(SCHEDULE_MD_PATH):
        return {"upcoming": [], "past": []}
        
    content = read_file_content(SCHEDULE_MD_PATH)
    sections = {"upcoming": [], "past": []}
    current_section = None
    lines = content.split('\n')
    
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
            
        if '🚀 นัดหมายที่จะมาถึง' in line or 'Upcoming' in line:
            current_section = 'upcoming'
            continue
        elif '📁 ประวัตินัดหมายที่ผ่านมา' in line or 'Past' in line:
            current_section = 'past'
            continue
        elif line.startswith('##') or line.startswith('---'):
            current_section = None
            continue
            
        if current_section:
            if stripped.startswith('|'):
                if ':---' in stripped or '---:' in stripped:
                    continue
                parts = [p.strip() for p in stripped.split('|')[1:-1]]
                if len(parts) >= 6:
                    if parts[0] == 'วันที่' or parts[2] == 'หัวข้อนัดหมาย / กิจกรรม':
                        continue
                    event = {
                        "date": parts[0],
                        "time": parts[1],
                        "title": parts[2],
                        "location": parts[3],
                        "status": parts[4],
                        "remarks": parts[5]
                    }
                    sections[current_section].append(event)
                    
    return sections

def parse_inbox_md():
    if not os.path.exists(INBOX_MD_PATH):
        return ""
    content = read_file_content(INBOX_MD_PATH)
    header = "## ✍️ พิมพ์บันทึกของคุณด้านล่างนี้:"
    idx = content.find(header)
    if idx != -1:
        return content[idx + len(header):].strip()
    return ""

# Modification functions
def toggle_and_move_task(task_text, completed):
    # 1. Update Dashboard.md
    if os.path.exists(DASHBOARD_MD_PATH):
        with open(DASHBOARD_MD_PATH, 'r', encoding='utf-8') as f:
            content = f.read()
        
        old_cb = "- [ ]" if completed else "- [x]"
        new_cb = "- [x]" if completed else "- [ ]"
        
        content = content.replace(f"{old_cb} {task_text}", f"{new_cb} {task_text}")
        
        with open(DASHBOARD_MD_PATH, 'w', encoding='utf-8') as f:
            f.write(content)
            
    # 2. Update Tasks.md
    if os.path.exists(TASKS_MD_PATH):
        with open(TASKS_MD_PATH, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        target_task_line_idx = -1
        for idx, line in enumerate(lines):
            stripped = line.strip()
            if (stripped.startswith("- [ ]") or stripped.startswith("- [x]")) and task_text in line:
                target_task_line_idx = idx
                break
                
        if target_task_line_idx != -1:
            task_lines = [lines[target_task_line_idx]]
            lines_to_delete = {target_task_line_idx}
            
            next_idx = target_task_line_idx + 1
            while next_idx < len(lines):
                next_line = lines[next_idx]
                if next_line.startswith('  ') or next_line.startswith('\t') or not next_line.strip():
                    if next_line.strip():
                        task_lines.append(next_line)
                        lines_to_delete.add(next_idx)
                    next_idx += 1
                else:
                    break
                    
            first_line = task_lines[0]
            if completed:
                first_line = first_line.replace("- [ ]", "- [x]", 1)
            else:
                first_line = first_line.replace("- [x]", "- [ ]", 1)
            task_lines[0] = first_line
            
            new_lines = [line for idx, line in enumerate(lines) if idx not in lines_to_delete]
            
            target_header = "## 🟢 เสร็จสิ้นแล้ว" if completed else "## 🔴 งานที่ต้องทำ"
            header_idx = -1
            for idx, line in enumerate(new_lines):
                if target_header in line:
                    header_idx = idx
                    break
                    
            if header_idx != -1:
                insert_pos = header_idx + 1
                for item in reversed(task_lines):
                    new_lines.insert(insert_pos, item)
                    
            with open(TASKS_MD_PATH, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)

def add_new_task(task_text, high_priority=False):
    if os.path.exists(TASKS_MD_PATH):
        with open(TASKS_MD_PATH, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        header_idx = -1
        for idx, line in enumerate(lines):
            if "## 🔴 งานที่ต้องทำ" in line or "To Do" in line:
                header_idx = idx
                break
                
        if header_idx != -1:
            lines.insert(header_idx + 1, f"- [ ] {task_text}\n")
            with open(TASKS_MD_PATH, 'w', encoding='utf-8') as f:
                f.writelines(lines)
                
    if high_priority and os.path.exists(DASHBOARD_MD_PATH):
        with open(DASHBOARD_MD_PATH, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        header_idx = -1
        for idx, line in enumerate(lines):
            if "### 📝 งานที่ต้องทำด่วน" in line or "High Priority Tasks" in line:
                header_idx = idx
                break
                
        if header_idx != -1:
            lines.insert(header_idx + 1, f"- [ ] {task_text}\n")
            with open(DASHBOARD_MD_PATH, 'w', encoding='utf-8') as f:
                f.writelines(lines)

def add_new_event(date, time, title, location, status, remarks, today=False, upcoming=False):
    if os.path.exists(SCHEDULE_MD_PATH):
        with open(SCHEDULE_MD_PATH, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        header_idx = -1
        for idx, line in enumerate(lines):
            if "## 🚀 นัดหมายที่จะมาถึง" in line or "Upcoming Appointments" in line:
                header_idx = idx
                break
                
        if header_idx != -1:
            insert_pos = header_idx + 1
            for i in range(header_idx + 1, len(lines)):
                if lines[i].strip().startswith('|'):
                    if i + 1 < len(lines) and ':---' in lines[i+1]:
                        insert_pos = i + 2
                        break
                        
            time_str = time if time else "-"
            loc_str = location if location else "-"
            rem_str = remarks if remarks else "-"
            row_str = f"| {date} | {time_str} | {title} | {loc_str} | {status} | {rem_str} |\n"
            
            lines.insert(insert_pos, row_str)
            with open(SCHEDULE_MD_PATH, 'w', encoding='utf-8') as f:
                f.writelines(lines)
                
    if os.path.exists(DASHBOARD_MD_PATH) and (today or upcoming):
        with open(DASHBOARD_MD_PATH, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        target_header = "### 🔔 นัดหมายวันนี้" if today else "### 📅 นัดหมายที่กำลังจะมาถึง"
        header_idx = -1
        for idx, line in enumerate(lines):
            if target_header in line:
                header_idx = idx
                break
                
        if header_idx != -1:
            if today:
                bullet_str = f"- **{time if time else 'รอยืนยันเวลา'}:** {title}"
                if remarks:
                    bullet_str += f" ({remarks})"
            else:
                bullet_str = f"- **{date if date else 'รอยืนยันวัน/เวลา'}:** {title}"
                if remarks:
                    bullet_str += f" ({remarks})"
            bullet_str += "\n"
            
            lines.insert(header_idx + 1, bullet_str)
            with open(DASHBOARD_MD_PATH, 'w', encoding='utf-8') as f:
                f.writelines(lines)

def save_inbox_content(inbox_content):
    if not os.path.exists(INBOX_MD_PATH):
        return
        
    with open(INBOX_MD_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
        
    header = "## ✍️ พิมพ์บันทึกของคุณด้านล่างนี้:"
    idx = content.find(header)
    if idx != -1:
        base_content = content[:idx + len(header)]
        clean_content = inbox_content.strip()
        if not clean_content:
            clean_content = "- *ไม่มีบันทึกใหม่*"
            
        new_content = f"{base_content}\n{clean_content}\n"
        with open(INBOX_MD_PATH, 'w', encoding='utf-8') as f:
            f.write(new_content)

class CustomHandler(http.server.SimpleHTTPRequestHandler):
    def send_json_response(self, data):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def do_GET(self):
        if self.path == '/api/assistant/data':
            try:
                data = {
                    "dashboard": {
                        "parsed": parse_dashboard_md(),
                        "raw": read_file_content(DASHBOARD_MD_PATH)
                    },
                    "tasks": {
                        "parsed": parse_tasks_md(),
                        "raw": read_file_content(TASKS_MD_PATH)
                    },
                    "schedule": {
                        "parsed": parse_schedule_md(),
                        "raw": read_file_content(SCHEDULE_MD_PATH)
                    },
                    "inbox": {
                        "parsed": parse_inbox_md(),
                        "raw": read_file_content(INBOX_MD_PATH)
                    }
                }
                self.send_json_response(data)
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
        else:
            super().do_GET()
            
    def do_POST(self):
        from urllib.parse import urlparse, parse_qs
        parsed_url = urlparse(self.path)
        if parsed_url.path == '/api/save':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode('utf-8'))
                query = parse_qs(parsed_url.query)
                project = query.get('project', ['CCMS'])[0]
                
                filename = 'pcb_tasks.json' if project == 'PCB' else 'tasks.json'
                tasks_json_path = os.path.join(os.getcwd(), filename)
                with open(tasks_json_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                
                if project == 'CCMS':
                    tasks_js_path = os.path.join(os.getcwd(), 'tasks.js')
                    with open(tasks_js_path, 'w', encoding='utf-8') as f:
                        f.write(f"// Fallback tasks data for opening project_schedule.html directly without a local server\nwindow.tasksFallback = {json.dumps(data, ensure_ascii=False, indent=2)};\n")
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success", "message": "Saved successfully!"}).encode('utf-8'))
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
                
        elif self.path in ['/api/assistant/save_inbox', '/api/assistant/toggle_task', '/api/assistant/add_task', '/api/assistant/add_event']:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode('utf-8'))
                
                if self.path == '/api/assistant/save_inbox':
                    inbox_content = data.get('inbox_content', '')
                    save_inbox_content(inbox_content)
                    self.send_json_response({"status": "success", "message": "Inbox saved successfully!"})
                    
                elif self.path == '/api/assistant/toggle_task':
                    task_text = data.get('task_text', '')
                    completed = data.get('completed', False)
                    toggle_and_move_task(task_text, completed)
                    self.send_json_response({"status": "success", "message": "Task toggled!"})
                    
                elif self.path == '/api/assistant/add_task':
                    task_text = data.get('task_text', '')
                    high_priority = data.get('high_priority', False)
                    add_new_task(task_text, high_priority)
                    self.send_json_response({"status": "success", "message": "Task added!"})
                    
                elif self.path == '/api/assistant/add_event':
                    date = data.get('date', '')
                    time = data.get('time', '')
                    title = data.get('title', '')
                    location = data.get('location', '')
                    status = data.get('status', '⏳ รอดำเนินการ')
                    remarks = data.get('remarks', '')
                    today = data.get('today', False)
                    upcoming = data.get('upcoming', False)
                    
                    add_new_event(date, time, title, location, status, remarks, today, upcoming)
                    self.send_json_response({"status": "success", "message": "Event added!"})
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
        else:
            super().do_POST()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS, GET')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def log_message(self, format, *args):
        sys.stdout.write(f"[Server] {format % args}\n")

# Move to the script directory to serve its files correctly
script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

print(f"============================================================")
print(f" CCMS Operations & Schedule Server is starting...")
print(f" URL: http://localhost:{PORT}/html/index.html")
print(f" Press Ctrl+C to stop the server.")
print(f"============================================================")

try:
    server_address = ('', PORT)
    httpd = http.server.HTTPServer(server_address, CustomHandler)
    httpd.serve_forever()
except KeyboardInterrupt:
    print("\nServer stopped. Goodbye!")
    sys.exit(0)
