const messagePanel = document.getElementById('messagePanel');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const alertList = document.getElementById('alertList');
const alertBadge = document.getElementById('alertBadge');
const evidenceContent = document.getElementById('evidenceContent');
const profileApply = document.getElementById('profileApply');
const newSessionBtn = document.getElementById('newSession');
const toggleEvidence = document.getElementById('toggleEvidence');

const sessionId = `session-${Date.now()}`;
let patientProfile = {
  age_years: 6,
  down_syndrome_type: 'Trisomy 21',
  development_stage: 'Early childhood',
  thyroid_status: '2024-03-01',
};

function renderMessage(role, content, extra = {}) {
  const message = document.createElement('div');
  message.className = `message ${role}`;
  if (extra.case === 'case_3') message.classList.add('warning');
  if (extra.case === 'case_4') message.classList.add('specialist');

  const text = document.createElement('div');
  text.textContent = content;
  message.appendChild(text);

  if (extra.sources && extra.sources.length) {
    const meta = document.createElement('div');
    meta.className = 'meta';
    meta.textContent = `Sources: ${extra.sources.map(s => `${s.title} (${s.year})`).join(', ')}`;
    message.appendChild(meta);
    text.onclick = () => renderEvidence(extra.sources, content);
  }

  messagePanel.appendChild(message);
  messagePanel.scrollTop = messagePanel.scrollHeight;
}

function renderEvidence(sources, answerText) {
  evidenceContent.innerHTML = '';
  if (!sources || !sources.length) {
    evidenceContent.classList.add('empty');
    evidenceContent.innerHTML = '<p>No sources were returned for this response.</p>';
    return;
  }

  evidenceContent.classList.remove('empty');
  sources.forEach((source) => {
    const card = document.createElement('div');
    card.className = 'citation-card';
    card.innerHTML = `
      <h4>${source.title || 'Guideline'} • ${source.year || 'n/a'}</h4>
      <p><strong>Page:</strong> ${source.page || 'section reference'}</p>
      <p><strong>Confidence:</strong> ${source.confidence || 'low'}</p>
    `;
    evidenceContent.appendChild(card);
  });

  const answerCard = document.createElement('div');
  answerCard.className = 'citation-card';
  answerCard.innerHTML = `<h4>Answer summary</h4><p>${answerText}</p>`;
  evidenceContent.appendChild(answerCard);
}

async function fetchAlerts() {
  const response = await fetch('/agent/api/alerts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ profile: patientProfile, milestone_data: {} }),
  });
  const data = await response.json();

  alertList.innerHTML = '';
  alertBadge.textContent = String(data.count || 0);
  alertBadge.className = `badge ${(data.count > 0 ? 'warning' : 'neutral')}`;

  if (!data.alerts || !data.alerts.length) {
    alertList.innerHTML = '<div class="alert-item"><strong>No active alerts.</strong><div>Current profile is within the routine follow-up cadence.</div></div>';
    return;
  }

  data.alerts.forEach((alert) => {
    const item = document.createElement('div');
    item.className = `alert-item ${alert.severity === 'urgent' ? 'urgent' : ''}`;
    item.innerHTML = `
      <div class="alert-header">
        <strong>${alert.title}</strong>
        <span class="badge ${alert.severity === 'urgent' ? 'danger' : 'warning'}">${alert.severity}</span>
      </div>
      <div>${alert.message}</div>
    `;
    alertList.appendChild(item);
  });
}

async function sendMessage() {
  const message = messageInput.value.trim();
  if (!message || sendBtn.disabled) return;

  renderMessage('user', message);
  messageInput.value = '';
  sendBtn.disabled = true;
  sendBtn.textContent = 'Sending...';

  try {
    const response = await fetch('/agent/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message,
        session_id: sessionId,
        patient_profile: patientProfile,
        k: 5,
      }),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || `Request failed (${response.status})`);
    }

    const result = data.result || {};
    if (result.answer) {
      renderMessage('assistant', result.answer, {
        case: data.case,
        sources: result.sources || [],
      });
    } else if (result.alert) {
      renderMessage('assistant', result.alert.answer, { case: 'case_3', sources: result.alert.sources || [] });
    } else {
      renderMessage('assistant', JSON.stringify(result, null, 2), { case: data.case });
    }

    await fetchAlerts();
  } catch (error) {
    renderMessage('assistant', `I couldn't send that query. ${error.message}`);
  } finally {
    sendBtn.disabled = false;
    sendBtn.textContent = 'Send';
    messageInput.focus();
  }
}

profileApply.addEventListener('click', () => {
  patientProfile = {
    age_years: Number(document.getElementById('ageYears').value || 0),
    down_syndrome_type: document.getElementById('dsType').value,
    development_stage: document.getElementById('developmentStage').value,
    thyroid_status: document.getElementById('thyroidStatus').value,
  };
  fetchAlerts();
});

newSessionBtn.addEventListener('click', () => {
  messagePanel.innerHTML = '';
  renderMessage('assistant', 'New session started. Ask about a screening question, a developmental plan, or a specialist referral.');
  fetchAlerts();
});

toggleEvidence.addEventListener('click', () => {
  const collapsed = evidenceContent.style.display === 'none';
  evidenceContent.style.display = collapsed ? 'block' : 'none';
  toggleEvidence.textContent = collapsed ? 'Collapse' : 'Expand';
});

sendBtn.addEventListener('click', sendMessage);
messageInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    sendMessage();
  }
});

fetchAlerts();
renderMessage('assistant', 'Welcome. I can answer health questions, recommend development-focused activities, flag overdue screenings, or suggest specialist referrals based on the patient profile.');
