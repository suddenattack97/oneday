const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("dayFortune", {
  generate: (payload) => ipcRenderer.invoke("generate", payload),
  savePng: (dataUrl, name) => ipcRenderer.invoke("save-png", dataUrl, name),
  savePngDialog: (dataUrl) => ipcRenderer.invoke("save-png-dialog", dataUrl),
  readImage: (filePath) => ipcRenderer.invoke("read-image", filePath),
  captureWindow: (name) => ipcRenderer.invoke("capture-window", name),
  selftestDone: (payload) => ipcRenderer.invoke("selftest-done", payload),
});
