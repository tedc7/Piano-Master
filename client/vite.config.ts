import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { defineConfig } from "vitest/config";
import { svelte } from "@sveltejs/vite-plugin-svelte";

/** This build's version (v0.62): the architecture's version and the git commit it is built from,
 *  "0.62+1a2b3c4", with ".dirty" when the tree has uncommitted changes. tools/deploy.sh works it
 *  out once (tools/build_version.py) and passes it in PIANO_BUILD_VERSION, so the app and the API
 *  of one deploy say the same; a build by hand works it out here the same way. */
function buildVersion(): string {
  if (process.env.PIANO_BUILD_VERSION) return process.env.PIANO_BUILD_VERSION;
  let arch = "0";
  try {
    arch = /^\*\*Version ([0-9.]+)\*\*/m.exec(readFileSync(new URL("../docs/architecture.md", import.meta.url), "utf8"))?.[1] ?? "0";
  } catch { /* no doc: a partial checkout */ }
  const git = (...args: string[]) => execFileSync("git", args, { cwd: new URL(".", import.meta.url), encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim();
  try {
    return `${arch}+${git("rev-parse", "--short=7", "HEAD")}${git("status", "--porcelain", "--untracked-files=no") ? ".dirty" : ""}`;
  } catch {
    return `${arch}+unknown`;
  }
}

// base "./": the build works from any folder on the piano server (currently /app/)
export default defineConfig({
  base: "./",
  plugins: [svelte()],
  define: { __APP_VERSION__: JSON.stringify(buildVersion()) },
  build: { target: "es2020", chunkSizeWarningLimit: 2000 },
  test: { include: ["tests/**/*.test.ts"] },
});
