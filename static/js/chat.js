let ttlRemaining = 1800;
let timerInterval = null;

const chatContainer = document.getElementById('chatContainer');
const chatForm = document.getElementById('chatForm');
const userInput = document.getElementById('userInput');
const timerDisplay = document.getElementById('timerDisplay');
const exportBtn = document.getElementById('exportBtn');
const clearBtn = document.getElementById('clearBtn');

function startTimer() {
  if (timerInterval) clearInterval(timerInterval);
  timerInterval = setInterval(() => {
    if (ttlRemaining > 0) {
      ttlRemaining--;
      const mins = String(Math.floor(ttlRemaining / 60)).padStart(2, '0');
      const secs = String(ttlRemaining % 60).padStart(2, '0');
      timerDisplay.textContent = `${mins}:${secs}`;
    } else {
      timerDisplay.textContent = "EXPIRED";
    }
  }, 1000);
}

function appendMessage(role, text, metadata = null) {
  const wrapper = document.createElement('div');
  wrapper.className = `flex flex-col ${role === 'user' ? 'items-end' : 'items-start'}`;

  const bubble = document.createElement('div');
  bubble.className = `max-w-[80%] rounded-2xl p-4 text-sm ${
    role === 'user'
      ? 'bg-indigo-600 text-white'
      : 'bg-slate-900 border border-slate-800 text-slate-200'
  }`;
  bubble.textContent = text;
  wrapper.appendChild(bubble);

  if (metadata && role === 'user') {
    const metaTag = document.createElement('div');
    metaTag.className = "flex gap-2 text-[11px] mt-1 text-slate-400";
    metaTag.innerHTML = `
      <span>Intent: <strong class="text-indigo-400">${metadata.intent}</strong></span>
      <span>Confidence: <strong>${Math.round(metadata.confidence * 100)}%</strong></span>
      ${metadata.bypass ? '<span class="text-amber-400">(Direct LLM Fallback)</span>' : ''}
    `;
    wrapper.appendChild(metaTag);
  }

  chatContainer.appendChild(wrapper);
  chatContainer.scrollTop = chatContainer.scrollHeight;
}

chatForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const text = userInput.value.trim();
  if (!text) return;

  userInput.value = '';
  appendMessage('user', text);

  try {
    const res = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text })
    });
    const data = await res.json();

    if (data.remaining_ttl_seconds) {
      ttlRemaining = data.remaining_ttl_seconds;
    }

    appendMessage('assistant', data.response);

    // Update user message with intent details
    const lastUserMeta = chatContainer.querySelectorAll('.items-end');
    if (lastUserMeta.length > 0) {
      const target = lastUserMeta[lastUserMeta.length - 1];
      if (!target.querySelector('.text-\[11px\]')) {
        const metaTag = document.createElement('div');
        metaTag.className = "flex gap-2 text-[11px] mt-1 text-slate-400";
        metaTag.innerHTML = `
          <span>Intent: <strong class="text-indigo-400">${data.intent}</strong></span>
          <span>Confidence: <strong>${Math.round(data.confidence * 100)}%</strong></span>
          ${data.bypass ? '<span class="text-amber-400">(Fallback)</span>' : ''}
        `;
        target.appendChild(metaTag);
      }
    }
  } catch (err) {
    appendMessage('assistant', 'Error: Unable to fetch response from server.');
  }
});

exportBtn.addEventListener('click', async () => {
  const res = await fetch('/history');
  const data = await res.json();
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `chat-session-${Date.now()}.json`;
  a.click();
});

clearBtn.addEventListener('click', async () => {
  if (confirm("Reset conversation memory in Redis?")) {
    await fetch('/session', { method: 'DELETE' });
    chatContainer.innerHTML = '';
    appendMessage('assistant', 'Conversation memory has been reset in Redis.');
    ttlRemaining = 1800;
  }
});

startTimer();
