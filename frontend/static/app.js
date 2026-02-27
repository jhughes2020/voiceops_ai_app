(function () {
  const apiBaseInput = document.getElementById('apiBase');
  const logTextEl = document.getElementById('logText');
  const contextEl = document.getElementById('context');
  const analyzeBtn = document.getElementById('analyzeBtn');
  const clearBtn = document.getElementById('clearBtn');
  const statusEl = document.getElementById('status');
  const resultsEl = document.getElementById('results');

  const defaultApiBase = (window.VOICEOPS_CONFIG && window.VOICEOPS_CONFIG.API_BASE) || window.location.origin;
  apiBaseInput.value = defaultApiBase;

  function setStatus(text, kind) {
    statusEl.textContent = text || '';
    statusEl.className = 'status' + (kind ? ' ' + kind : '');
  }

  function escapeHtml(str) {
    return (str || '').replace(/[&<>"']/g, (ch) => {
      const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
      return map[ch] || ch;
    });
  }

  function renderList(items) {
    if (!items || !items.length) return '<div class="muted">(none)</div>';
    return '<ul>' + items.map((x) => '<li>' + escapeHtml(String(x)) + '</li>').join('') + '</ul>';
  }

  function renderResult(r) {
    return `
      <div class="result">
        <div class="row2">
          <div>
            <div class="label">Summary</div>
            <div class="text">${escapeHtml(r.summary)}</div>
          </div>
          <div class="pill">Confidence: ${escapeHtml(r.confidence)}${r.used_llm ? ' (LLM)' : ' (Heuristics)'}</div>
        </div>

        <div class="block">
          <div class="label">Why this is happening</div>
          <div class="text">${escapeHtml(r.why_this_happens)}</div>
        </div>

        <div class="grid">
          <div class="block">
            <div class="label">Likely causes</div>
            ${renderList(r.likely_causes)}
          </div>
          <div class="block">
            <div class="label">Recommended fixes</div>
            ${renderList(r.recommended_fixes)}
          </div>
        </div>

        <div class="block">
          <div class="label">Suggested commands</div>
          ${renderList(r.suggested_commands)}
        </div>
      </div>
    `;
  }

  async function analyze() {
    const base = (apiBaseInput.value || '').replace(/\/$/, '');
    const url = base + '/api/analyze/cube-log';

    const log_text = (logTextEl.value || '').trim();
    const context = (contextEl.value || '').trim();

    if (!log_text) {
      setStatus('Please paste a log first.', 'warn');
      return;
    }

    setStatus('Analyzing...', 'busy');
    analyzeBtn.disabled = true;

    try {
      const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ log_text, context: context || null }),
      });

      if (!res.ok) {
        const text = await res.text();
        throw new Error('Request failed: ' + res.status + ' ' + text);
      }

      const data = await res.json();
      resultsEl.innerHTML = renderResult(data);
      setStatus('Done.', 'ok');
    } catch (err) {
      resultsEl.innerHTML = '<div class="error">' + escapeHtml(err.message || String(err)) + '</div>';
      setStatus('Error. Check API Base and backend logs.', 'err');
    } finally {
      analyzeBtn.disabled = false;
    }
  }

  function clearAll() {
    logTextEl.value = '';
    contextEl.value = '';
    resultsEl.innerHTML = '<div class="empty">Run an analysis to see results here.</div>';
    setStatus('Cleared.', '');
  }

  analyzeBtn.addEventListener('click', analyze);
  clearBtn.addEventListener('click', clearAll);

  // Convenience: Ctrl+Enter to analyze
  logTextEl.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') analyze();
  });
})();
