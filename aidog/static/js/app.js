const logEl = document.getElementById("log");
const linkDot = document.getElementById("linkDot");
const linkText = document.getElementById("linkText");
const sysText = document.getElementById("sysText");

function log(message) {
  const time = new Date().toLocaleTimeString();
  logEl.textContent = `[${time}] ${message}\n` + logEl.textContent.split("\n").slice(0, 8).join("\n");
}

async function postJSON(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  const data = await res.json();
  log(JSON.stringify(data));
  return data;
}

async function sendCmd(cmd) {
  return postJSON("/api/command", { cmd });
}

function bindHold(button) {
  const hold = button.dataset.hold;
  const release = button.dataset.release;
  if (!hold) return;
  const start = (event) => {
    event.preventDefault();
    sendCmd(hold);
  };
  const end = (event) => {
    event.preventDefault();
    if (release) sendCmd(release);
  };
  button.addEventListener("pointerdown", start);
  button.addEventListener("pointerup", end);
  button.addEventListener("pointerleave", end);
  button.addEventListener("pointercancel", end);
}

document.querySelectorAll("[data-cmd]").forEach((btn) => {
  btn.addEventListener("click", () => sendCmd(btn.dataset.cmd));
});
document.querySelectorAll("[data-hold]").forEach(bindHold);
document.querySelectorAll("[data-light]").forEach((btn) => {
  btn.addEventListener("click", () => postJSON("/api/light", { color: btn.dataset.light }));
});
document.getElementById("buzzOn").addEventListener("click", () => postJSON("/api/buzzer", { on: true }));
document.getElementById("buzzOff").addEventListener("click", () => postJSON("/api/buzzer", { on: false }));
document.getElementById("walkBtn").addEventListener("click", () => {
  const seconds = Number(document.getElementById("walkSec").value || 2);
  postJSON("/api/walk", { seconds });
});

const keyMap = {
  KeyW: "forward",
  ArrowUp: "forward",
  KeyS: "backward",
  ArrowDown: "backward",
  KeyA: "left",
  ArrowLeft: "left",
  KeyD: "right",
  ArrowRight: "right",
  Space: "stop",
};
const pressed = new Set();

window.addEventListener("keydown", (event) => {
  const cmd = keyMap[event.code];
  if (!cmd || pressed.has(event.code)) return;
  event.preventDefault();
  pressed.add(event.code);
  sendCmd(cmd);
});
window.addEventListener("keyup", (event) => {
  const cmd = keyMap[event.code];
  if (!cmd) return;
  pressed.delete(event.code);
  if (cmd !== "stop") sendCmd("stop");
});

async function refreshStatus() {
  try {
    const res = await fetch("/api/status");
    const data = await res.json();
    if (data.connected) {
      linkDot.className = "dot ok";
      linkText.textContent = `已连接 ${data.port || "串口"}`;
    } else if (data.mock) {
      linkDot.className = "dot mock";
      linkText.textContent = "模拟模式（未连舵机）";
    } else {
      linkDot.className = "dot bad";
      linkText.textContent = "串口未连接";
    }
    const volt = data.voltage == null ? "--" : `${Number(data.voltage).toFixed(2)}V`;
    sysText.textContent = `电压 ${volt} · CPU ${data.cpu_temp}℃ ${data.cpu_use}% · 内存 ${data.ram_use}%`;
  } catch (err) {
    linkDot.className = "dot bad";
    linkText.textContent = "控制服务离线";
    sysText.textContent = String(err);
  }
}

refreshStatus();
setInterval(refreshStatus, 2000);
