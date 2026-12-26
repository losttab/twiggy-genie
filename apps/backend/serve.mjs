import { spawnSync } from "node:child_process";

const python = process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python";
const args = ["-m", "uvicorn", "app.main:app", "--host", process.env.API_HOST || "127.0.0.1", "--port", process.env.PORT || "8000"];
if (process.argv.includes("--reload")) args.push("--reload", "--reload-dir", "app");
const result = spawnSync(python, args, { stdio: "inherit" });
if (result.error) throw result.error;
process.exitCode = result.status ?? 1;
