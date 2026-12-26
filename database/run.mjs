import postgres from "postgres";
import { readFileSync } from "node:fs";
import { seed } from "./seed/catalog.mjs";

if (!/^postgres(ql)?:\/\//.test(process.env.DATABASE_URL ?? "")) throw Error("PostgreSQL DATABASE_URL required");
const sql = postgres(process.env.DATABASE_URL, { max: 1, prepare: false });
try {
  if (process.argv[2] === "migrate") {
    await sql.unsafe(readFileSync(new URL("./migrations/001_phase2.sql", import.meta.url), "utf8"));
    console.log("Applied 001_phase2");
  } else if (process.argv[2] === "commerce") {
    await sql.unsafe(readFileSync(new URL("./migrations/002_commerce.sql", import.meta.url), "utf8"));
    console.log("Applied 002_commerce");
  } else if (process.argv[2] === "conversations") {
    await sql.unsafe(readFileSync(new URL("./migrations/003_conversations.sql", import.meta.url), "utf8"));
    console.log("Applied 003_conversations");
  } else if (process.argv[2] === "conversation-safety") {
    await sql.unsafe(readFileSync(new URL("./migrations/004_conversation_food_safety.sql", import.meta.url), "utf8"));
    console.log("Applied 004_conversation_food_safety");
  } else if (process.argv[2] === "seed") {
    await sql.begin(async tx => {
      await seed((query, params) => tx.unsafe(query, params));
    });
    console.log("Verified 120 restaurants and 3000 dishes");
  }
} catch (error) {
  console.error("Database operation failed", error.code ?? error.name);
  process.exitCode = 1;
} finally {
  await sql.end();
}
