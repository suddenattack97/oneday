const { app, BrowserWindow, ipcMain, dialog } = require("electron");
const path = require("path");
const fs = require("fs");
const { spawn } = require("child_process");

app.commandLine.appendSwitch("no-sandbox");
app.commandLine.appendSwitch("disable-gpu-sandbox");
app.commandLine.appendSwitch("disable-gpu");
app.disableHardwareAcceleration();

if (!process.env.LANG) process.env.LANG = "ko_KR.UTF-8";
if (!process.env.LC_ALL) process.env.LC_ALL = "ko_KR.UTF-8";
if (!process.env.LC_TIME) process.env.LC_TIME = "ko_KR.UTF-8";
if (!process.env.LANGUAGE) process.env.LANGUAGE = "ko_KR:ko";
app.commandLine.appendSwitch("lang", "ko-KR");
app.commandLine.appendSwitch("accept-lang", "ko-KR,ko");

const ROOT = __dirname;
const PY = path.join(ROOT, ".venv", "bin", "python");
const BACKEND = path.join(ROOT, "python", "backend.py");
const OUTPUT = path.join(ROOT, "output");

function pythonCmd(payload, timeoutMs = 180000) {
  return new Promise((resolve, reject) => {
    const py = spawn(PY, [BACKEND, "--json"], { cwd: ROOT });
    let out = "";
    let err = "";
    const timer = setTimeout(() => {
      py.kill("SIGKILL");
      reject(new Error("Python 백엔드 시간 초과"));
    }, timeoutMs);
    py.stdout.on("data", (d) => {
      out += d.toString("utf8");
    });
    py.stderr.on("data", (d) => {
      err += d.toString("utf8");
    });
    py.on("error", (e) => {
      clearTimeout(timer);
      reject(e);
    });
    py.on("close", (code) => {
      clearTimeout(timer);
      if (code !== 0) {
        reject(new Error(err || out || `python exit ${code}`));
        return;
      }
      try {
        resolve(JSON.parse(out));
      } catch (e) {
        reject(new Error("JSON 파싱 실패: " + out.slice(0, 500)));
      }
    });
    py.stdin.write(JSON.stringify(payload), "utf8");
    py.stdin.end();
  });
}

const SELFTEST = process.argv.includes("--selftest");
const SMOKE = process.argv.includes("--smoke");

function createWindow() {
  const win = new BrowserWindow({
    width: 1280,
    height: 860,
    minWidth: 1024,
    minHeight: 720,
    backgroundColor: "#f4efe6",
    title: "하루의 결",
    show: !SELFTEST,
    webPreferences: {
      preload: path.join(ROOT, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false,
    },
  });
  const html = path.join(ROOT, "renderer", "index.html");
  if (SELFTEST) win.loadFile(html, { query: { selftest: "1" } });
  else if (SMOKE) win.loadFile(html, { query: { smoke: "1" } });
  else win.loadFile(html);
}

app.whenReady().then(() => {
  fs.mkdirSync(OUTPUT, { recursive: true });
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

ipcMain.handle("generate", async (_e, payload) => {
  return pythonCmd(payload);
});

ipcMain.handle("save-png", async (_e, dataUrl, suggested) => {
  const base64 = String(dataUrl).replace(/^data:image\/png;base64,/, "");
  const buf = Buffer.from(base64, "base64");
  const name = suggested || `export_${Date.now()}.png`;
  const dest = path.join(OUTPUT, name);
  fs.writeFileSync(dest, buf);
  return dest;
});

ipcMain.handle("save-png-dialog", async (e, dataUrl) => {
  const win = BrowserWindow.fromWebContents(e.sender);
  const { canceled, filePath } = await dialog.showSaveDialog(win, {
    title: "피드 이미지 저장",
    defaultPath: path.join(OUTPUT, `feed_${Date.now()}.png`),
    filters: [{ name: "PNG", extensions: ["png"] }],
  });
  if (canceled || !filePath) return null;
  const base64 = String(dataUrl).replace(/^data:image\/png;base64,/, "");
  fs.writeFileSync(filePath, Buffer.from(base64, "base64"));
  return filePath;
});

ipcMain.handle("read-image", async (_e, filePath) => {
  const buf = fs.readFileSync(filePath);
  return "data:image/png;base64," + buf.toString("base64");
});

ipcMain.handle("capture-window", async (e, destName) => {
  const win = BrowserWindow.fromWebContents(e.sender);
  const img = await win.webContents.capturePage();
  const dest = path.join(OUTPUT, destName || "ui_smoke.png");
  fs.writeFileSync(dest, img.toPNG());
  return dest;
});

ipcMain.handle("selftest-done", async (_e, payload) => {
  console.log("SELFTEST", JSON.stringify(payload));
  app.quit();
  return true;
});
