test("does not inject the AdSense library while CMP readiness is false", async () => {
  const dom = new JSDOM(`<!doctype html>
    <html><head></head>
    <body data-ads-eligible="true">
      <div id="jobsGrid"><article class="job-card"><span class="trust-official">Official source</span></article></div>
      <aside class="ad-slot" data-ad-slot="sarkari-mid" hidden><ins class="adsbygoogle"></ins></aside>
    </body></html>`, {
      runScripts: "dangerously",
      url: "https://gogocompany.in/sarkari-sarthi/"
    });
  const push = jest.fn();
  dom.window.adsbygoogle = { push };
  const script = dom.window.document.createElement("script");
  script.textContent = fs.readFileSync(ADS_SCRIPT, "utf8");
  dom.window.document.body.appendChild(script);
  await tick(dom.window);
  expect(dom.window.document.querySelector('script[src*="adsbygoogle.js?client="]')).toBeNull();
  expect(push).not.toHaveBeenCalled();
  dom.window.close();
});

/** @jest-environment node */
const fs = require("fs");
const path = require("path");
const { JSDOM } = require("jsdom");

const ADS_SCRIPT = path.join(__dirname, "..", "assets", "js", "ads.js");

function tick(window) {
  return new Promise(resolve => window.setTimeout(resolve, 0));
}

test("Sarkari listing waits for official cards, hides on empty results and does not double-push", async () => {
  const dom = new JSDOM(`<!doctype html>
    <html><head>
      <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-test"></script>
    </head>
    <body data-ads-eligible="true">
      <div id="jobsGrid"></div>
      <aside class="ad-slot" data-ad-slot="sarkari-mid" hidden>
        <ins class="adsbygoogle" style="display:block"></ins>
      </aside>
    </body></html>`, {
      runScripts: "dangerously",
      url: "https://gogocompany.in/sarkari-sarthi/"
    });

  const push = jest.fn();
  dom.window.adsbygoogle = { push };
  const source = fs.readFileSync(ADS_SCRIPT, "utf8").replace("cmpReady: false", "cmpReady: true");
  const script = dom.window.document.createElement("script");
  script.textContent = source;
  dom.window.document.body.appendChild(script);

  if (dom.window.document.readyState === "loading") {
    await new Promise(resolve => dom.window.document.addEventListener("DOMContentLoaded", resolve, { once: true }));
  } else {
    await tick(dom.window);
  }

  const grid = dom.window.document.querySelector("#jobsGrid");
  const slot = dom.window.document.querySelector(".ad-slot");
  const ins = slot.querySelector("ins.adsbygoogle");

  expect(slot.hidden).toBe(true);
  expect(push).not.toHaveBeenCalled();

  const card = dom.window.document.createElement("article");
  card.className = "job-card";
  card.innerHTML = '<span class="trust-official">Official source</span>';
  grid.appendChild(card);
  await tick(dom.window);

  expect(slot.hidden).toBe(false);
  expect(ins.getAttribute("data-ad-slot")).toBe("7200569170");
  expect(push).toHaveBeenCalledTimes(1);

  /* Simulate the AdSense library marking the unit as processed. */
  ins.setAttribute("data-adsbygoogle-status", "done");
  card.remove();
  await tick(dom.window);
  expect(slot.hidden).toBe(true);

  grid.appendChild(card);
  await tick(dom.window);
  expect(slot.hidden).toBe(false);
  expect(push).toHaveBeenCalledTimes(1);

  dom.window.close();
});

test("observes filters when the static verified fallback exists at first paint", async () => {
  const dom = new JSDOM(`<!doctype html>
    <html><head>
      <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-test"></script>
    </head>
    <body data-ads-eligible="true">
      <div id="jobsGrid">
        <article class="job-card" data-static-fallback="true">
          <span class="trust-official">Official source</span>
        </article>
      </div>
      <aside class="ad-slot" data-ad-slot="sarkari-mid" hidden>
        <ins class="adsbygoogle" style="display:block"></ins>
      </aside>
    </body></html>`, {
      runScripts: "dangerously",
      url: "https://gogocompany.in/sarkari-sarthi/"
    });

  const push = jest.fn();
  dom.window.adsbygoogle = { push };
  const source = fs.readFileSync(ADS_SCRIPT, "utf8").replace("cmpReady: false", "cmpReady: true");
  const script = dom.window.document.createElement("script");
  script.textContent = source;
  dom.window.document.body.appendChild(script);
  if (dom.window.document.readyState === "loading") {
    await new Promise(resolve => dom.window.document.addEventListener("DOMContentLoaded", resolve, { once: true }));
  } else {
    await tick(dom.window);
  }

  const grid = dom.window.document.querySelector("#jobsGrid");
  const slot = dom.window.document.querySelector(".ad-slot");
  const card = grid.querySelector(".job-card");
  const ins = slot.querySelector("ins.adsbygoogle");
  expect(slot.hidden).toBe(false);
  expect(push).toHaveBeenCalledTimes(1);

  ins.setAttribute("data-adsbygoogle-status", "done");
  card.remove();
  await tick(dom.window);
  expect(slot.hidden).toBe(true);

  grid.appendChild(card);
  await tick(dom.window);
  expect(slot.hidden).toBe(false);
  expect(push).toHaveBeenCalledTimes(1);

  dom.window.close();
});
