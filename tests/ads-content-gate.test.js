/** @jest-environment node */
const fs = require("fs");
const path = require("path");
const { JSDOM } = require("jsdom");

const ADS_SCRIPT = path.join(__dirname, "..", "assets", "js", "ads.js");

function tick(window) {
  return new Promise(resolve => window.setTimeout(resolve, 0));
}

test("does not inject the AdSense library while CMP readiness is false", async () => {
  const dom = new JSDOM(`<!doctype html><html><head></head><body></body></html>`, {
    runScripts: "dangerously",
    url: "https://gogocompany.in/sarkari-sarthi/"
  });
  const push = jest.fn();
  dom.window.adsbygoogle = { push };
  const script = dom.window.document.createElement("script");
  script.textContent = fs.readFileSync(ADS_SCRIPT, "utf8");
  dom.window.document.body.appendChild(script);
  await tick(dom.window);
  expect(dom.window.document.getElementById("sarkari-adsense-lib")).toBeNull();
  expect(push).not.toHaveBeenCalled();
  dom.window.close();
});

test("does not request ads when no placements are configured, even if CMP is ready", async () => {
  const dom = new JSDOM(`<!doctype html><html><head></head><body data-ads-eligible="true">
    <div class="job-card">Official source verified</div>
    <aside class="ad-slot" data-ad-slot="sarkari-mid" hidden><ins class="adsbygoogle"></ins></aside>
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
  await tick(dom.window);
  expect(dom.window.document.getElementById("sarkari-adsense-lib")).toBeNull();
  expect(dom.window.document.querySelector(".ad-slot").hidden).toBe(true);
  expect(push).not.toHaveBeenCalled();
  dom.window.close();
});
