import json

def parse_all_tool_calls(path):
    print(f"=== TOOL CALLS FOR TRANSCRIPT: {path} ===")
    steps = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            try:
                data = json.loads(line)
                steps.append(data)
            except Exception as e:
                pass
                
    for data in steps:
        step_idx = data.get('step_index')
        step_type = data.get('type')
        source = data.get('source')
        
        if step_type == 'USER_INPUT':
            print(f"\n[Step {step_idx}] USER prompt: {data.get('content')}")
        elif step_type == 'PLANNER_RESPONSE':
            tool_calls = data.get('tool_calls', [])
            if tool_calls:
                for tc in tool_calls:
                    name = tc.get('name')
                    args = tc.get('args', {})
                    if name == 'run_command':
                        print(f"[Step {step_idx}] Assistant called run_command: {args.get('CommandLine')} in {args.get('Cwd')}")
                    elif name == 'view_file':
                        print(f"[Step {step_idx}] Assistant called view_file: {args.get('AbsolutePath')}")
                    elif name == 'write_to_file':
                        print(f"[Step {step_idx}] Assistant called write_to_file: {args.get('TargetFile')}")
                    elif name == 'replace_file_content':
                        print(f"[Step {step_idx}] Assistant called replace_file_content: {args.get('TargetFile')}")
                    elif name == 'list_dir':
                        print(f"[Step {step_idx}] Assistant called list_dir: {args.get('DirectoryPath')}")
                    else:
                        print(f"[Step {step_idx}] Assistant called {name}: {json.dumps(args, ensure_ascii=False)}")
            
            # Print assistant text if any
            content = data.get('content', '')
            text = ""
            if isinstance(content, str):
                text = content
            elif isinstance(content, list):
                text = "\n".join([c.get('text', '') for c in content if isinstance(c, dict) and 'text' in c])
            if text.strip():
                print(f"[Step {step_idx}] Assistant text: {text.strip()}")
        elif step_type == 'TOOL_RESPONSE' or step_type == 'TOOL_EXECUTION_RESULT':
            pass # We can inspect specific ones if needed

if __name__ == '__main__':
    path = '/Users/chawarat.r/.gemini/antigravity/brain/007baeb1-5520-4018-a6c1-625ee90650bf/.system_generated/logs/transcript_full.jsonl'
    parse_all_tool_calls(path)
