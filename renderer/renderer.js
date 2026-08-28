(function () {
  const $ = (id) => document.getElementById(id);
  const dateInput = $("dateInput");
  const todayBtn = $("todayBtn");
  const goBtn = $("goBtn");
  const status = $("status");
  const fortuneList = $("fortuneList");
  const thumbs = $("thumbs");
  const promptView = $("promptView");
  const exportStatus = $("exportStatus");
  const genMeta = $("genMeta");
  const stageEmpty = $("stageEmpty");
  const propsBox = $("props");
  const propsTitle = $("propsTitle");
  const editHint = $("editHint");
  const fortuneHint = $("fortuneHint");

  let count = 3;
  let overlayMode = "day";
  let last = null;
  let fortuneIndex = 0;
  let imageIndex = 0;

  function todayISO() {
    const n = new Date();
    const z = new Date(n.getTime() - n.getTimezoneOffset() * 60000);
    return z.toISOString().slice(0, 10);
  }
  function formatDateKr(iso) {
    const m = String(iso || "").match(/^(\d{4})-(\d{2})-(\d{2})$/);
    if (!m) return "";
    return Number(m[1]) + "년 " + Number(m[2]) + "월 " + Number(m[3]) + "일";
  }
  function syncDateLabel() {
    const el = $("dateKrLabel");
    if (el) el.textContent = formatDateKr(dateInput.value);
  }
  dateInput.value = todayISO();
  syncDateLabel();
  dateInput.addEventListener("input", syncDateLabel);
  dateInput.addEventListener("change", syncDateLabel);
  todayBtn.onclick = () => { dateInput.value = todayISO(); syncDateLabel(); };

  function setCount(n) {
    count = Number(n);
    document.querySelectorAll("#countChips button").forEach((x) => {
      x.classList.toggle("on", Number(x.dataset.count) === count);
    });
  }
  document.querySelectorAll("#countChips button").forEach((b) => {
    b.onclick = () => setCount(b.dataset.count);
  });

  function setOverlay(mode) {
    overlayMode = mode;
    document.querySelectorAll("#overlayMode button").forEach((x) => {
      x.classList.toggle("on", x.dataset.mode === overlayMode);
    });
    applyOverlay();
  }
  document.querySelectorAll("#overlayMode button").forEach((b) => {
    b.onclick = () => setOverlay(b.dataset.mode);
  });

  FeedEditor.init("feed");

  $("addTextBtn").onclick = () => {
    FeedEditor.addText("새 글", { left: 140, top: 640, fontSize: 48, role: "extra" });
  };
  $("deleteBtn").onclick = () => FeedEditor.deleteSelected();
  $("exportBtn").onclick = async () => {
    if (!last) {
      exportStatus.textContent = "먼저 만들기를 눌러 피드를 만든 뒤 저장하세요.";
      return;
    }
    const url = FeedEditor.exportPng();
    const name = `feed_${(last && last.day && last.day.date) || todayISO()}_${Date.now()}.png`;
    try {
      const dest = await window.dayFortune.savePng(url, name);
      exportStatus.textContent = "저장함: " + dest + " (1080×1350 PNG)";
    } catch (e) {
      exportStatus.textContent = "저장 실패: " + e.message;
    }
  };

  document.addEventListener("keydown", (e) => {
    if (e.key !== "Delete" && e.key !== "Backspace") return;
    const tag = (document.activeElement && document.activeElement.tagName) || "";
    if (tag === "INPUT" || tag === "TEXTAREA") return;
    e.preventDefault();
    FeedEditor.deleteSelected();
  });

  function setPropsEmpty() {
    propsBox.dataset.empty = "1";
    propsBox.classList.remove("is-well");
    propsTitle.textContent = "글을 클릭해 고르세요";
    $("propText").value = "";
    editHint.textContent = "1080 × 1350 · 글을 클릭하면 빨간 모서리가 생깁니다. 끌어 옮기고, 더블클릭하면 고칩니다. 반투명 상자도 옮길 수 있습니다.";
  }

  window.addEventListener("editor-selection", (e) => {
    const d = e.detail;
    if (!d) {
      setPropsEmpty();
      return;
    }
    propsBox.dataset.empty = "0";
    if (d.role === "well") {
      propsBox.classList.add("is-well");
      propsTitle.textContent = "반투명 상자 — 끌어 옮기거나 모서리로 크기를 바꾸세요";
      $("propColor").value = toHex(d.fill);
      $("propRot").value = Math.round(d.angle);
      editHint.textContent = "상자 선택됨 · 안을 끌어 이동 · 모서리로 크기 · 글은 상자를 클릭하지 말고 글자를 클릭하세요.";
      return;
    }
    propsBox.classList.remove("is-well");
    propsTitle.textContent = d.role === "headline"
      ? "선택한 글 (무슨 날 / 운세) — 내용·크기·색·회전"
      : "선택한 글 — 내용·크기·색·회전";
    $("propText").value = d.text;
    $("propSize").value = d.fontSize;
    $("propColor").value = toHex(d.fill);
    $("propRot").value = Math.round(d.angle);
    editHint.textContent = "글 선택됨 · 끌어 이동 · 모서리로 크기 · 더블클릭(또는 아래 칸)으로 수정 · Delete로 지우기.";
  });
  $("propText").oninput = () => FeedEditor.applyProps({ text: $("propText").value });
  $("propSize").oninput = () => FeedEditor.applyProps({ fontSize: Number($("propSize").value) });
  $("propColor").oninput = () => FeedEditor.applyProps({ fill: $("propColor").value });
  $("propRot").oninput = () => FeedEditor.applyProps({ angle: Number($("propRot").value) });

  function toHex(c) {
    if (!c) return "#f4efe6";
    if (c.startsWith("#") && c.length === 7) return c;
    const m = String(c).match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/);
    if (!m) return "#f4efe6";
    const h = (n) => Number(n).toString(16).padStart(2, "0");
    return "#" + h(m[1]) + h(m[2]) + h(m[3]);
  }

  function overlayText() {
    if (!last) return "오늘의 결";
    if (overlayMode === "day") return last.day.overlay_headline || last.day.headline;
    const f = last.fortunes[fortuneIndex] || last.fortunes[0];
    if (!f) return last.day.overlay_headline;
    return f.overlay_text || f.poem || f.title;
  }

  function applyOverlay() {
    FeedEditor.setHeadline(overlayText());
  }

  function renderDay(day) {
    $("dayCard").hidden = false;
    $("kindLabel").textContent = day.kind_label;
    $("dayHeadline").textContent = `${day.year}년 ${day.month}월 ${day.day}일 ${day.weekday}`;
    $("dayLunar").textContent = day.lunar.label;
    $("daySummary").textContent = day.summary;
    $("dayTags").innerHTML = "";
    (day.tags || []).forEach((t) => {
      const s = document.createElement("span");
      s.textContent = t.name;
      $("dayTags").appendChild(s);
    });
  }

  function renderFortunes(fortunes) {
    fortuneList.innerHTML = "";
    fortuneHint.hidden = fortunes.length === 0;
    fortunes.forEach((f, i) => {
      const el = document.createElement("article");
      el.className = "fortune" + (i === fortuneIndex ? " on" : "");
      el.innerHTML = `<h3>${i + 1}. ${escapeHtml(f.title)}</h3><p>${escapeHtml(f.body)}</p><span class="pick">이 운세를 피드 글로 올리는 중</span>`;
      el.onclick = () => {
        fortuneIndex = i;
        document.querySelectorAll(".fortune").forEach((x, j) => x.classList.toggle("on", j === i));
        setOverlay("fortune");
        FeedEditor.selectHeadline();
      };
      fortuneList.appendChild(el);
    });
  }

  async function renderThumbs(images) {
    thumbs.innerHTML = "";
    for (let i = 0; i < images.length; i++) {
      const img = document.createElement("img");
      img.alt = "피드 " + (i + 1);
      img.dataset.i = String(i);
      const data = await window.dayFortune.readImage(images[i].path);
      img.src = data;
      if (i === imageIndex) img.classList.add("on");
      img.onclick = async () => {
        imageIndex = i;
        document.querySelectorAll("#thumbs img").forEach((x, j) => x.classList.toggle("on", j === i));
        await FeedEditor.setBackgroundDataUrl(data);
        promptView.textContent = images[i].prompt || "";
        applyOverlay();
        FeedEditor.selectHeadline();
      };
      thumbs.appendChild(img);
    }
    if (images[imageIndex]) {
      const data = await window.dayFortune.readImage(images[imageIndex].path);
      await FeedEditor.setBackgroundDataUrl(data);
      promptView.textContent = images[imageIndex].prompt || "";
    }
  }

  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  goBtn.onclick = async () => {
    goBtn.disabled = true;
    status.textContent = "만드는 중… 운세와 이미지를 같이 그립니다.";
    exportStatus.textContent = "";
    try {
      const payload = {
        action: "generate",
        date: dateInput.value,
        count,
        images: true,
      };
      const res = await window.dayFortune.generate(payload);
      if (!res.ok) throw new Error("생성 실패");
      last = res;
      fortuneIndex = 0;
      imageIndex = 0;
      renderDay(res.day);
      renderFortunes(res.fortunes || []);
      FeedEditor.resetTexts();
      await renderThumbs(res.images || []);
      applyOverlay();
      FeedEditor.selectHeadline();
      if (stageEmpty) stageEmpty.hidden = true;
      const llm = res.llm === "ollama" ? "로컬 LLM(Ollama)" : "조합형 한국어 생성기 (로컬 LLM 없음)";
      genMeta.textContent = `${llm}\n이미지: ${res.image_backend} · ${res.image_size.width}×${res.image_size.height}`;
      status.textContent = `${res.fortunes.length}개의 운세, ${res.images.length}장의 피드. 오른쪽 글을 끌어 옮긴 뒤 PNG 저장.`;
    } catch (e) {
      status.textContent = "오류: " + (e.message || e);
    } finally {
      goBtn.disabled = false;
    }
  };

  function waitFor(pred, ms) {
    const started = Date.now();
    return new Promise((resolve, reject) => {
      const tick = () => {
        if (pred()) return resolve();
        if (Date.now() - started > ms) return reject(new Error("timeout"));
        setTimeout(tick, 200);
      };
      tick();
    });
  }

  async function runSelftest() {
    dateInput.value = "2026-02-17";
    syncDateLabel();
    setCount(1);
    goBtn.click();
    await waitFor(() => Boolean(last && FeedEditor.getHeadline()), 120000);
    if (!last) throw new Error("generate timeout");
    if (!FeedEditor.getHeadline()) throw new Error("headline timeout");
    overlayMode = "day";
    applyOverlay();
    const dayText = FeedEditor.getHeadline() && FeedEditor.getHeadline().text;
    overlayMode = "fortune";
    applyOverlay();
    const fortuneText = FeedEditor.getHeadline() && FeedEditor.getHeadline().text;
    overlayMode = "day";
    applyOverlay();
    const canvas = FeedEditor.getCanvas();
    const obj = FeedEditor.getHeadline();
    if (!obj) throw new Error("headline object missing");
    const well = FeedEditor.getWell();
    if (!well) throw new Error("overlay well missing");
    if (!well.selectable || !well.evented) throw new Error("overlay well not selectable");
    canvas.setActiveObject(well);
    canvas.requestRenderAll();
    if (canvas.getActiveObject() !== well) throw new Error("overlay well could not be selected");
    canvas.discardActiveObject();
    obj.set({ left: 160, top: 240, fontSize: 88, fill: "#fff6e8", angle: -6 });
    obj.setCoords();
    canvas.requestRenderAll();
    FeedEditor.addText("운세 한 줄", { left: 160, top: 980, fontSize: 42, role: "extra" });
    const n = canvas.getObjects().length;
    const url = FeedEditor.exportPng();
    const dest = await window.dayFortune.savePng(url, "selftest_fabric_export.png");
    await window.dayFortune.selftestDone({
      ok: true,
      objects: n,
      exportPath: dest,
      headline: obj.text,
      left: obj.left,
      top: obj.top,
      fontSize: obj.fontSize,
      angle: obj.angle,
      moved: obj.left === 160 && obj.top === 240,
      overlayToggled: Boolean(dayText && fortuneText && dayText !== fortuneText),
      dayOverlay: dayText,
      fortuneOverlay: fortuneText,
      wellSelectable: Boolean(well.selectable && well.evented),
      wellPresent: true,
    });
  }

  async function runSmoke() {
    dateInput.value = "2026-08-28";
    syncDateLabel();
    setCount(3);
    setOverlay("day");
    goBtn.click();
    await waitFor(() => Boolean(last && FeedEditor.getHeadline() && (last.images || []).length >= 3), 180000);
    FeedEditor.selectHeadline();
    await new Promise((r) => setTimeout(r, 500));
    const dest = await window.dayFortune.captureWindow("ui_smoke.png");
    await window.dayFortune.selftestDone({
      ok: true,
      smoke: true,
      capturePath: dest,
      fortunes: (last.fortunes || []).length,
      images: (last.images || []).length,
      headline: FeedEditor.getHeadline() && FeedEditor.getHeadline().text,
    });
  }

  const q = new URLSearchParams(location.search);
  if (q.get("selftest") === "1") {
    window.addEventListener("load", () => {
      runSelftest().catch(async (e) => {
        try {
          await window.dayFortune.selftestDone({ ok: false, error: String(e) });
        } catch (_) {}
      });
    });
  } else if (q.get("smoke") === "1") {
    window.addEventListener("load", () => {
      runSmoke().catch(async (e) => {
        try {
          await window.dayFortune.selftestDone({ ok: false, smoke: true, error: String(e) });
        } catch (_) {}
      });
    });
  }
})();
