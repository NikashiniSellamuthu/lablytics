/**
 * Detects whether the frontend should run in browser-only Static Demo Mode
 * (zero backend, zero environment variables required, 100% synthetic data in localStorage).
 *
 * Rules:
 * - VITE_DEMO_MODE=true  -> always demo mode
 * - VITE_DEMO_MODE=false -> always real backend API
 * - VITE_API_BASE_URL set (Docker / full-stack deploy) -> real backend API
 * - localhost / 127.0.0.1 (local Vite dev / Vitest) -> real backend API proxy
 * - Any other static host with no env vars (e.g., Render Static Site) -> auto demo mode
 */
export function isDemoMode(): boolean {
  if (import.meta.env.VITE_DEMO_MODE === "true") return true;
  if (import.meta.env.VITE_DEMO_MODE === "false") return false;
  if (import.meta.env.VITE_API_BASE_URL) return false;
  if (typeof window === "undefined") return false;
  const host = window.location.hostname;
  if (host === "localhost" || host === "127.0.0.1") return false;
  return true;
}
