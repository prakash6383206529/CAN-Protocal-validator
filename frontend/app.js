let ws = null;
let frameCount = 0;
let fpsBuffer = [];
let lastFpsTick = Date.now();

// --- Charts setup ---
const mkChart = (id, labels, datasets) => new Chart(document.getElementById(id), {
  type: 'line',
  data: { labels, datasets },
  options: {
    animation: false,
    responsive: true,
    scales: { x: { display: false }, y: { beginAtZero: false } },
    plugins: { legend: { position: 'bottom' } }
  }
});

const MAX_POINTS = 60;
const timeLabels = [];

const socChart = mkChart('chart-soc', timeLabels, [
  { label: 'SOC %',  borderColor: '#F2A623', data: [], tension: 0.3 },
  { label: 'SOH %',  borderColor: '#1D9E75', data: [], tension: 0.3 },
]);
const tempChart = mkChart('chart-temp', timeLabels, [
  { label: 'Bat temp °C', borderColor: '#D85A30', data: [], tension: 0.3 },
]);
const fpsChart = mkChart('chart-fps', timeLabels, [
  { label: 'frames/s', borderColor: '#378ADD', data: [], tension: 0.3 },
]);

function pushPoint(chart, values) {
  const now = new Date().toLocaleTimeString();
  if (chart.data.labels.length >= MAX_POINTS) {
    chart.data.labels.shift();
    chart.data.datasets.forEach(d => d.data.shift());
  }
  chart.data.labels.push(now);
  values.forEach((v, i) => chart.data.datasets[i].data.push(v));
  chart.update('none');
}

// --- WebSocket ---
function connect() {
  ws = new WebSocket(`ws://${location.host}/ws`);
  ws.onopen = () => {
    document.getElementById('conn-status').textContent = 'Connected';
    document.getElementById('conn-status').className = 'badge connected';
    sendCmd({action: 'get_status'});
  };
  ws.onclose = () => {
    document.getElementById('conn-status').textContent = 'Disconnected';
    document.getElementById('conn-status').className = 'badge disconnected';
    setTimeout(connect, 2000);
  };
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.type === 'frame') onFrame(msg);
    else if (msg.type === 'status') onStatus(msg.data);
  };
}

function sendCmd(cmd) {
  if (ws && ws.readyState === WebSocket.OPEN)
    ws.send(JSON.stringify(cmd));
}

function injectFault(node, faultType) {
  sendCmd({action:'inject_fault', node, fault_type: faultType});
}
function clearFault(node) {
  sendCmd({action:'clear_faults', node});
}

// --- Frame log ---
const tbody = document.getElementById('frame-tbody');
function onFrame(msg) {
  frameCount++;
  fpsBuffer.push(Date.now());
  document.getElementById('frame-count').textContent = `${frameCount} frames`;

  // Trim log to last 200 rows
  if (tbody.rows.length > 200) tbody.deleteRow(0);

  const tr = tbody.insertRow();
  tr.innerHTML = `
    <td>${new Date(msg.timestamp * 1000).toLocaleTimeString()}</td>
    <td class="mono">${msg.can_id}</td>
    <td>${msg.sender}</td>
    <td class="mono">${msg.data.map(b => b.toString(16).padStart(2,'0').toUpperCase()).join(' ')}</td>
  `;
  tbody.parentElement.scrollTop = tbody.parentElement.scrollHeight;

  // FPS calculation
  const now = Date.now();
  if (now - lastFpsTick > 1000) {
    const fps = fpsBuffer.filter(t => t > now - 1000).length;
    fpsBuffer = fpsBuffer.filter(t => t > now - 1000);
    pushPoint(fpsChart, [fps]);
    lastFpsTick = now;
  }
}

// --- Status update → node cards + charts ---
function onStatus(data) {
  for (const [nodeId, info] of Object.entries(data)) {
    const el = document.getElementById(`data-${nodeId}`);
    if (!el) continue;
    const s = info.state || {};
    let html = `<div class="kv-grid">`;
    if (nodeId === 'BMS') {
      html += kv('SOC', s.soc?.toFixed(1) + ' %');
      html += kv('SOH', s.soh?.toFixed(1) + ' %');
      html += kv('Temp', s.bat_temp?.toFixed(1) + ' °C');
      html += kv('Voltage', s.rated_voltage?.toFixed(1) + ' V');
      html += kv('Discharge I', s.discharge_cur?.toFixed(1) + ' A');
      html += kv('Faults', info.faults?.join(', ') || 'None');
      html += kv('Handshake', info.handshake_done ? '✅' : '❌');
      // Push to charts
      pushPoint(socChart, [s.soc, s.soh]);
      pushPoint(tempChart, [s.bat_temp]);
    } else if (nodeId === 'VCU') {
      html += kv('HB seq', s.heartbeat_seq);
      html += kv('Broadcast', s.broadcast_enabled ? 'Enabled' : 'Disabled');
    }
    html += `</div>`;
    el.innerHTML = html;
  }
}

function kv(k, v) {
  return `<div class="kv"><span class="kk">${k}</span><span class="kv-val">${v ?? '—'}</span></div>`;
}

function clearLog() {
  tbody.innerHTML = '';
  frameCount = 0;
  document.getElementById('frame-count').textContent = '0 frames';
}

// Poll status every 500ms
setInterval(() => sendCmd({action:'get_status'}), 500);
connect();