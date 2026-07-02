import re

with open('project_schedule.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace loadTasks
load_tasks_replacement = """
    function loadTasks() {
        const project = sessionStorage.getItem('ccms_project') || 'CCMS';
        if (typeof google === 'undefined') {
            fallbackLoad(project);
            return;
        }
        
        dataModeBadge.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Loading Data...';
        
        google.script.run
            .withSuccessHandler(function(serverTasks) {
                if (serverTasks) {
                    tasks = JSON.parse(serverTasks);
                    migrateTasksSchedule(tasks);
                    localStorage.setItem(project + '_tasks', JSON.stringify(tasks));
                    dataModeBadge.innerHTML = '<i class="fa-solid fa-cloud"></i> Google Drive (' + project + ')';
                    dataModeBadge.style.color = '#34d399';
                    dataModeBadge.style.borderColor = 'rgba(16, 185, 129, 0.2)';
                    dataModeBadge.style.backgroundColor = 'rgba(16, 185, 129, 0.1)';
                    init();
                } else {
                    fallbackLoad(project);
                }
            })
            .withFailureHandler(function(err) {
                console.error(err);
                fallbackLoad(project);
            })
            .getTasks(project);
    }
    
    function fallbackLoad(project) {
        const localTasks = localStorage.getItem(project + '_tasks');
        if (localTasks) {
            tasks = JSON.parse(localTasks);
            migrateTasksSchedule(tasks);
            dataModeBadge.innerHTML = '<i class="fa-solid fa-server"></i> localStorage (Local Edits)';
            dataModeBadge.style.color = '#38bdf8';
            dataModeBadge.style.borderColor = 'rgba(56, 189, 248, 0.2)';
            dataModeBadge.style.backgroundColor = 'rgba(56, 189, 248, 0.1)';
            init();
        } else if (typeof window.tasksFallback !== 'undefined') {
            tasks = window.tasksFallback;
            migrateTasksSchedule(tasks);
            localStorage.setItem(project + '_tasks', JSON.stringify(tasks));
            dataModeBadge.innerHTML = '<i class="fa-solid fa-file-code"></i> tasks.js (Offline Mode)';
            dataModeBadge.style.color = '#60a5fa';
            init();
        } else {
            dataModeBadge.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> Load Failed';
            dataModeBadge.style.color = '#f87171';
            alert('Error: Could not load task data from Google Drive or local cache!');
        }
    }
"""

save_data_replacement = """
    function saveData() {
        const project = sessionStorage.getItem('ccms_project') || 'CCMS';
        // Always save to LocalStorage first
        localStorage.setItem(project + '_tasks', JSON.stringify(tasks));
        
        if (typeof google === 'undefined') {
            dataModeBadge.innerHTML = '<i class="fa-solid fa-server"></i> Saved to browser cache only';
            dataModeBadge.style.color = '#ff9800';
            return false;
        }
        
        dataModeBadge.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Saving to Drive...';
        
        google.script.run
            .withSuccessHandler(function() {
                console.log('Successfully saved to Google Drive.');
                dataModeBadge.innerHTML = '<i class="fa-solid fa-cloud"></i> Saved to Google Drive';
                dataModeBadge.style.color = '#34d399';
                dataModeBadge.style.borderColor = 'rgba(16, 185, 129, 0.2)';
                dataModeBadge.style.backgroundColor = 'rgba(16, 185, 129, 0.1)';
            })
            .withFailureHandler(function(err) {
                console.error(err);
                dataModeBadge.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> Save Failed';
                dataModeBadge.style.color = '#f87171';
                dataModeBadge.style.borderColor = 'rgba(248, 113, 113, 0.2)';
                dataModeBadge.style.backgroundColor = 'rgba(248, 113, 113, 0.1)';
            })
            .saveTasks(JSON.stringify(tasks), project);
            
        return true;
    }
"""

# Regex replacement
content = re.sub(r'async function loadTasks\(\) \{.*?(?=async function saveData\(\) \{)', load_tasks_replacement, content, flags=re.DOTALL)
content = re.sub(r'async function saveData\(\) \{.*?(?=function saveFilters\(\) \{)', save_data_replacement, content, flags=re.DOTALL)

with open('project_schedule_gas.html', 'w', encoding='utf-8') as f:
    f.write(content)

