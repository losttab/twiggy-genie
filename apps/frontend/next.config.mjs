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

export function validateApiOrigin(value) {
  const url = new URL(value);
  const loopback = ["localhost", "127.0.0.1", "[::1]"].includes(url.hostname);
  if ((url.protocol !== "https:" && !(url.protocol === "http:" && loopback)) ||
      url.username || url.password || url.search || url.hash || url.pathname !== "/") {
    throw new Error("API_ORIGIN must be an HTTPS origin or local development origin");
  }
  return url.origin;
}

export default {
  devIndicators: false,
  async rewrites() {
    const backend = validateApiOrigin(process.env.API_ORIGIN || "http://127.0.0.1:8000");
    return ["/api/profile", "/api/cart", "/api/restaurants/:id/menu", "/api/orders/:id",
      "/api/genie", "/api/genie/conversations", "/api/genie/conversations/:path*"]
      .map(source => ({ source, destination: backend + source }));
  }
};
