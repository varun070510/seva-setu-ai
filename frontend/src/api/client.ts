import axios from "axios";

// In Vite dev mode, connect directly to backend port 8000 on 127.0.0.1 so
// browser requests bypass Vite's Node proxy (which hits EPERM in sandbox) and
// avoid macOS localhost IPv6 ::1 vs IPv4 127.0.0.1 mismatches.
const devHost =
  typeof window !== "undefined"
    ? window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1"
      ? "127.0.0.1"
      : window.location.hostname
    : "127.0.0.1";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.DEV && typeof window !== "undefined"
    ? `${window.location.protocol}//${devHost}:8000`
    : "");

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("sevasetu_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401) {
      // Clear stale token if expired
      const hadToken = Boolean(localStorage.getItem("sevasetu_token"));
      if (hadToken) {
        localStorage.removeItem("sevasetu_token");
      }
    }
    return Promise.reject(error);
  }
);
