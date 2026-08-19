// The only client-side JS in Vidora: the watch page's rating + comment AJAX.
// Every other page is fully server-rendered.
(function () {
  const root = document.querySelector(".watch");
  if (!root) return;
  const vid = root.dataset.vid;
  const authed = root.dataset.authed === "yes";

  async function postJSON(url, data) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(body.error || "Request failed");
    return body;
  }

  // ---- rating ----
  const stars = document.querySelectorAll("#stars .star");
  const rateHint = document.getElementById("rateHint");
  const ratingLine = document.getElementById("ratingLine");
  function paint(n) { stars.forEach(s => s.classList.toggle("on", +s.dataset.n <= n)); }
  stars.forEach(s => {
    s.addEventListener("mouseenter", () => paint(+s.dataset.n));
    s.addEventListener("mouseleave", () => paint(current));
    s.addEventListener("click", async () => {
      if (!authed) { location.href = "/login"; return; }
      try {
        const r = await postJSON(`/api/video/${vid}/rating`, { stars: +s.dataset.n });
        current = +s.dataset.n; paint(current);
        ratingLine.textContent = `★ ${r.avg.toFixed(1)} (${r.count})`;
        rateHint.textContent = "Thanks for rating!";
      } catch (e) { rateHint.textContent = e.message; }
    });
  });
  let current = 0;

  // ---- comments ----
  const sendBtn = document.getElementById("cSend");
  const bodyInput = document.getElementById("cBody");
  const list = document.getElementById("cList");
  const count = document.getElementById("cCount");
  if (sendBtn) sendBtn.addEventListener("click", async () => {
    const body = (bodyInput.value || "").trim();
    if (!body) return;
    sendBtn.disabled = true;
    try {
      const c = await postJSON(`/api/video/${vid}/comments`, { body });
      const empty = document.getElementById("cEmpty");
      if (empty) empty.remove();
      const div = document.createElement("div");
      div.className = "cmt";
      div.innerHTML = `<div class="who">${c.author} <span class="muted small">${c.when}</span></div>
                       <div class="body"></div>`;
      div.querySelector(".body").textContent = c.body;
      list.prepend(div);
      count.textContent = (+count.textContent) + 1;
      bodyInput.value = "";
    } catch (e) { alert(e.message); }
    finally { sendBtn.disabled = false; }
  });
})();
