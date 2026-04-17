import { useState, useCallback } from 'react';
import { useLocation, Navigate } from 'react-router-dom';
import { api } from '../api';
import usePolling from '../hooks/usePolling';

function ordinal(n) {
  if (n === null || n === undefined) return '—';
  const s = ['th', 'st', 'nd', 'rd'];
  const v = n % 100;
  return n + (s[(v - 20) % 10] || s[v] || s[0]);
}

export default function Confirmation() {
  const location = useLocation();
  const registration = location.state?.guest;

  const guestId = registration?.guest?.id;
  const firstName = registration?.guest?.first_name || '';

  // Seed with the registration response so we render something instantly.
  const [queueEntries, setQueueEntries] = useState(
    registration?.queue_entries || []
  );

  const fetchStatus = useCallback(async () => {
    if (!guestId) return;
    const data = await api.get(`/api/queue/status/${guestId}`);
    if (Array.isArray(data?.queue_entries)) {
      setQueueEntries(data.queue_entries);
    }
  }, [guestId]);

  usePolling(fetchStatus, 5000, [guestId], Boolean(guestId));

  if (!registration) {
    return <Navigate to="/" replace />;
  }

  // Hide NO_SHOW rows entirely; group CALLED separately so its banner sits at the top.
  const visibleEntries = queueEntries.filter((e) => e.status !== 'NO_SHOW');
  const calledEntries = visibleEntries.filter((e) => e.status === 'CALLED');
  const otherEntries = visibleEntries.filter((e) => e.status !== 'CALLED');

  return (
    <div className="min-h-screen bg-ivory flex items-center justify-center p-4">
      <div className="w-full max-w-[480px]">
        <div className="bg-white rounded-2xl shadow-sm p-8 md:p-12">
          {/* Logo */}
          <h1 className="font-display tracking-[0.3em] text-3xl font-light text-teal text-center mb-1">
            ZULA
          </h1>
          <p className="text-[10px] tracking-[0.35em] text-ink-light text-center uppercase mb-8">
            MODERN MEDSPA
          </p>

          {/* Headline */}
          <h2 className="font-display text-3xl font-light text-ink text-center mb-3">
            You're in, {firstName}!
          </h2>

          {/* Raffle reinforcement */}
          <p className="text-sm text-ink-light text-center mb-8">
            You're entered to win our raffle prizes!
          </p>

          {/* CALLED banner(s) — prominent, top of demo list */}
          {calledEntries.map((entry, idx) => (
            <div
              key={`called-${idx}`}
              className="bg-merlot text-white rounded-xl p-6 my-3 text-center animate-pulse"
            >
              <div className="text-sm font-medium uppercase tracking-[0.3em] opacity-90">
                You're up!
              </div>
              <div className="text-3xl font-display mt-2">
                Head to {entry.station_name}
              </div>
            </div>
          ))}

          {visibleEntries.length > 0 ? (
            <>
              {/* Divider + header */}
              <div className="flex items-center gap-3 mb-4 mt-4">
                <div className="flex-1 h-px bg-ivory-dark" />
                <span className="text-xs tracking-[0.3em] uppercase text-ink-light">
                  Your Demos
                </span>
                <div className="flex-1 h-px bg-ivory-dark" />
              </div>

              {/* Non-CALLED entries */}
              <ul className="space-y-3 mb-6">
                {otherEntries.map((entry, idx) => {
                  if (entry.status === 'IN_DEMO') {
                    return (
                      <li
                        key={idx}
                        className="flex items-center justify-between py-2 border-b border-ivory-dark last:border-b-0"
                      >
                        <span className="text-base text-ink font-medium">
                          {entry.station_name}
                        </span>
                        <span className="text-sm text-ink-light italic">
                          In your demo now
                        </span>
                      </li>
                    );
                  }
                  if (entry.status === 'COMPLETED') {
                    return (
                      <li
                        key={idx}
                        className="flex items-center justify-between py-2 border-b border-ivory-dark last:border-b-0 opacity-50"
                      >
                        <span className="text-base text-ink line-through">
                          {entry.station_name}
                        </span>
                        <span className="text-sm text-teal">
                          ✓ Demo complete
                        </span>
                      </li>
                    );
                  }
                  // WAITING and ON_HOLD render identically (ON_HOLD is internal)
                  return (
                    <li
                      key={idx}
                      className="flex items-center justify-between py-2 border-b border-ivory-dark last:border-b-0"
                    >
                      <span className="text-base text-ink font-medium">
                        {entry.station_name}
                      </span>
                      <span className="text-sm text-teal font-medium">
                        {ordinal(entry.position_in_queue)} • ~{entry.estimated_wait_minutes ?? 0} min
                      </span>
                    </li>
                  );
                })}
              </ul>

              <p className="text-sm text-ink-light text-center mt-4">
                See you soon!
              </p>
            </>
          ) : (
            <p className="text-base text-ink-light text-center italic py-4">
              Explore the spa and enjoy the event! We'll be in touch.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
