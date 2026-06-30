import { chromium } from "playwright";

const pages = [
  ["overview", "/"],
  ["findings", "/findings"],
  ["sources", "/sources"],
  ["proxy-health", "/proxy-health"],
  ["watchlists", "/watchlists"],
  ["webhooks", "/webhooks"],
];

const browser = await chromium.launch();
const ctx = await browser.newContext({
  viewport: { width: 1440, height: 900 },
  deviceScaleFactor: 1,
});
const page = await ctx.newPage();
const errors = [];
page.on("console", (m) => {
  if (m.type() === "error") errors.push(m.text());
});
page.on("pageerror", (e) => errors.push("PAGEERROR: " + e.message));

for (const [name, path] of pages) {
  await page.goto("http://localhost:3000" + path, { waitUntil: "networkidle" });
  await page.waitForTimeout(1200); // let SWR + charts settle
  await page.screenshot({ path: `shots/${name}.png`, fullPage: true });
  console.log(`shot ${name} (${path})`);
}

// also a mobile shot of overview
await page.setViewportSize({ width: 390, height: 844 });
await page.goto("http://localhost:3000/", { waitUntil: "networkidle" });
await page.waitForTimeout(1000);
await page.screenshot({ path: "shots/overview-mobile.png", fullPage: true });
console.log("shot overview-mobile");

await browser.close();
console.log("\nConsole errors captured:", errors.length);
for (const e of errors.slice(0, 20)) console.log(" -", e);
