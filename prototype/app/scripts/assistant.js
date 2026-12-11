// Exposure assistant front end. All model text is inserted with textContent (never innerHTML).
(() => {
  const $ = (id) => document.getElementById(id);
  const form = $('ask-form'), q = $('question'), result = $('result'), waiting = $('waiting');
  const consentBox = $('consent'), tbody = $('alerts-table').querySelector('tbody');
  let consented = sessionStorage.getItem('assistant-consent') === 'yes';
  let controller = null, pendingQuestion = '', timer = null;

  const count = (n) => n + (n === 1 ? ' alert' : ' alerts');
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const post = (path, body, signal) => fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal }).then(async r => ({ status: r.status, data: await r.json() }));
  const banner = (kind, icon, strong, text) => {
    const b = el('div', 'banner banner--' + kind); b.setAttribute('role', kind === 'error' ? 'alert' : 'status');
    b.append(el('span', 'banner__icon', icon)); const d = el('div'); d.append(el('p', 't-body')); d.firstChild.append(el('strong', null, strong + ' '), document.createTextNode(text)); b.append(d); return b;
  };

  async function loadAlerts(highlight = []) {
    const r = await fetch('/api/assistant/alerts').then(x => x.json());
    tbody.replaceChildren(...r.alerts.map(a => {
      const tr = el('tr', highlight.includes(a.alert_id) ? 'is-highlight' : '');
      tr.append(el('td', null, a.alert_id), el('td', null, a.site_id), el('td', null, '+' + a.mw_over + ' MW'), el('td', null, a.notice_status));
      return tr;
    }));
  }

  function alertTable(alerts) {
    const t = el('table', 'alerts'); const h = el('thead'); const hr = el('tr');
    ['Alert', 'Site', 'MW over', 'Notice'].forEach(x => { const th = el('th', null, x); th.scope = 'col'; hr.append(th); });
    h.append(hr); const b = el('tbody');
    alerts.forEach(a => { const tr = el('tr'); tr.append(el('td', null, a.alert_id), el('td', null, a.site_id), el('td', null, '+' + a.mw_over + ' MW'), el('td', null, a.notice_status)); b.append(tr); });
    t.append(h, b); return t;
  }

  function showResult(...nodes) { result.replaceChildren(...nodes); }

  async function ask(question) {
    pendingQuestion = question;
    if (!consented) { consentBox.hidden = false; $('consent-yes').focus(); return; }
    consentBox.hidden = true; waiting.hidden = false; showResult();
    controller = new AbortController();
    try {
      const { status, data } = await post('/api/assistant/ask', { question, consent: true, simulate_down: $('sim-down').checked }, controller.signal);
      waiting.hidden = true;
      if (data.kind === 'model_down') return modelDown(data);
      render(data);
    } catch (e) {
      waiting.hidden = true;
      if (e.name === 'AbortError') showResult(banner('info', 'i', 'Stopped.', 'Nothing was asked. Ask again or choose an example.'));
      else modelDown({ text: "You can still see the alerts that need a notice yourself." });
    } finally { controller = null; }
  }

  function modelDown(data) {
    const b = banner('error', '!', 'The assistant is unavailable.', data.text || '');
    const btn = el('button', 'btn btn--primary', 'Show me the alerts that need a notice'); btn.type = 'button';
    btn.addEventListener('click', async () => {
      const r = await fetch('/api/assistant/alerts?needs_notice=1').then(x => x.json());
      showResult(banner('info', 'i', 'Done without the assistant.', count(r.alerts.length) + ' need a notice.'), alertTable(r.alerts));
    });
    showResult(b, btn); btn.focus();
  }

  function render(data) {
    const nodes = [];
    if (data.kind === 'cannot_check') nodes.push(banner('info', 'i', "I can't check that.", data.text));
    else if (data.kind === 'out_of_scope') nodes.push(banner('info', 'i', 'Out of scope.', data.text));
    else nodes.push(banner('success', '✓', data.summary || 'Answer.', data.text));
    if (data.ignored_notice) nodes.push(banner('error', '!', 'Untrusted text.', data.ignored_notice));
    if (data.alerts && data.alerts.length) nodes.push(alertTable(data.alerts));
    if (data.pending_action) nodes.push(approvalCard(data.pending_action));
    showResult(...nodes);
    loadAlerts((data.alerts || []).map(a => a.alert_id));
  }

  function approvalCard(p) {
    const card = el('div', 'panel'); card.setAttribute('role', 'group'); card.setAttribute('aria-label', 'Approve notice');
    card.append(el('h3', 't-heading-m', 'Approve this notice?'), el('p', 't-body', p.message));
    const actions = el('div', 'actions'); actions.style.marginTop = '12px';
    const yes = el('button', 'btn btn--primary', 'Approve and send'); yes.type = 'button';
    const no = el('button', 'btn btn--secondary', 'Cancel'); no.type = 'button';
    actions.append(yes, no); card.append(actions);
    no.addEventListener('click', async () => { await post('/api/assistant/cancel', { id: p.id }); card.replaceChildren(banner('info', 'i', 'Cancelled.', 'Nothing was sent.')); });
    yes.addEventListener('click', async () => {
      const { status, data } = await post('/api/assistant/approve', { id: p.id });
      if (status !== 200) { card.replaceChildren(banner('error', '!', 'Could not approve.', data.text)); return; }
      countdown(card, p, data.seconds_left);
      loadAlerts([p.alert_id]);
    });
    return card;
  }

  function countdown(card, p, secs) {
    const msg = el('p', 't-body'); const live = el('span', 'countdown', String(secs));
    msg.append(document.createTextNode('Approved. Sending in '), live, document.createTextNode(' s. You can undo until then.'));
    const undo = el('button', 'btn btn--secondary', 'Undo'); undo.type = 'button';
    const wrap = el('div', 'banner banner--recall'); wrap.setAttribute('role', 'status'); wrap.append(msg);
    card.replaceChildren(wrap, undo); undo.focus();
    const end = Date.now() + secs * 1000;
    clearInterval(timer);
    timer = setInterval(async () => {
      const left = Math.max(0, Math.ceil((end - Date.now()) / 1000)); live.textContent = String(left);
      if (left === 10 || left === 0) wrap.setAttribute('aria-label', left + ' seconds left');
      if (left === 0) { clearInterval(timer); card.replaceChildren(banner('success', '✓', 'Sent.', 'The notice for ' + p.alert_id + ' was sent. It can no longer be undone.')); loadAlerts([p.alert_id]); }
    }, 250);
    undo.addEventListener('click', async () => {
      clearInterval(timer);
      const { status, data } = await post('/api/assistant/undo', { id: p.id });
      card.replaceChildren(banner(status === 200 ? 'info' : 'error', status === 200 ? 'i' : '!', status === 200 ? 'Undone.' : 'Too late.', data.text.replace(/^(Undone|Too late)\.\s*/, '')));
      loadAlerts([p.alert_id]);
    });
  }

  form.addEventListener('submit', (e) => { e.preventDefault(); const v = q.value.trim(); if (v) ask(v); });
  $('chips').addEventListener('click', (e) => { if (e.target.tagName === 'BUTTON') { q.value = e.target.textContent; ask(q.value); } });
  $('consent-yes').addEventListener('click', () => { consented = true; sessionStorage.setItem('assistant-consent', 'yes'); consentBox.hidden = true; ask(pendingQuestion); });
  $('consent-no').addEventListener('click', async () => {
    consentBox.hidden = true;
    const r = await fetch('/api/assistant/alerts?needs_notice=1').then(x => x.json());
    showResult(banner('info', 'i', 'Done without the assistant.', count(r.alerts.length) + ' need a notice. Nothing was sent to the model.'), alertTable(r.alerts));
  });
  $('stop').addEventListener('click', () => controller && controller.abort());
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && controller) controller.abort(); });
  $('reset').addEventListener('click', async () => { clearInterval(timer); await post('/api/assistant/reset', {}); showResult(banner('info', 'i', 'Demo data reset.', 'The alerts are back to their starting state.')); loadAlerts(); });
  loadAlerts();
})();
