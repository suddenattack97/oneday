/* 1080×1350 Fabric 캔버스. 글 상자는 익스포트 전까지 독립 객체. */
(function (global) {
  const W = 1080;
  const H = 1350;
  const ZOOM = 0.4;
  // Mid-contrast well: dark wash + ink outer + gold inner so the ring
  // reads on both navy posters and hanji/cream (cream-on-hanji vanished).
  const WELL_FILL = "rgba(20, 16, 14, 0.36)";
  const WELL_INK = "rgba(20, 16, 14, 0.90)";
  const WELL_RING = "rgba(196, 154, 72, 0.96)";

  let canvas = null;
  let headlineObj = null;
  let wellObj = null;

  function wellBody(obj) {
    if (!obj) return null;
    if (obj.type === "group" && typeof obj.getObjects === "function") {
      const kids = obj.getObjects();
      return kids[0] || obj;
    }
    return obj;
  }

  function styleControls() {
    fabric.Object.prototype.transparentCorners = false;
    fabric.Object.prototype.cornerStyle = "circle";
    fabric.Object.prototype.cornerColor = "#fffaf3";
    fabric.Object.prototype.cornerStrokeColor = "#c0392b";
    fabric.Object.prototype.borderColor = "#c0392b";
    fabric.Object.prototype.cornerSize = 20 / ZOOM;
    fabric.Object.prototype.touchCornerSize = 28 / ZOOM;
    fabric.Object.prototype.borderScaleFactor = 2.4 / ZOOM;
    fabric.Object.prototype.padding = 10;
    fabric.Object.prototype.hoverCursor = "move";
  }

  function init(elId) {
    styleControls();
    canvas = new fabric.Canvas(elId, {
      width: W * ZOOM,
      height: H * ZOOM,
      preserveObjectStacking: true,
      selection: true,
      backgroundColor: "#1c1917",
      selectionColor: "rgba(192,57,43,0.12)",
      selectionBorderColor: "#c0392b",
    });
    canvas.setZoom(ZOOM);
    canvas.on("selection:created", syncProps);
    canvas.on("selection:updated", syncProps);
    canvas.on("selection:cleared", clearProps);
    canvas.on("object:modified", syncProps);
    canvas.on("text:changed", syncProps);
    return canvas;
  }

  function syncProps() {
    const obj = canvas.getActiveObject();
    const ev = new CustomEvent("editor-selection", { detail: objectToProps(obj) });
    window.dispatchEvent(ev);
  }

  function clearProps() {
    window.dispatchEvent(new CustomEvent("editor-selection", { detail: null }));
  }

  function objectToProps(obj) {
    if (!obj) return null;
    const role = (obj.data && obj.data.role) || "";
    if (role === "well") {
      const body = wellBody(obj);
      return {
        text: "",
        fontSize: 64,
        fill: rgbaToHex(body && body.fill) || "#14100e",
        angle: obj.angle || 0,
        role: "well",
      };
    }
    if (obj.type !== "i-text" && obj.type !== "text" && obj.type !== "textbox") return null;
    return {
      text: obj.text || "",
      fontSize: obj.fontSize || 64,
      fill: obj.fill || "#f4efe6",
      angle: obj.angle || 0,
      role,
    };
  }

  function rgbaToHex(c) {
    if (!c) return "";
    if (typeof c === "string" && c.startsWith("#") && c.length === 7) return c;
    const m = String(c).match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/);
    if (!m) return "";
    const h = (n) => Number(n).toString(16).padStart(2, "0");
    return "#" + h(m[1]) + h(m[2]) + h(m[3]);
  }

  function hexToRgba(hex, a) {
    const m = String(hex).match(/^#([0-9a-f]{6})$/i);
    if (!m) return hex;
    const n = parseInt(m[1], 16);
    const r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
    return "rgba(" + r + "," + g + "," + b + "," + a + ")";
  }

  function applyProps(p) {
    const obj = canvas.getActiveObject();
    if (!obj || !p) return;
    const role = (obj.data && obj.data.role) || "";
    if (role === "well") {
      if (p.fill) {
        const body = wellBody(obj);
        body.set("fill", hexToRgba(p.fill, 0.36));
        body.set("stroke", WELL_INK);
        body.set("strokeWidth", 7);
      }
      if (typeof p.angle === "number") obj.set("angle", p.angle);
    } else {
      if (typeof p.text === "string") obj.set("text", p.text);
      if (p.fontSize) obj.set("fontSize", Number(p.fontSize));
      if (p.fill) obj.set("fill", p.fill);
      if (typeof p.angle === "number") obj.set("angle", p.angle);
    }
    obj.setCoords();
    canvas.requestRenderAll();
  }

  function setBackgroundDataUrl(dataUrl) {
    return new Promise((resolve) => {
      fabric.Image.fromURL(dataUrl, (img) => {
        const scaleX = W / img.width;
        const scaleY = H / img.height;
        img.set({
          selectable: false,
          evented: false,
          originX: "left",
          originY: "top",
          scaleX,
          scaleY,
        });
        canvas.setBackgroundImage(img, () => {
          canvas.requestRenderAll();
          resolve();
        });
      });
    });
  }

  function ensureOverlayWell() {
    // Safe zone for overlay mode only — not baked into the poster PNG.
    if (wellObj && canvas.getObjects().indexOf(wellObj) >= 0) {
      canvas.sendToBack(wellObj);
      return wellObj;
    }
    const w = 936, h = 300, rx = 28;
    const body = new fabric.Rect({
      left: 0,
      top: 0,
      width: w,
      height: h,
      rx: rx,
      ry: rx,
      fill: WELL_FILL,
      stroke: WELL_INK,
      strokeWidth: 7,
      strokeUniform: true,
      originX: "left",
      originY: "top",
      objectCaching: false,
    });
    const ring = new fabric.Rect({
      left: 5,
      top: 5,
      width: w - 10,
      height: h - 10,
      rx: rx - 5,
      ry: rx - 5,
      fill: "rgba(0,0,0,0)",
      stroke: WELL_RING,
      strokeWidth: 3,
      strokeUniform: true,
      originX: "left",
      originY: "top",
      objectCaching: false,
    });
    wellObj = new fabric.Group([body, ring], {
      left: 72,
      top: 830,
      selectable: true,
      evented: true,
      hasControls: true,
      hasBorders: true,
      hoverCursor: "move",
      originX: "left",
      originY: "top",
      data: { role: "well" },
      objectCaching: false,
      subTargetCheck: false,
    });
    canvas.add(wellObj);
    canvas.sendToBack(wellObj);
    canvas.requestRenderAll();
    return wellObj;
  }

  function addText(text, opts) {
    opts = opts || {};
    const t = new fabric.IText(text || "새 글", {
      left: opts.left != null ? opts.left : 120,
      top: opts.top != null ? opts.top : 820,
      fontSize: opts.fontSize || 64,
      fill: opts.fill || "#f4efe6",
      fontFamily: opts.fontFamily || 'Noto Sans CJK KR, "Noto Sans CJK KR", sans-serif',
      fontWeight: opts.fontWeight || "700",
      textAlign: opts.textAlign || "left",
      shadow: "rgba(0,0,0,0.45) 0px 2px 8px",
      lineHeight: 1.15,
      originX: "left",
      originY: "top",
      angle: opts.angle || 0,
      data: { role: opts.role || "extra" },
      objectCaching: false,
      hoverCursor: "move",
    });
    canvas.add(t);
    canvas.setActiveObject(t);
    if (opts.role === "headline") headlineObj = t;
    if (wellObj && canvas.getObjects().indexOf(wellObj) >= 0) canvas.sendToBack(wellObj);
    canvas.requestRenderAll();
    syncProps();
    return t;
  }

  function setHeadline(text) {
    ensureOverlayWell();
    if (headlineObj && canvas.getObjects().indexOf(headlineObj) >= 0) {
      headlineObj.set("text", text);
      headlineObj.setCoords();
      canvas.requestRenderAll();
      if (canvas.getActiveObject() === headlineObj) syncProps();
      return headlineObj;
    }
    headlineObj = addText(text, { role: "headline", left: 90, top: 860, fontSize: 72 });
    return headlineObj;
  }

  function selectHeadline() {
    if (!headlineObj || !canvas) return;
    canvas.setActiveObject(headlineObj);
    canvas.requestRenderAll();
    syncProps();
  }

  function deleteSelected() {
    const obj = canvas.getActiveObject();
    if (!obj) return;
    if (obj === headlineObj) headlineObj = null;
    if (obj === wellObj) wellObj = null;
    canvas.remove(obj);
    canvas.discardActiveObject();
    canvas.requestRenderAll();
    clearProps();
  }

  function exportPng() {
    const url = canvas.toDataURL({
      format: "png",
      multiplier: 1 / canvas.getZoom(),
      enableRetinaScaling: false,
    });
    return url;
  }

  function resetTexts() {
    canvas.getObjects().slice().forEach((o) => canvas.remove(o));
    headlineObj = null;
    wellObj = null;
    canvas.discardActiveObject();
    canvas.requestRenderAll();
  }

  global.FeedEditor = {
    W, H, ZOOM, init, setBackgroundDataUrl, addText, setHeadline,
    applyProps, deleteSelected, exportPng, resetTexts, selectHeadline,
    getCanvas: () => canvas,
    getHeadline: () => headlineObj,
    getWell: () => wellObj,
  };
})(window);
