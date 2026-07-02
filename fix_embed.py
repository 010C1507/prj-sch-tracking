import json

with open('tasks.json', 'r', encoding='utf-8') as f:
    tasks_data = f.read()

escaped_data = tasks_data.replace('\\', '\\\\').replace('`', '\\`').replace('$', '\\$')

code_gs = """const DATA_FILE_NAME = 'ccms_tasks.json';

const INITIAL_DATA = `""" + escaped_data + """`;

function doGet(e) {
  return HtmlService.createHtmlOutputFromFile('Index')
      .setTitle('CCMS Project Schedule Tracking Portal')
      .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL)
      .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

/**
 * Fetches the tasks JSON string from Google Drive.
 */
function getTasks() {
  const files = DriveApp.getFilesByName(DATA_FILE_NAME);
  if (files.hasNext()) {
    const file = files.next();
    // FORCE OVERWRITE FOR THIS DEPLOYMENT
    file.setContent(INITIAL_DATA);
    return INITIAL_DATA;
  } else {
    DriveApp.createFile(DATA_FILE_NAME, INITIAL_DATA, MimeType.PLAIN_TEXT);
    return INITIAL_DATA;
  }
}

/**
 * Saves the tasks JSON string to Google Drive.
 */
function saveTasks(jsonString) {
  const files = DriveApp.getFilesByName(DATA_FILE_NAME);
  if (files.hasNext()) {
    const file = files.next();
    file.setContent(jsonString);
  } else {
    DriveApp.createFile(DATA_FILE_NAME, jsonString, MimeType.PLAIN_TEXT);
  }
  return true;
}

/**
 * Sends a notification message to LINE via LINE Messaging API (Bot Push Message).
 */
function sendLineNotification(message) {
  const token = PropertiesService.getScriptProperties().getProperty('LINE_CHANNEL_ACCESS_TOKEN');
  const targetId = PropertiesService.getScriptProperties().getProperty('LINE_TARGET_ID');
  
  if (!token || !targetId) {
    throw new Error('LINE_CHANNEL_ACCESS_TOKEN or LINE_TARGET_ID is not set in Script Properties!');
  }
  
  const options = {
    'method': 'post',
    'headers': {
      'Content-Type': 'application/json',
      'Authorization': 'Bearer ' + token
    },
    'payload': JSON.stringify({
      'to': targetId,
      'messages': [
        {
          'type': 'text',
          'text': message
        }
      ]
    }),
    'muteHttpExceptions': true
  };
  
  const response = UrlFetchApp.fetch('https://api.line.me/v2/bot/message/push', options);
  const responseCode = response.getResponseCode();
  const responseText = response.getContentText();
  
  if (responseCode !== 200) {
    throw new Error('LINE Messaging API returned error code ' + responseCode + ': ' + responseText);
  }
  
  return true;
}

/**
 * Automatically fetches tasks and sends the daily summary to LINE (for CCMS).
 * This can be bound to a daily trigger.
 */
function sendDailyLineSummary() {
  sendDailyLineSummaryForProject('CCMS');
}

/**
 * Automatically fetches tasks and sends the daily summary to LINE (for PCB).
 * This can be bound to a daily trigger.
 */
function sendDailyLineSummaryPCB() {
  sendDailyLineSummaryForProject('PCB');
}

/**
 * Generalized daily notification helper for a specific project.
 */
function sendDailyLineSummaryForProject(project) {
  project = project || 'CCMS';
  const jsonString = getTasks(project);
  if (!jsonString) {
    console.warn('No task data found on Google Drive for project ' + project);
    return;
  }
  
  const tasks = JSON.parse(jsonString);
  
  // Calculate current week index (0 to 47)
  const now = new Date();
  const month = now.getMonth();
  const date = now.getDate();
  
  let weekIdx = 0;
  if (date >= 1 && date <= 7) weekIdx = 0;
  else if (date >= 8 && date <= 14) weekIdx = 1;
  else if (date >= 15 && date <= 21) weekIdx = 2;
  else weekIdx = 3;
  
  const currentWeekIdx = (month * 4) + weekIdx;
  
  // Filter pending tasks due this week
  const pendingTasks = tasks.filter(function(t) {
    const status = (t.status || '').toLowerCase();
    const isPending = status !== 'done' && status !== 'cancel' && status !== 'reject' && status !== '';
    const taskYear = parseInt(t.year) || now.getFullYear();
    const isCurrentYear = taskYear === now.getFullYear();
    const currentYearStr = String(now.getFullYear());
    const yearSchedule = t.schedule && t.schedule[currentYearStr];
    const isDueThisWeek = yearSchedule && yearSchedule[currentWeekIdx] && String(yearSchedule[currentWeekIdx]).trim() !== '';
    return isPending && isCurrentYear && isDueThisWeek;
  });
  
  // Group by assignee
  const groups = {};
  pendingTasks.forEach(function(t) {
    const assignee = (t.assignee || '').trim() || 'Unassigned';
    if (!groups[assignee]) {
      groups[assignee] = [];
    }
    groups[assignee].push(t);
  });
  
  // Format message
  let body = '';
  const assignees = Object.keys(groups).sort();
  
  if (assignees.length === 0) {
    body = '🎉 ไม่มีงานรอดำเนินการในสัปดาห์นี้!';
  } else {
    assignees.forEach(function(assignee) {
      const list = groups[assignee];
      body += '\\n👤 ' + assignee + ' (' + list.length + ' งาน):\\n';
      list.forEach(function(t) {
        let statusLabel = t.status || 'Active';
        const lower = statusLabel.toLowerCase();
        if (lower === 'dev') statusLabel = 'Dev';
        else if (lower === 'test') statusLabel = 'Test';
        else if (lower === 'ra') statusLabel = 'RA';
        else if (lower === 'uat-signoff') statusLabel = 'UAT-SignOff';
        else if (lower === 'wait') statusLabel = 'Wait';
        
        body += ' • [' + statusLabel + '] ' + t.prj.split('\\n')[0] + '\\n';
      });
    });
  }

  // Calculate upcoming deployment schedules from numeric column values
  const upcomingDeploys = [];
  const today = new Date();
  today.setHours(0, 0, 0, 0);

  tasks.forEach(function(t) {
    const status = (t.status || '').toLowerCase();
    const isPending = status !== 'done' && status !== 'cancel' && status !== 'reject' && status !== '';
    if (!isPending) return;

    const taskYear = parseInt(t.year) || now.getFullYear();
    const yearSchedule = t.schedule && t.schedule[String(taskYear)];
    if (!yearSchedule) return;

    for (let idx = 0; idx < 48; idx++) {
      const val = yearSchedule[idx];
      if (val && String(val).trim() !== '' && !isNaN(val)) {
        const day = parseInt(val);
        const month = Math.floor(idx / 4);
        const deployDate = new Date(taskYear, month, day);
        deployDate.setHours(0, 0, 0, 0);

        if (deployDate >= today) {
          upcomingDeploys.push({
            prj: t.prj.split('\\n')[0],
            date: deployDate,
            assignee: (t.assignee || '').trim() || 'Unassigned'
          });
        }
      }
    }
  });

  upcomingDeploys.sort(function(a, b) {
    return a.date - b.date;
  });

  let nextDeployBody = '';
  if (upcomingDeploys.length === 0) {
    nextDeployBody = ' • ไม่มีกำหนดการ Deploy ในอนาคต';
  } else {
    nextDeployBody = upcomingDeploys.map(function(d) {
      const dd = String(d.date.getDate()).padStart(2, '0');
      const mm = String(d.date.getMonth() + 1).padStart(2, '0');
      const yyyy = d.date.getFullYear();
      return ' • [' + dd + '/' + mm + '/' + yyyy + '] ' + d.prj + ' (' + d.assignee + ')';
    }).join('\\n');
  }
  
  const timestamp = now.toLocaleString('th-TH', { timeZone: 'Asia/Bangkok' });
  const message = '📅 Daily ' + project + ' Task Notice 📅\\n----------------------------------\\nสรุปงานรอดำเนินการแยกตามผู้รับผิดชอบ:\\n' + body + '\\n----------------------------------\\nNext Deploy:\\n' + nextDeployBody + '\\n----------------------------------\\nSent on: ' + timestamp;
  
  sendLineNotification(message);
}

/**
 * Programmatic helper to setup a daily 8:00 AM - 9:00 AM trigger.
 * Run this function once from the Apps Script editor to automate notifications.
 */
function setupDailyTrigger() {
  // Delete existing triggers for sendDailyLineSummary to avoid duplicate notifications
  const triggers = ScriptApp.getProjectTriggers();
  for (var i = 0; i < triggers.length; i++) {
    if (triggers[i].getHandlerFunction() === 'sendDailyLineSummary') {
      ScriptApp.deleteTrigger(triggers[i]);
    }
  }
  
  // Create a new daily trigger (runs between 8:00 AM and 9:00 AM Bangkok time)
  ScriptApp.newTrigger('sendDailyLineSummary')
           .timeBased()
           .everyDays(1)
           .atHour(8)
           .inTimezone('Asia/Bangkok')
           .create();
           
  console.log('Daily trigger for sendDailyLineSummary successfully set up for 8:00 AM - 9:00 AM daily.');
}
"""

with open('gas-project/Code.gs', 'w', encoding='utf-8') as f:
    f.write(code_gs)

