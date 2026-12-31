import { useEffect, useRef } from "react";

/** Refreshes the active module's read data without reloading the browser.
 * Pauses while the tab is hidden, a dialog is open, or the user is editing a field.
 */
export function useAutoRefresh(refresh: () => void | Promise<void>, intervalMs = 5000) {
  const refreshRef = useRef(refresh);
  const runningRef = useRef(false);

  useEffect(() => {
    refreshRef.current = refresh;
  }, [refresh]);

  useEffect(() => {
    const timer = window.setInterval(async () => {
      if (document.visibilityState !== "visible" || runningRef.current) return;
      if (document.querySelector('[role="dialog"], dialog[open]')) return;
      const active = document.activeElement;
      if (active instanceof HTMLElement && (
        active.isContentEditable ||
        active.matches("input, textarea, select")
      )) return;

      runningRef.current = true;
      try {
        await refreshRef.current();
      } catch (error) {
        // A transient refresh failure must not interrupt the user's work.
        console.debug("IOFT CRM background refresh skipped after request failure.", error);
      } finally {
        runningRef.current = false;
      }
    }, intervalMs);

    return () => window.clearInterval(timer);
  }, [intervalMs]);
}
