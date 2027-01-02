import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  // Le proxy garde les requêtes sur la même origine que React.
  const target = loadEnv(mode, "..").VITE_API_URL || "http://127.0.0.1:8000";
  const proxy = { "/api": { target, rewrite: path => path.slice(4) } };
  return { server: { proxy }, preview: { proxy } };
});
