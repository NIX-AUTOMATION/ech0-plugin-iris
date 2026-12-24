/**
 * Iris's page, /v1/iris (the panel script the manifest's `full_access.panel` names), opened from Settings or by searching for it.
 *
 *   glass    what the device shows, as it is: a touch or a slide on it is a touch or a slide on the device, and with
 *            the keyboard the arrows move a point that Enter touches (Shift with an arrow slides); under it, its home,
 *            going back and the screen itself
 *   cards    how it behaves (light, dark, volume, language, where it starts, whether it listens in the dark), how it is
 *            (battery, wifi, program and its update) and what is asked once (restart, forget)
 *
 * Everything comes through the plugin's own contract, `nix.iris` v1: devices.list, device.watch (this page is open:
 * every change on the glass sends its picture), device.set, device.do, device.forget and glass.get (a PNG). The live
 * channel says when something changed; the picture then changes in its place, and nothing under a finger moves. Graphite components only;
 * every text goes in with textContent (ech0Shell.el), in the owner's language (say).
 */
(function () {
  "use strict";

  const shell = window.ech0Shell;
  const { el, say, state, fail, go } = shell;
  const api = window.ech0;
  const NAME = "iris", CONTRACT = "nix.iris", SIDE = 466;
  const SLIDE = 40;          // points a finger moves before it is a slide
  const STEP = 24;           // points an arrow moves the keyboard's point
  const WATCH_MS = 480000;   // the plugin takes this page as open for ten minutes: it is told again before
  const ask = (operation, args) => api.call(CONTRACT, 1, operation, args || {});
  const loc = () => (typeof shell.locale === "function" ? shell.locale() : "es");
  let open = null;           // the page on view: {iris, holder, parts}
  let watched = { iris: "", at: 0 };

  const nameOf = (d, all) => d.name || (all.length > 1 ? `Iris · ${d.iris.slice(-4)}` : "Iris");

  function stateWords(d) {
    if (d.updating) return ["warn", say("Poniéndose al día", "Getting up to date")];
    if (!d.here) return [null, say("No está escuchando", "Not listening")];
    return ["good", d.lit === false && d.new ? say("Atenta, con la pantalla apagada", "Listening, with its screen dark") : say("Conectada", "Connected")];
  }

  function darkWords(seconds) {
    return seconds === 0 ? say("Nunca", "Never") : seconds < 60 ? say(`A los ${seconds} segundos`, `After ${seconds} seconds`)
      : seconds === 60 ? say("Al minuto", "After a minute") : say(`A los ${Math.round(seconds / 60)} minutos`, `After ${Math.round(seconds / 60)} minutes`);
  }

  function style() {
    return el("style", {}, `
      .iris-glass { position: relative; width: min(300px, 78vw); aspect-ratio: 1; margin: 24px auto 0; border-radius: 50%; overflow: hidden;
        background: #000; border: 1px solid var(--line); touch-action: none; cursor: pointer; user-select: none; -webkit-user-select: none; }
      .iris-glass[data-off] { cursor: default; }
      .iris-glass[data-off] img { opacity: .35; }
      .iris-glass img { display: block; width: 100%; height: 100%; -webkit-user-drag: none; pointer-events: none; }
      .iris-glass img[hidden] { display: none; }
      .iris-glass p { position: absolute; inset: 0; display: grid; place-items: center; margin: 0; padding: 0 18%; text-align: center;
        color: #c0beba; font-size: var(--gr-text-callout); pointer-events: none; }
      .iris-glass p[hidden] { display: none; }
      .iris-glass:focus-visible { outline: 2px solid var(--text); outline-offset: 3px; }
      .iris-glass i { position: absolute; width: 18px; height: 18px; margin: -9px; border-radius: 50%; border: 2px solid #000;
        background: #f4f3f1; pointer-events: none; }
      .iris-glass i[hidden], .iris-glass:not(:focus) i { display: none; }
      .iris-keys { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }
      .iris-now { text-align: center; color: var(--text-soft); margin: 0; font-size: var(--gr-text-callout); }`);
  }

  // ── the glass ──

  function glassOf(d) {
    const img = el("img", { alt: say("Lo que muestra Iris", "What Iris shows"), hidden: true, draggable: "false" });
    const word = el("p", {}, "");
    const dot = el("i", { hidden: true, "aria-hidden": "true" });
    const glass = el("div", { class: "iris-glass", role: "application", tabindex: "0", "data-iris-glass": "",
      "aria-label": say("La pantalla de Iris. Las flechas mueven un punto, Entrar toca ahí y Mayúsculas con una flecha desliza.",
        "Iris's screen. The arrows move a point, Enter touches there and Shift with an arrow slides.") }, img, word, dot);
    let from = null, point = [SIDE / 2, SIDE / 2];
    const at = (e) => { const r = glass.getBoundingClientRect(); return [(e.clientX - r.left) * SIDE / r.width, (e.clientY - r.top) * SIDE / r.height].map(Math.round); };
    const within = (n) => Math.min(Math.max(n, 0), SIDE - 1);
    glass.addEventListener("pointerdown", (e) => { dot.hidden = true; if (glass.hasAttribute("data-off")) return; from = at(e); glass.setPointerCapture(e.pointerId); });
    glass.addEventListener("pointercancel", () => { from = null; });
    glass.addEventListener("pointerup", (e) => {
      if (!from) return;
      const [x, y] = at(e), dx = x - from[0], dy = y - from[1], [x0, y0] = from;
      from = null;
      if (Math.max(Math.abs(dx), Math.abs(dy)) < SLIDE) doIt({ do: "tap", x: within(x0), y: within(y0) });
      else doIt({ do: "slide", way: Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "right" : "left") : dy > 0 ? "down" : "up" });
    });
    const ARROWS = { ArrowLeft: ["left", -1, 0], ArrowRight: ["right", 1, 0], ArrowUp: ["up", 0, -1], ArrowDown: ["down", 0, 1] };
    glass.addEventListener("keydown", (e) => {
      const arrow = ARROWS[e.key], touch = e.key === "Enter" || e.key === " ";
      if (glass.hasAttribute("data-off") || e.ctrlKey || e.metaKey || e.altKey || !(arrow || touch)) return;
      e.preventDefault();
      if (arrow && e.shiftKey) { doIt({ do: "slide", way: arrow[0] }); return; }
      if (arrow) point = [within(point[0] + arrow[1] * STEP), within(point[1] + arrow[2] * STEP)];
      dot.hidden = false;
      dot.style.left = `${point[0] * 100 / SIDE}%`; dot.style.top = `${point[1] * 100 / SIDE}%`;
      if (touch && !e.repeat) doIt({ do: "tap", x: Math.round(point[0]), y: Math.round(point[1]) });
    });
    let turn = 0;
    return { glass, show(one) {
      glass.toggleAttribute("data-off", !one.here || !one.new);
      if (one.glass && one.glass !== turn) {
        turn = one.glass;
        img.src = api.fileUrl(CONTRACT, 1, "glass.get", { iris: one.iris, turn: String(turn) });
      }
      img.hidden = !one.glass;
      word.hidden = !!one.glass && one.here;
      word.textContent = !one.new ? say("Con su programa nuevo la verás aquí", "With its new program you will see it here")
        : !one.here ? say("Iris no está escuchando. Tócala para despertarla.", "Iris is not listening. Touch it to wake it.")
          : say("Pidiéndole su imagen…", "Asking it for its picture…");
    } };
  }

  async function doIt(what) {
    const mine = open;
    if (!mine) return;
    try { await ask("device.do", { iris: mine.iris, ...what }); } catch (e) { fail(e); }
  }

  // ── the page of one ──

  function rowOf(label, end, sub) {
    return el("gr-row", { wrap: true }, label, sub ? el("span", { slot: "sub" }, sub) : null, end);
  }

  function picked(label, value, options, change) {
    const pick = el("gr-select", { slot: "end", "aria-label": label, value }, ...options.map(([v, words]) => el("option", { value: v }, words)));
    pick.addEventListener("change", () => change(String(pick.value)));
    return pick;
  }

  function page(d, all, faces) {
    // One change at a time, in the order the finger made them: two at once could arrive the other way round.
    let next = null, sending = false;
    const set = async (given) => {
      next = { ...next, ...given };
      if (sending) return;
      sending = true;
      let kept = null, lost = false;
      try {
        while (next) { const now_ = next; next = null; kept = await ask("device.set", { iris: d.iris, ...now_ }); }
      } catch (e) { next = null; lost = true; fail(e); }
      sending = false;
      if (lost) told = "";  // the controls go back to what is kept, not to what was not saved
      if (kept || lost) follow(kept || known);
    };
    const { glass, show: showGlass } = glassOf(d);
    const now = el("p", { class: "iris-now", "aria-live": "polite" });
    const key = (words, run, more) => { const b = el("gr-button", { variant: "ghost", ...(more || {}) }, words); b.addEventListener("click", run); return b; };
    const light_ = key("", () => doIt({ do: open.lit ? "dark" : "lit" }));
    const keys = el("div", { class: "iris-keys" }, key(say("Inicio", "Home"), () => doIt({ do: "home" })), key(say("Atrás", "Back"), () => doIt({ do: "lower" })), light_);

    const slider = (label, field, least, step) => {
      const s = el("gr-slider", { label, min: String(least), max: "100", step: String(step), unit: " %", value: String(d.settings[field]), "data-iris-set": field });
      s.addEventListener("change", () => set({ [field]: Number(s.value) }));
      return s;
    };
    const light = slider(say("Brillo", "Brightness"), "light", 5, 5), volume = slider(say("Volumen", "Volume"), "volume", 0, 5);
    const waits = [...new Set([30, 60, 300, 900, 3600, 0, d.settings.dark_after])];
    const dark = picked(say("Se apaga sola", "Goes dark by itself"), String(d.settings.dark_after),
      waits.sort((a, b) => (a || 1e9) - (b || 1e9)).map((s) => [String(s), darkWords(s)]), (v) => set({ dark_after: Number(v) }));
    const language = picked(say("Idioma", "Language"), d.settings.language,
      [["own", say("El que elegiste en ella", "The one chosen on it")], ["es", "Español"], ["en", "English"]], (v) => set({ language: v }));
    const starts = picked(say("Empieza en", "Starts on"), d.settings.home || "own",
      [["own", say("Su inicio, con la hora", "Its home, with the time")], ...faces.map((f) => [f.plugin, f.title])], (v) => set({ home: v === "own" ? "" : v }));
    const reach = el("gr-switch", { slot: "end", checked: !!d.settings.reach, "aria-label": say("Seguir atenta", "Keep listening") });
    reach.addEventListener("change", () => set({ reach: !!reach.checked }));
    const hear = key(say("Probar", "Try it"), () => doIt({ do: "sound", sound: "done" }), { slot: "end" });

    const program = el("div", {}), facts = el("gr-stack", { gap: "0" });
    const restart = key(say("Reiniciar", "Restart"), () => doIt({ do: "restart" }), { slot: "end" });
    const rename = el("gr-field", { label: say("Nombre", "Name"), value: d.name || "", placeholder: "Iris", maxlength: "40", "data-iris-name": "" });
    rename.addEventListener("change", () => set({ name: String(rename.value) }));
    // What another place changed (your AI, another page) shows here too; what this page just sent is already so.
    let known = d.settings, told = JSON.stringify(known);
    const follow = (now_) => {
      if (sending || told === JSON.stringify(now_)) return;
      known = now_; told = JSON.stringify(now_);
      light.value = now_.light; volume.value = now_.volume; reach.checked = now_.reach;
      language.value = now_.language; starts.value = now_.home || "own";
      const waits_ = String(now_.dark_after);  // your AI may choose any number of seconds
      if (![...dark.querySelectorAll("option")].some((o) => o.value === waits_)) dark.append(el("option", { value: waits_ }, darkWords(now_.dark_after)));
      dark.value = waits_;
    };
    let sure = false;
    const forget = key(say("Olvidar", "Forget"), async () => {
      if (!sure) { sure = true; forget.textContent = say("Sí, olvidarla", "Yes, forget it"); return; }
      try { await ask("device.forget", { iris: d.iris }); go(`/v1/${NAME}`); } catch (e) { fail(e); }
    }, { slot: "end" });
    forget.addEventListener("blur", () => { sure = false; forget.textContent = say("Olvidar", "Forget"); });

    const card = (heading, ...inside) => el("gr-card", { heading }, el("gr-stack", { gap: "0" }, ...inside));
    const behaves = el("gr-stack", { gap: "24" },
      el("gr-card", { heading: say("Pantalla", "Screen") }, el("gr-stack", { gap: "16" }, light, el("gr-stack", { gap: "0" }, rowOf(say("Se apaga sola", "Goes dark by itself"), dark),
        rowOf(say("Empieza en", "Starts on"), starts), rowOf(say("Idioma", "Language"), language)))),
      el("gr-card", { heading: say("Sonido", "Sound") }, el("gr-stack", { gap: "8" }, volume, rowOf(say("Escuchar cómo suena", "Hear how it sounds"), hear))),
      card(say("Con la pantalla apagada", "With its screen dark"), rowOf(say("Seguir atenta", "Keep listening"), reach,
        say("Tu ECH0 puede despertarla cuando quiera. Gasta más batería; conectada a la corriente siempre escucha.", "Your ECH0 can wake it at any time. It uses more battery; on power it always listens."))));

    function show(one) {
      const [, words] = stateWords(one);
      open.lit = one.lit;
      follow(one.settings);
      showGlass(one);
      now.textContent = [words, one.here && one.new ? one.face : ""].filter(Boolean).join(" · ");
      light_.textContent = one.lit ? say("Apagar pantalla", "Screen off") : say("Encender pantalla", "Screen on");
      for (const b of [...keys.children, hear, restart]) b.toggleAttribute("disabled", !one.here || !one.new);
      behaves.hidden = !one.new;
      const seen = one.at ? new Date(one.at).toLocaleString(loc(), { dateStyle: "medium", timeStyle: "short" }) : "";
      const fact = (label, value) => (value ? el("gr-row", { wrap: true }, label, el("span", { slot: "end", class: "s-note" }, value)) : null);
      facts.replaceChildren(...[
        fact(say("Batería", "Battery"), one.battery >= 0 ? `${one.battery} %${one.power ? say(" · cargando", " · charging") : ""}` : one.power ? say("Conectada a la corriente", "On power") : ""),
        fact("Wifi", one.network ? `${one.network} · ${[say("sin señal", "no signal"), say("señal débil", "weak signal"), say("buena señal", "good signal"), say("muy buena señal", "very good signal")][one.bars]}` : ""),
        one.here ? null : fact(say("La última vez", "Last seen"), seen)].filter(Boolean));
      const newest = !one.newer;
      const row = el("gr-row", { wrap: true }, say("Programa", "Program"), el("span", { slot: "sub" },
        one.updating ? say("Está bajando el nuevo; no la apagues", "It is getting the new one; do not turn it off")
          : !one.new ? say("Tiene uno anterior a esta página", "It has one from before this page")
            : newest ? say(`Versión ${one.version}, la más nueva`, `Version ${one.version}, the newest`) : say(`Tiene la ${one.version} y hay una ${one.newer}`, `It has ${one.version} and there is a ${one.newer}`)));
      if (!newest && !one.updating) {
        const b = key(say("Actualizar", "Update"), () => doIt({ do: "update" }), { slot: "end", variant: "primary" });
        b.toggleAttribute("disabled", !one.here);
        row.append(b);
      }
      program.replaceChildren(row);
    }

    return { show, node: el("gr-stack", { gap: "32" }, el("gr-stack", { gap: "16" }, glass, now, keys), behaves,
      card(say("El aparato", "The device"), facts, program, el("gr-row", { wrap: true }, say("Reiniciarla", "Restart it"), restart),
        el("gr-row", { wrap: true }, say("Olvidarla", "Forget it"), el("span", { slot: "sub" }, say("Quita su nombre y sus ajustes de aquí. Si vuelve a entrar, empieza de nuevo.", "It takes its name and settings away from here. If it comes in again it starts over.")), forget)),
      el("gr-card", {}, rename)) };
  }

  // ── the screen ──

  async function watch(iris) {
    if (watched.iris === iris && Date.now() - watched.at < WATCH_MS) return;
    watched = { iris, at: Date.now() };
    await ask("device.watch", { iris }).catch(() => { watched.at = 0; });
  }

  function empty() {
    return state("empty", say("Todavía no ha entrado ninguna Iris", "No Iris has come in yet"),
      say("Enciéndela, elige tu wifi y escribe la dirección de tu ECH0 en ella. Aparece aquí sola.", "Turn it on, choose your wifi and write your ECH0's address on it. It appears here by itself."));
  }

  /** The device an address names. One that is not written right names none. */
  function wanted(view) {
    if (!String(view || "").startsWith("una/")) return "";
    try { return decodeURIComponent(String(view).slice(4)); } catch (_) { return ""; }
  }

  async function paint(view, frame) {
    const { devices, faces } = await ask("devices.list", { language: shell.lang && shell.lang() === "en" ? "en" : "es" });
    const iris = wanted(view);
    const one = devices.find((d) => d.iris === iris) || (devices.length === 1 && !iris ? devices[0] : null);
    if (one) {
      const drawn = open && open.iris === one.iris && open.holder.isConnected && open.shape === JSON.stringify([one.new, faces]) ? open : null;
      if (!drawn) {
        open = { iris: one.iris, holder: open ? open.holder : null, shape: JSON.stringify([one.new, faces]), lit: one.lit };
        const made = page(one, devices, faces);
        open.show = made.show;
        frame.replaceChildren(style(), made.node);
        open.holder = made.node;
      }
      open.show(one);
      if (one.new && one.here) await watch(one.iris);
      return nameOf(one, devices);
    }
    open = null;
    if (!devices.length) { frame.replaceChildren(empty()); return ""; }
    frame.replaceChildren(el("gr-card", {}, el("gr-stack", { gap: "0" }, ...devices.map((d) => {
      const [tone, words] = stateWords(d);
      const row = el("gr-row", { interactive: true, wrap: true, "status-label": words, ...(tone ? { status: tone } : {}) }, nameOf(d, devices));
      row.addEventListener("click", () => go("#una/" + encodeURIComponent(d.iris)));
      return row;
    }))));
    return "";
  }

  let holder = null;

  async function render(view, frame) {
    const inside = !!wanted(view);
    frame.title = "Iris";
    frame.back = inside ? `/v1/${NAME}` : "/v1/ajustes"; frame.backLabel = inside ? "Iris" : say("Ajustes", "Settings");
    holder = el("div", {}, state("loading"));
    open = null; watched = { iris: "", at: 0 };
    frame.page.append(holder);
    try { await paint(view, holder); } catch (e) { holder.replaceChildren(state("error", say("No se pudo leer tu Iris", "Your Iris could not be read"), e.message || "")); }
  }

  /** The device told something: only what changed is changed, under the finger that may be on a slider. */
  async function refresh(view) {
    if (!holder || !holder.isConnected) return false;
    try { await paint(view, holder); } catch (_) { /* what shows stays; the next notice reads again */ }
    return true;
  }

  shell.screen(NAME, { title: { es: "Iris", en: "Iris" }, render, refresh, live: [CONTRACT] });
})();
