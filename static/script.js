let currentUser = null;
let currentSessionId = null;

auth.onAuthStateChanged((user) => {
  if (!user) {
    window.location.href = "/login";
  } else {
    currentUser = user;
    document.getElementById('userEmailDisplay').textContent = user.email;
    initChat();
  }
});

function handleLogout() {
  auth.signOut().then(() => {
    window.location.href = "/login";
  });
}

document.getElementById('fileInput').addEventListener('change', function() {
  if (this.files[0]) {
    uploadFile(this.files[0]);
  }
});

async function getAuthHeaders() {
  const token = await currentUser.getIdToken();
  return { "Authorization": "Bearer " + token };
}

function addMessage(type, text) {
  const chatWindow = document.getElementById('chat-window');
  const msg = document.createElement('div');

  if (type === 'user') {
    msg.className = 'msg user';
  } else if (type === 'file') {
    msg.className = 'msg file';
    text = "📄 " + text;
  } else {
    msg.className = 'msg ai';
  }

  msg.textContent = text;
  chatWindow.appendChild(msg);
  chatWindow.scrollTop = chatWindow.scrollHeight;
}

async function initChat() {
  await loadSessions();
  const sessions = window._sessionsCache || [];

  if (sessions.length > 0) {
    await selectSession(sessions[0].session_id);
  } else {
    await startNewChat();
  }
}

async function loadSessions() {
  const headers = await getAuthHeaders();
  const response = await fetch('/sessions', { headers: headers });
  const result = await response.json();
  window._sessionsCache = result.sessions || [];
  renderSessionList();
}

function renderSessionList() {
  const list = document.getElementById('sessionList');
  list.innerHTML = '';

  (window._sessionsCache || []).forEach(s => {
    const item = document.createElement('div');
    item.className = 'session-item' + (s.session_id === currentSessionId ? ' active' : '');
    item.textContent = s.title;
    item.onclick = () => selectSession(s.session_id);
    list.appendChild(item);
  });
}

async function selectSession(sessionId) {
  currentSessionId = sessionId;
  renderSessionList();

  const headers = await getAuthHeaders();
  const response = await fetch('/history?session_id=' + sessionId, { headers: headers });
  const result = await response.json();

  const chatWindow = document.getElementById('chat-window');
  chatWindow.innerHTML = '';

  if (result.messages && result.messages.length > 0) {
    result.messages.forEach(m => addMessage(m.type, m.text));
  }
}

async function startNewChat() {
  const headers = await getAuthHeaders();
  const response = await fetch('/new_session', {
    method: 'POST',
    headers: headers
  });
  const result = await response.json();

  currentSessionId = result.session_id;
  document.getElementById('chat-window').innerHTML = '';

  await loadSessions();
}

async function uploadFile(file) {
  addMessage('file', file.name);

  const formData = new FormData();
  formData.append('file', file);
  formData.append('session_id', currentSessionId);

  const headers = await getAuthHeaders();

  const response = await fetch('/upload', {
    method: 'POST',
    headers: headers,
    body: formData
  });

  const result = await response.json();
  addMessage('ai', result.message);

  document.getElementById('fileInput').value = '';
}

async function askQuestion() {
  const questionInput = document.getElementById('questionInput');
  const question = questionInput.value.trim();
  if (!question) return;

  addMessage('user', question);
  questionInput.value = '';

  const headers = await getAuthHeaders();
  headers["Content-Type"] = "application/json";

  const response = await fetch('/ask', {
    method: 'POST',
    headers: headers,
    body: JSON.stringify({ question: question, session_id: currentSessionId })
  });

  const result = await response.json();
  addMessage('ai', result.answer);

  await loadSessions();
}