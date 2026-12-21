export default {
  async rewrites() {
    const backend = process.env.API_ORIGIN || "http://127.0.0.1:4000";
    return [{ source: "/api/profile", destination: backend + "/api/profile" }];
  }
};
