export function validatePublicKey(key) {
  if (!key || /^sb_publishable_[\w-]+$/.test(key)) return;
  try {
    const segments = key.split(".");
    if (segments.length === 3 &&
        JSON.parse(Buffer.from(segments[1], "base64url").toString("utf8")).role === "anon") return;
  } catch { /* Only a publishable or legacy anon key may be bundled. */ }
  throw new Error("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY must be a Supabase publishable or anon key.");
}

validatePublicKey(process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY);

export default {
  devIndicators: false,
  async rewrites() {
    const backend = (process.env.API_ORIGIN || "http://127.0.0.1:8000").replace(/\/$/, "");
    return ["/api/profile", "/api/cart", "/api/restaurants/:id/menu", "/api/orders/:id",
      "/api/genie", "/api/genie/conversations", "/api/genie/conversations/:path*"]
      .map(source => ({ source, destination: backend + source }));
  }
};
