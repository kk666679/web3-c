(() => {
  if (window.lucide && typeof window.lucide.createIcons === 'function') {
    window.lucide.createIcons();
  }

  // Simple progressive enhancement for forms marked data-local-save
  document.querySelectorAll('[data-local-save]').forEach((form) => {
    const key = form.getAttribute('data-local-save');
    if (!key) return;
    try {
      const raw = localStorage.getItem(key);
      if (raw) {
        const data = JSON.parse(raw);
        Object.entries(data).forEach(([name, value]) => {
          const el = form.elements.namedItem(name);
          if (!el) return;
          if (el.type === 'checkbox') el.checked = !!value;
          else el.value = value;
        });
      }
    } catch (_) {}
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const data = {};
      Array.from(form.elements).forEach((el) => {
        if (!el.name) return;
        if (el.type === 'checkbox') data[el.name] = el.checked;
        else data[el.name] = el.value;
      });
      localStorage.setItem(key, JSON.stringify(data));
      const out = form.querySelector('[data-save-status]');
      if (out) { out.textContent = 'Saved locally.'; out.className = 'okbox'; }
    });
  });

  // Terminal runner on terminal page
  const runBtn = document.getElementById('runAllowedCmd');
  if (runBtn) {
    runBtn.addEventListener('click', async () => {
      const cmd = document.getElementById('allowedCmd').value;
      const out = document.getElementById('terminalOut');
      const status = document.getElementById('terminalStatus');
      runBtn.disabled = true;
      status.textContent = 'Running...';
      status.className = 'badge warn';
      out.textContent = `$ ${cmd}\n`;
      try {
        const res = await fetch('/api/actions/run', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ command: cmd })
        });
        const data = await res.json();
        out.textContent += (data.output || data.error || JSON.stringify(data, null, 2));
        status.textContent = data.ok ? 'Completed' : 'Failed';
        status.className = 'badge ' + (data.ok ? 'ok' : 'err');
      } catch (err) {
        out.textContent += String(err);
        status.textContent = 'Failed';
        status.className = 'badge err';
      } finally {
        runBtn.disabled = false;
      }
    });
  }

  // Generic JSON loader
  document.querySelectorAll('[data-json-src]').forEach(async (el) => {
    const src = el.getAttribute('data-json-src');
    try {
      const res = await fetch(src, { cache: 'no-store' });
      const data = await res.json();
      const fmt = el.getAttribute('data-json-format');
      if (fmt === 'count' && Array.isArray(data.components)) el.textContent = String(data.components.length);
      else if (fmt === 'agents' && Array.isArray(data.agents)) el.textContent = String(data.agents.length);
      else if (fmt === 'tools' && Array.isArray(data.tools)) el.textContent = String(data.tools.length);
      else if (fmt === 'health') el.textContent = data.status || 'unknown';
      else el.textContent = JSON.stringify(data, null, 2);
    } catch (err) {
      el.textContent = 'Unavailable';
    }
  });

  // Deploy button on deployments page
  const deployBtn = document.getElementById('runDeployAction');
  if (deployBtn) {
    deployBtn.addEventListener('click', async () => {
      const network = document.getElementById('deployNetwork').value;
      const file = document.getElementById('deployFile').value;
      const out = document.getElementById('deployOut');
      const status = document.getElementById('deployActionStatus');
      deployBtn.disabled = true;
      status.textContent = 'Preparing...';
      status.className = 'badge warn';
      try {
        const res = await fetch('/api/actions/deploy', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ network, file })
        });
        const data = await res.json();
        out.textContent = JSON.stringify(data, null, 2);
        status.textContent = data.ok ? 'Recorded (local simulation)' : 'Failed';
        status.className = 'badge ' + (data.ok ? 'ok' : 'err');
        const link = document.getElementById('deployArtifactLink');
        if (data.artifact) { link.href = '/api/actions/export/' + data.artifact.split('/').pop(); link.style.display = 'inline-flex'; }
      } catch (err) {
        out.textContent = String(err);
        status.textContent = 'Failed';
        status.className = 'badge err';
      } finally { deployBtn.disabled = false; }
    });
  }

  // Playground chat
  const pgSend = document.getElementById('pgSend');
  if (pgSend) {
    pgSend.addEventListener('click', async () => {
      const prompt = document.getElementById('pgPrompt').value.trim();
      const out = document.getElementById('pgOut');
      const status = document.getElementById('pgStatus');
      if (!prompt) return;
      pgSend.disabled = true; status.textContent = 'Streaming...'; status.className = 'badge warn'; out.textContent = '';
      try {
        const res = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ messages: [{ role: 'user', content: prompt }] })
        });
        if (!res.ok || !res.body) throw new Error('Request failed: ' + res.status);
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n');
          const frames = buffer.split('\n\n'); buffer = frames.pop() || '';
          for (const frame of frames) {
            const line = frame.split('\n').find(l => l.startsWith('data:')); if (!line) continue;
            const payload = line.slice(5).trim(); if (!payload || payload === '[DONE]') continue;
            let parsed; try { parsed = JSON.parse(payload); } catch { continue; }
            if (parsed.error) throw new Error(parsed.error);
            if (typeof parsed.delta === 'string') { out.textContent += parsed.delta; }
          }
        }
        status.textContent = 'Done'; status.className = 'badge ok';
      } catch (err) {
        out.textContent += '\n[Error] ' + String(err);
        status.textContent = 'Error'; status.className = 'badge err';
      } finally { pgSend.disabled = false; }
    });
  }
})();
