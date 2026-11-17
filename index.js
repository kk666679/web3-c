const chatEl = document.getElementById('chat-messages');
const welcome = document.getElementById('welcome');
const input = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');
const clearBtn = document.getElementById('clear-btn');
const exportBtn = document.getElementById('export-btn');

const history = [];

const ASSISTANT_ICON = '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2a8 8 0 0 0-8 8c0 3.5 2 6.5 5 8l3 2 3-2c3-1.5 5-4.5 5-8a8 8 0 0 0-8-8z"/><path d="M12 8v4"/><path d="M12 16h.01"/></svg>';
const USER_ICON = '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>';

const escapeHtml = (value) => value.replace(/[&<>"']/g, (char) => ({
  '&': '&',
  '<': '<',
  '>': '>',
  '"': '"',
  "'": "\&apos;",
}[char]));

marked.setOptions({
  breaks: true,
  gfm: true,
  highlight(code, lang) {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return hljs.highlight(code, { language: lang }).value;
      } catch (error) {
        // Ignore highlighting errors and fall back to escaped code.
      }
    }
    return escapeHtml(code);
  }
});

const sanitizeHtml = (dirty) => {
  if (typeof DOMPurify !== 'undefined') {
    return DOMPurify.sanitize(dirty, {
      ALLOWED_TAGS: ['p', 'br', 'strong', 'em', 'code', 'pre', 'ul', 'ol', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'blockquote', 'a', 'span', 'div'],
      ALLOWED_ATTR: ['href', 'class', 'target', 'rel'],
      ADD_TAGS: [],
      ADD_ATTR: []
    });
  }
  return dirty;
};

function scrollToBottom() {
  chatEl.scrollTop = chatEl.scrollHeight;
}

function ensureWelcomeHidden() {
  if (welcome) {
    welcome.style.display = 'none';
  }
}

function renderMarkdown(text) {
  const html = marked.parse(text || '');
  return sanitizeHtml(html);
}

function createMessage(role, content) {
  const wrapper = document.createElement('div');
  wrapper.className = `max-w-3xl animate-fade-in-up ${role === 'user' ? 'ml-auto' : ''}`;

  const bubble = document.createElement('div');
  bubble.className = `chat-bubble-glass ${role === 'user' ? 'user' : ''}`;

  const header = document.createElement('div');
  header.className = 'flex items-center gap-2 text-sm text-gray-400';
  header.innerHTML = `
    <span class="inline-flex items-center justify-center">${role === 'user' ? USER_ICON : ASSISTANT_ICON}</span>
    <span class="font-medium text-white">${role === 'user' ? 'You' : 'Assistant'}</span>
    <span class="text-xs">just now</span>
  `;

  const body = document.createElement('div');
  body.className = 'markdown mt-2';
  body.innerHTML = renderMarkdown(content);

  bubble.appendChild(header);
  bubble.appendChild(body);
  wrapper.appendChild(bubble);
  chatEl.appendChild(wrapper);
  scrollToBottom();

  return { wrapper, bubble, body };
}

function createAssistantPlaceholder() {
  const placeholder = createMessage('assistant', 'Thinking...');
  placeholder.body.classList.add('streaming');
  placeholder.body.innerHTML = '<p>Thinking...</p>';
  return placeholder;
}

function appendAssistantDelta(el, delta) {
  const currentText = el.dataset.content || '';
  const nextText = currentText + delta;
  el.dataset.content = nextText;
  el.innerHTML = renderMarkdown(nextText);
  el.classList.add('streaming');
  scrollToBottom();
}

async function sendRequest(prompt) {
  const trimmed = prompt.trim();
  if (!trimmed) {
    return;
  }

  ensureWelcomeHidden();
  history.push({ role: 'user', content: trimmed });
  createMessage('user', trimmed);

  const assistantPlaceholder = createAssistantPlaceholder();
  const currentAssistantBody = assistantPlaceholder.body;
  let finalText = '';

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ messages: history })
    });

    if (!response.ok || !response.body) {
      throw new Error(`Request failed with status ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { value, done } = await reader.read();
      if (done) {
        break;
      }

      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split('\n\n');
      buffer = parts.pop() || '';

      for (const chunk of parts) {
        const raw = chunk.trim();
        if (!raw.startsWith('data:')) {
          continue;
        }

        const payload = raw.replace(/^data:\s*/, '').trim();
        if (!payload || payload === '[DONE]') {
          continue;
        }

        try {
          const parsed = JSON.parse(payload);
          if (parsed.error) {
            throw new Error(parsed.error);
          }
          if (parsed.delta) {
            finalText += parsed.delta;
            appendAssistantDelta(currentAssistantBody, parsed.delta);
          }
        } catch (error) {
          if (error instanceof SyntaxError) {
            console.warn('Skipping non-JSON SSE payload:', payload);
          } else {
            throw error;
          }
        }
      }
    }

    currentAssistantBody.classList.remove('streaming');
    currentAssistantBody.dataset.content = finalText;
    history.push({ role: 'assistant', content: finalText });
  } catch (error) {
    currentAssistantBody.classList.remove('streaming');
    currentAssistantBody.innerHTML = `<p class="text-red-300">${escapeHtml(String(error.message || error))}</p>`;
    history.push({ role: 'assistant', content: `Error: ${String(error.message || error)}` });
  }
}

function sendCurrentInput() {
  const value = input.value.trim();
  if (!value) {
    return;
  }
  input.value = '';
  input.style.height = 'auto';
  sendRequest(value);
}

function handleInputKeydown(event) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    sendCurrentInput();
  }
}

function handleResize() {
  input.style.height = 'auto';
  input.style.height = `${Math.min(input.scrollHeight, 128)}px`;
}

function clearChat() {
  history.length = 0;
  chatEl.innerHTML = '';
  if (welcome) {
    welcome.style.display = 'block';
  }
}

function exportChat() {
  const lines = history.map((entry) => {
    const prefix = entry.role === 'user' ? 'You' : 'Assistant';
    return `## ${prefix}\n${entry.content}\n`;
  });

  const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = 'web3coders-chat.md';
  anchor.click();
  URL.revokeObjectURL(url);
}

sendBtn.addEventListener('click', sendCurrentInput);
input.addEventListener('keydown', handleInputKeydown);
input.addEventListener('input', handleResize);
clearBtn.addEventListener('click', clearChat);
exportBtn.addEventListener('click', exportChat);

Array.from(document.querySelectorAll('.prompt-chip')).forEach((button) => {
  button.addEventListener('click', () => {
    const value = button.dataset.prompt || '';
    input.value = value;
    handleResize();
    sendCurrentInput();
  });
});

handleResize();

