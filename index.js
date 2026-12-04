/* ==========================================================================
   Web3Coders · Chat UI controller
   Target DOM: the original glass chat panel (IDs below must exist)
     #chat-messages  #welcome  #chat-input  #send-btn  #clear-btn  #export-btn
     .prompt-chip[data-prompt]
   Fixes vs. the previous version:
     1. escapeHtml was a no-op (replaced chars with themselves) → real escaping
     2. marked v12 ignores the `highlight` option → post-render hljs
     3. no busy guard → concurrent streams could interleave
     4. SSE parser only handled "\n\n" → CRLF normalized
     5. full re-render on every token → rAF-throttled
     6. DOMPurify fallback returned raw HTML → escaped text instead
     7. no backend → demo stream when not served over http(s)
     8. clearChat / exportChat edge cases
     9. unbounded history → capped
   ========================================================================== */
(function () {
  'use strict';

  /* ---------------------------------------------------------------- DOM */
  const chatEl     = document.getElementById('chat-messages');
  const welcome    = document.getElementById('welcome');
  const input      = document.getElementById('chat-input');
  const sendBtn    = document.getElementById('send-btn');
  const clearBtn   = document.getElementById('clear-btn');
  const exportBtn  = document.getElementById('export-btn');

  if (!chatEl || !input || !sendBtn) {
    console.error('[chat] required DOM nodes missing');
    return;
  }

  /* ----------------------------------------------------------- constants */
  const MAX_HISTORY   = 40;   // turns kept before POSTing to the server
  const MAX_INPUT_H   = 128;  // px — textarea auto-grow ceiling
  const DEMO_CHUNK_MS = 14;   // delay between simulated tokens

  const ICON_ASSISTANT =
    '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" ' +
    'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" ' +
    'stroke-linejoin="round"><path d="M12 2a8 8 0 0 0-8 8c0 3.5 2 6.5 5 8l3 2 3-2c3-1.5 ' +
    '5-4.5 5-8a8 8 0 0 0-8-8z"/><path d="M12 8v4"/><path d="M12 16h.01"/></svg>';

  const ICON_USER =
    '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" ' +
    'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" ' +
    'stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>' +
    '<circle cx="12" cy="7" r="4"/></svg>';

  /* --------------------------------------------------------------- state */
  const history = [];       // [{ role:'user'|'assistant', content:string }]
  let busy = false;         // one in-flight request at a time

  /* ------------------------------------------------------------- escaping */
  // Real HTML entity escaping — the previous version mapped each char to
  // itself, so "<img onerror>" in an error message would execute.
  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (char) => ({
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#39;',
    }[char]));
  }

  /* -------------------------------------------------------------- markdown */
  const hasDOMPurify = typeof DOMPurify !== 'undefined';
  const hasMarked    = typeof marked     !== 'undefined';
  const hasHljs      = typeof hljs       !== 'undefined';

  if (hasMarked) {
    marked.setOptions({ breaks: true, gfm: true });
    // NOTE: `highlight` was removed in marked v5+ and is ignored in v12.
    // Syntax highlighting is applied after sanitization (see renderMarkdown).
  }

  function sanitizeHtml(dirty) {
    if (!hasDOMPurify) {
      // Fail closed: if the sanitizer failed to load, show escaped text
      // rather than injecting raw HTML.
      return escapeHtml(dirty);
    }
    return DOMPurify.sanitize(dirty, {
      ALLOWED_TAGS: [
        'p', 'br', 'strong', 'em', 'del', 'code', 'pre', 'ul', 'ol', 'li',
        'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'blockquote', 'a', 'span', 'div',
        'hr', 'table', 'thead', 'tbody', 'tr', 'th', 'td',
      ],
      ALLOWED_ATTR: ['href', 'class', 'target', 'rel'],
      ADD_ATTR: ['target'],
    });
  }

  // Render markdown → safe HTML, then highlight any code blocks in the
  // result. Highlighting is done on the sanitized DOM so hljs can never
  // reintroduce unsafe markup.
  function renderMarkdown(text) {
    const source = String(text || '');
    let html;

    if (hasMarked) {
      try {
        html = sanitizeHtml(marked.parse(source));
      } catch (_) {
        html = `<p>${escapeHtml(source)}</p>`;
      }
    } else {
      html = `<p>${escapeHtml(source).replace(/\n/g, '<br>')}</p>`;
    }

    if (!hasHljs) return html;

    const probe = document.createElement('div');
    probe.innerHTML = html;
    probe.querySelectorAll('pre code').forEach((el) => {
      try { hljs.highlightElement(el); } catch (_) { /* keep plain text */ }
    });
    return probe.innerHTML;
  }

  /* ------------------------------------------------------------ ui helpers */
  function scrollToBottom() {
    chatEl.scrollTop = chatEl.scrollHeight;
  }

  function hideWelcome() {
    if (welcome) welcome.style.display = 'none';
  }

  function showWelcome() {
    if (welcome) welcome.style.display = '';
  }

  function setBusy(next) {
    busy = next;
    sendBtn.disabled = next;
    sendBtn.classList.toggle('opacity-50', next);
    document.querySelectorAll('.prompt-chip').forEach((b) => {
      b.disabled = next;
      b.classList.toggle('opacity-50', next);
    });
  }

  function timeLabel() {
    return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }

  /* ------------------------------------------------------------- messages */
  function createMessage(role, content) {
    const isUser = role === 'user';

    const wrapper = document.createElement('div');
    wrapper.className = 'max-w-3xl animate-fade-in-up' + (isUser ? ' ml-auto' : '');

    const bubble = document.createElement('div');
    bubble.className = 'chat-bubble-glass' + (isUser ? ' user' : '');

    const header = document.createElement('div');
    header.className = 'flex items-center gap-2 text-sm text-gray-400';
    header.innerHTML =
      `<span class="inline-flex items-center justify-center">${isUser ? ICON_USER : ICON_ASSISTANT}</span>` +
      `<span class="font-medium text-white">${isUser ? 'You' : 'Assistant'}</span>` +
      `<span class="text-xs">${timeLabel()}</span>`;

    const body = document.createElement('div');
    body.className = 'markdown mt-2';
    body.dataset.content = content || '';
    body.innerHTML = renderMarkdown(content);

    bubble.appendChild(header);
    bubble.appendChild(body);
    wrapper.appendChild(bubble);
    chatEl.appendChild(wrapper);
    scrollToBottom();

    return { wrapper, bubble, body };
  }

  function createAssistantPlaceholder() {
    const msg = createMessage('assistant', '');
    msg.body.innerHTML = '<p>Thinking…</p>';
    msg.body.classList.add('streaming');
    return msg;
  }

  // rAF-throttled delta appender. Accumulates tokens immediately but only
  // reparses the markdown once per animation frame.
  function makeDeltaAppender(bodyEl) {
    let raf = 0;

    const paint = () => {
      raf = 0;
      bodyEl.innerHTML = renderMarkdown(bodyEl.dataset.content || '');
      scrollToBottom();
    };

    return function append(delta) {
      bodyEl.dataset.content = (bodyEl.dataset.content || '') + delta;
      bodyEl.classList.add('streaming');
      if (!raf) raf = requestAnimationFrame(paint);
    };
  }

  function finishAssistant(bodyEl, finalText) {
    if (finalText != null) bodyEl.dataset.content = finalText;
    bodyEl.innerHTML = renderMarkdown(bodyEl.dataset.content || '');
    bodyEl.classList.remove('streaming');
    scrollToBottom();
  }

  function failAssistant(bodyEl, message) {
    bodyEl.classList.remove('streaming');
    bodyEl.innerHTML = '';
    const p = document.createElement('p');
    p.className = 'text-red-300';
    p.textContent = String(message || 'Something went wrong.');
    bodyEl.appendChild(p);
    scrollToBottom();
  }

  /* -------------------------------------------------------------- history */
  function pushHistory(role, content) {
    history.push({ role, content });
    if (history.length > MAX_HISTORY * 2) {
      history.splice(0, history.length - MAX_HISTORY * 2);
    }
  }

  /* ------------------------------------------------------------ transports */
  async function streamFromServer(prompt, onDelta) {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ messages: history.concat([{ role: 'user', content: prompt }]) }),
    });

    if (!response.ok || !response.body) {
      throw new Error(`Request failed (${response.status})`);
    }

    const reader  = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let finalText = '';

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;

      // Normalise CRLF so "\r\n\r\n" frames also split correctly.
      buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n');

      const frames = buffer.split('\n\n');
      buffer = frames.pop() || '';

      for (const frame of frames) {
        const line = frame.trim();
        if (!line.startsWith('data:')) continue;

        const payload = line.replace(/^data:\s*/, '').trim();
        if (!payload || payload === '[DONE]') continue;

        let parsed;
        try {
          parsed = JSON.parse(payload);
        } catch (_) {
          // Non-JSON keep-alive or comment frame — ignore.
          continue;
        }

        if (parsed.error) throw new Error(parsed.error);
        if (typeof parsed.delta === 'string' && parsed.delta) {
          finalText += parsed.delta;
          onDelta(parsed.delta);
        }
      }
    }

    return finalText;
  }

  async function streamDemo(onDelta) {
    const text =
      'Here is a minimal **Murabaha** sketch:\n\n' +
      '```solidity\n' +
      'contract Murabaha {\n' +
      '    uint256 public immutable totalPrice;\n' +
      '    uint8   public paid;\n\n' +
      '    constructor(uint256 cost, uint256 marginBps, uint8 n) {\n' +
      '        totalPrice = cost + (cost * marginBps) / 10_000;\n' +
      '        installments = n;\n' +
      '    }\n' +
      '}\n' +
      '```\n\n' +
      '> Late fees must be waived — any surplus is refunded in the same transaction.\n\n' +
      'Ask me to expand it, add tests, or audit a function.';

    const tokens = text.match(/[\s\S]{1,5}/g) || [text];
    for (const token of tokens) {
      onDelta(token);
      await new Promise((r) => setTimeout(r, DEMO_CHUNK_MS));
    }
    return text;
  }

  /* ---------------------------------------------------------- request flow */
  async function sendRequest(prompt) {
    if (busy) return;
    const trimmed = String(prompt || '').trim();
    if (!trimmed) return;

    hideWelcome();
    pushHistory('user', trimmed);
    createMessage('user', trimmed);

    setBusy(true);
    const placeholder = createAssistantPlaceholder();
    const append = makeDeltaAppender(placeholder.body);

    const offline =
      !/^https?:$/.test(window.location.protocol) || navigator.onLine === false;

    try {
      const finalText = offline
        ? await streamDemo(append)
        : await streamFromServer(trimmed, append);

      finishAssistant(placeholder.body, finalText);
      pushHistory('assistant', finalText);
    } catch (error) {
      const message = error && error.message ? error.message : String(error);
      failAssistant(placeholder.body, message);
      pushHistory('assistant', `Error: ${message}`);
    } finally {
      setBusy(false);
      autoGrow();
      input.focus();
    }
  }

  /* -------------------------------------------------------------- composer */
  function autoGrow() {
    input.style.height = 'auto';
    input.style.height = `${Math.min(input.scrollHeight, MAX_INPUT_H)}px`;
  }

  function sendCurrentInput() {
    const value = input.value.trim();
    if (!value || busy) return;
    input.value = '';
    autoGrow();
    sendRequest(value);
  }

  input.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      sendCurrentInput();
    }
  });

  input.addEventListener('input', autoGrow);

  sendBtn.addEventListener('click', sendCurrentInput);

  /* --------------------------------------------------------------- actions */
  clearBtn?.addEventListener('click', () => {
    history.length = 0;
    chatEl.innerHTML = '';
    input.value = '';
    autoGrow();
    showWelcome();
    input.focus();
  });

  exportBtn?.addEventListener('click', () => {
    if (!history.length) return;

    const body = history
      .map((entry) => `## ${entry.role === 'user' ? 'You' : 'Assistant'}\n${entry.content}\n`)
      .join('\n');

    const blob = new Blob([body], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');

    anchor.href = url;
    anchor.download = 'web3coders-chat.md';
    anchor.style.display = 'none';

    // Safari requires the anchor to be in the document before click().
    document.body.appendChild(anchor);
    anchor.click();
    document.body.removeChild(anchor);

    // Revoke on the next tick so the download has started.
    setTimeout(() => URL.revokeObjectURL(url), 0);
  });

  /* ----------------------------------------------------------- prompt chips */
  document.querySelectorAll('.prompt-chip').forEach((button) => {
    button.addEventListener('click', () => {
      if (busy) return;
      const value = button.dataset.prompt || '';
      if (!value) return;
      input.value = value;
      autoGrow();
      sendCurrentInput();
    });
  });

  /* ------------------------------------------------------------------ boot */
  autoGrow();
  setBusy(false);
  input.focus();
})();