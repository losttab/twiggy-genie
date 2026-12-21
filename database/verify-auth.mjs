// Run only against a migrated development project. Remove only users created here.
import { once } from "node:events";
import { randomBytes, randomUUID } from "node:crypto";
import { app } from "../apps/backend/src/app.ts";
import { client } from "../apps/backend/src/services/supabase.ts";

const admin = client(undefined, true).auth.admin;
const ids = new Set();
const server = app.listen(0, "127.0.0.1");
let step = "startup";
try {
  await once(server,"listening");
  const base = "http://127.0.0.1:" + server.address().port + "/api/";
  const profile = { city:"Mumbai", diet:"eggetarian", allergens:["peanut"], budget:500 };
  step = "signup confirmation";
  const credentials = {email: "check-" + randomUUID() + "@example.com", password: randomBytes(32).toString("hex")};
  // Confirm a generated signup link without sending mail to an external address.
  const created = await admin.generateLink({type:"signup", ...credentials});
  if (!created.data.user) throw Error();
  ids.add(created.data.user.id);
  const confirmed = await client().auth.verifyOtp({
    type:"signup", token_hash:created.data.properties.hashed_token
  });
  if (confirmed.data.user?.id !== created.data.user.id) throw Error();
  step = "password login";
  const auth = client().auth;
  const login = await auth.signInWithPassword(credentials);
  if (!login.data.session) throw Error();
  step = "session refresh";
  if (!(await auth.refreshSession()).data.session) throw Error();
  step = "logout";
  if ((await auth.signOut()).error || (await auth.getSession()).data.session) throw Error();

  console.log("Verified signup confirmation, password login, session refresh and logout");
  const authOnly = process.argv.includes("--auth-only");
  let firstUser;
  for (let i=0; !authOnly && i<2; i++) {
    step = "eval token";
    const response = await fetch(base+"eval/token", {
      method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(profile)
    });
    const {token} = await response.json();
    if (!token) throw Error();
    const {data:{user}} = await client(token).auth.getUser(token);
    if (!user || ids.has(user.id) || !user.email?.startsWith("eval-")) throw Error();
    ids.add(user.id);
    step = "profile isolation";
    const {data} = await client(token).from("profiles").select("user_id");
    if (data?.length !== 1 || data[0].user_id !== user.id) throw Error();
    const headers = {Authorization:"Bearer "+token,"Content-Type":"application/json"};
    const initial = await (await fetch(base+"profile",{headers})).json();
    if (initial?.address !== null || initial.city !== profile.city || initial.diet !== profile.diet ||
        initial.budget !== profile.budget || initial.allergens.join() !== "peanut") throw Error();
    if (firstUser) {
      step = "cross-user update denial";
      const attempted = await client(token).from("profiles").update({budget:1})
        .eq("user_id",firstUser).select("user_id");
      if (attempted.error || attempted.data.length !== 0) throw Error();
    }
    firstUser ??= user.id;
    step = "profile save";
    const saved = await fetch(base+"profile",{headers,method:"PUT",body:JSON.stringify({...profile,address:"Test "+i})});
    const read = await fetch(base+"profile",{headers});
    if (!saved.ok || (await read.json()).address !== "Test "+i) throw Error();
  }
  if (!authOnly) {
    step = "invalid bearer rejection";
    const denied = await fetch(base+"profile",{headers:{Authorization:"Bearer invalid"}});
    if (denied.status !== 401) throw Error();
    console.log("Verified two eval tokens, isolated reads and writes, and invalid bearer rejection");
  }
} catch {
  console.error("Verification failed at", step);
  process.exitCode = 1;
} finally {
  await server[Symbol.asyncDispose]();
  for (const id of ids) {
    if ((await admin.deleteUser(id)).error) {
      console.error("Test account cleanup failed");
      process.exitCode = 1;
    }
  }
}
