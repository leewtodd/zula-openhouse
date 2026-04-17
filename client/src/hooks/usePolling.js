import { useEffect, useRef } from 'react';

/**
 * Polls a given async function at a fixed interval.
 * - Fires an immediate fetch on mount (no waiting for the first tick).
 * - Pauses polling when the tab is hidden (document.visibilityState).
 * - Resumes polling with an immediate fetch when tab becomes visible.
 * - Cleans up interval + event listener on unmount.
 *
 * @param {() => Promise<void>} fetchFn - async function that performs the fetch and updates state
 * @param {number} intervalMs - polling interval in milliseconds
 * @param {Array} deps - dependency array; hook re-subscribes when deps change
 * @param {boolean} enabled - if false, polling is disabled entirely (default true)
 */
export default function usePolling(fetchFn, intervalMs, deps = [], enabled = true) {
  const intervalRef = useRef(null);
  const fetchFnRef = useRef(fetchFn);

  // Keep the latest fetchFn in a ref so the interval callback always calls the current one
  // without forcing a re-subscribe on every parent render.
  useEffect(() => {
    fetchFnRef.current = fetchFn;
  }, [fetchFn]);

  useEffect(() => {
    if (!enabled) return undefined;

    const runFetch = () => {
      fetchFnRef.current().catch(() => {
        // Swallow transient errors — next tick will retry.
      });
    };

    const start = () => {
      if (intervalRef.current !== null) return; // already running
      runFetch(); // immediate
      intervalRef.current = setInterval(runFetch, intervalMs);
    };

    const stop = () => {
      if (intervalRef.current !== null) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };

    const handleVisibility = () => {
      if (document.visibilityState === 'visible') {
        start();
      } else {
        stop();
      }
    };

    if (document.visibilityState === 'visible') {
      start();
    }

    document.addEventListener('visibilitychange', handleVisibility);

    return () => {
      stop();
      document.removeEventListener('visibilitychange', handleVisibility);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [intervalMs, enabled, ...deps]);
}
