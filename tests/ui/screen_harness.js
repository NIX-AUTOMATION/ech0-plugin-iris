/** Runs ui/screen.js without a browser (ech0_plugin.testing.run_screen). `steps`: what a person does on the page, each
 * [what, on what, with what]; answers the calls the page made and what it shows. */
"use strict";
const { Event, main, open, settle, tree } = require(process.env.ECH0_SCREEN_KIT);

main(async (spec, screenPath) => {
  const page = open({ lang: spec.lang });
  let given = spec.lists[0];
  page.give({ ech0: { call: page.answering({ "nix.iris@1 devices.list": () => given, "nix.iris@1 device.watch": {}, "nix.iris@1 device.do": {},
    "nix.iris@1 device.forget": {}, "nix.iris@1 device.set": (args) => ({ ...given.devices[0].settings, ...args }), ...spec.answers }),
    fileUrl: (contract, version, operation, args) => `/${operation}?turn=${args.turn}` } });
  page.load(screenPath);
  const frame = await page.draw("iris", spec.view || "");
  const glass = () => frame.page.querySelector("[data-iris-glass]");
  const button = (words) => frame.page.querySelectorAll("gr-button").find((b) => b.textContent === words);
  for (const [what, on, more] of spec.steps || []) {
    if (what === "key") glass().dispatchEvent(Object.assign(new Event("keydown"), { key: on, ...more }));
    else if (what === "press") button(on).click();
    else if (what === "leave") button(on).dispatchEvent(new Event("blur"));
    else if (what === "finger") {
      glass().rect = { left: 0, top: 0, width: 233, height: 233 };
      glass().dispatchEvent(Object.assign(new Event("pointerdown"), { clientX: on[0], clientY: on[1] }));
      glass().dispatchEvent(Object.assign(new Event("pointerup"), { clientX: more[0], clientY: more[1] }));
    } else if (what === "slider") { const s = frame.page.querySelector(`[data-iris-set=${on}]`); s.value = String(more); s.dispatchEvent(new Event("change")); }
    else if (what === "news") { given = spec.lists[on]; await page.screen("iris").refresh(spec.view || ""); }
    await settle();
  }
  const said = frame.page.querySelectorAll("*").flatMap((e) => ["heading", "label", "status-label"].map((name) => e.getAttribute(name)).filter(Boolean));
  return { calls: page.calls, title: frame.title, back: frame.back, words: [frame.page.textContent, ...said].join("\n"), page: tree(frame.page) };
});
