#!/usr/bin/env node
// Fails when the backend API key or backend URL appears in anything sent to the browser:
// client JavaScript and CSS (.next/static) and prerendered HTML/RSC payloads (.next/server/app).
// Run after `pnpm build`. Values come from the environment or .env.local / .env.
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

function readEnvFile(file) {
  if (!existsSync(file)) return {};
  const values = {};
  for (const line of readFileSync(file, "utf8").split("\n")) {
    const match = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/);
    if (match) values[match[1]] = match[2].replace(/^["']|["']$/g, "");
  }
  return values;
}

const env = { ...readEnvFile(".env"), ...readEnvFile(".env.local"), ...process.env };
const secrets = ["BACKEND_API_KEY", "BACKEND_API_URL"]
  .map((name) => ({ name, value: env[name] }))
  .filter((s) => s.value);

if (secrets.length === 0) {
  console.error("check:secrets: BACKEND_API_KEY / BACKEND_API_URL are not set; nothing to check.");
  process.exit(1);
}
if (!existsSync(".next/static")) {
  console.error("check:secrets: .next/static not found. Run `pnpm build` first.");
  process.exit(1);
}

function* files(dir) {
  for (const entry of readdirSync(dir)) {
    const path = join(dir, entry);
    if (statSync(path).isDirectory()) yield* files(path);
    else yield path;
  }
}

const roots = [".next/static", ".next/server/app"].filter(existsSync);
const browserFile = (path) =>
  path.startsWith(".next/static") || /\.(html|rsc|txt|json)$/.test(path);

let scanned = 0;
const leaks = [];
for (const root of roots) {
  for (const path of files(root)) {
    if (!browserFile(path)) continue;
    scanned += 1;
    const content = readFileSync(path, "utf8");
    for (const { name, value } of secrets) {
      if (content.includes(value)) leaks.push(`${path}: contains ${name}`);
    }
  }
}

if (leaks.length > 0) {
  console.error(`check:secrets: FAILED\n  ${leaks.join("\n  ")}`);
  process.exit(1);
}
console.log(
  `check:secrets: OK (${scanned} browser-facing files scanned for ${secrets.map((s) => s.name).join(", ")})`,
);
