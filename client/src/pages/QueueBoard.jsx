import { useState, useEffect } from 'react';
import { api } from '../api';
import { useToast } from '../context/ToastContext';
import ConfirmDialog from '../components/ConfirmDialog';
import LoadingSpinner from '../components/LoadingSpinner';

export default function QueueBoard() {
  const [stations, setStations] = useState([]);
  const [selectedStationId, setSelectedStationId] = useState(null);
  const [queueData, setQueueData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [confirmAction, setConfirmAction] = useState(null);
  const { showToast } = useToast();

  // Load stations on mount
  useEffect(() => {
    
    const fetchStations = async () => {
      try {
        const data = await api.get('/api/admin/stations');
        setStations(data.stations || []);
        // Select first active station
        const activeStation = (data.stations || []).find(
          (s) => s.is_active
        );
        if (activeStation) {
          setSelectedStationId(activeStation.id);
        }
      } catch (err) {
        showToast('Failed to load stations', 'error');
      }
    };

    fetchStations();
  }, [showToast]);

  // Load queue data when station changes
  useEffect(() => {
    if (!selectedStationId) return;

    const fetchQueue = async () => {
      try {
        const data = await api.get(`/api/admin/queue/${selectedStationId}`);
        setQueueData(data);
      } catch (err) {
        showToast('Failed to load queue', 'error');
      }
    };

    fetchQueue();
  }, [selectedStationId, showToast]);

  // Polling for queue updates
  useEffect(() => {
    if (!selectedStationId || loading) return;

    const pollQueue = async () => {
      try {
        const data = await api.get(`/api/admin/queue/${selectedStationId}`);
        setQueueData(data);
      } catch {
        // Silently ignore errors during polling
      }
    };

    const pollStations = async () => {
      try {
        const data = await api.get('/api/admin/stations');
        setStations(data.stations || []);
      } catch {
        // Silently ignore errors
      }
    };

    const queueInterval = setInterval(pollQueue, 5000);
    const stationInterval = setInterval(pollStations, 5000);

    return () => {
      clearInterval(queueInterval);
      clearInterval(stationInterval);
    };
  }, [selectedStationId, loading, showToast]);

  const getSelectedStation = () => {
    return stations.find((s) => s.id === selectedStationId);
  };

  const handleAction = async (action) => {
    if (loading) return;
    setLoading(true);

    try {
      let response;

      if (action === 'next' || action === 'finish') {
        response = await api.post(
          `/api/admin/queue/${selectedStationId}/next`
        );
        const completed = response.completed;
        const called = response.called;

        let message = '';
        if (completed && called) {
          message = `${completed.guest_name} finished, ${called.guest_name} called!`;
        } else if (completed && !called) {
          message = `${completed.guest_name} finished. No one else waiting.`;
        } else if (!completed && called) {
          message = `${called.guest_name}, you're up!`;
        } else {
          message = 'Queue is empty.';
        }
        showToast(message, 'success');
      } else if (action.type === 'start_demo') {
        response = await api.post(`/api/admin/queue/entry/${action.entryId}/status`, {
          new_status: 'IN_DEMO',
        });
        const entry = response.entry;
        showToast(`${entry.guest_name}'s demo is starting`, 'success');

        if (response.cascade_effects && response.cascade_effects.length > 0) {
          const stations = response.cascade_effects
            .map((e) => e.station_name)
            .join(', ');
          showToast(
            `${entry.guest_name} also queued for ${stations} — held until done`,
            'info'
          );
        }
      } else if (action.type === 'no_show') {
        response = await api.post(`/api/admin/queue/entry/${action.entryId}/status`, {
          new_status: 'NO_SHOW',
        });
        const entry = response.entry;
        showToast(`${entry.guest_name} marked as no-show`, 'info');
      }

      // Refresh queue
      const updated = await api.get(`/api/admin/queue/${selectedStationId}`);
      setQueueData(updated);
      setConfirmAction(null);
    } catch (err) {
      if (err.status === 409) {
        showToast(err.message || 'Action blocked', 'error');
      } else {
        showToast('Action failed', 'error');
      }
    } finally {
      setLoading(false);
    }
  };

  const currentDemo = queueData?.current_demo;
  const calledEntry = queueData?.called;
  const queueEntries = queueData?.queue || [];
  const waitingEntries = queueEntries.filter((e) => e.status === 'WAITING');
  const onHoldEntries = queueEntries.filter((e) => e.status === 'ON_HOLD');

  // Status and buttons logic
  const isInDemo = !!currentDemo;
  const isCalled = !!calledEntry;
  const hasWaiting = waitingEntries.length > 0;

  const getStatusBanner = () => {
    if (isInDemo) {
      const startedAt = new Date(currentDemo.started_at);
      const elapsedMinutes = Math.floor(
        (Date.now() - startedAt.getTime()) / (1000 * 60)
      );
      return (
        <div className="bg-teal text-white px-4 py-3 rounded-lg">
          Currently demoing: <strong>{currentDemo.guest_name}</strong> —{' '}
          {elapsedMinutes} min elapsed
        </div>
      );
    } else if (isCalled) {
      const calledAt = new Date(calledEntry.called_at);
      const minutesAgo = Math.floor(
        (Date.now() - calledAt.getTime()) / (1000 * 60)
      );
      return (
        <div className="bg-amber-100 text-amber-900 px-4 py-3 rounded-lg border border-amber-200">
          <strong>{calledEntry.guest_name}</strong> has been called ({minutesAgo}{' '}
          min ago)
        </div>
      );
    } else {
      return (
        <div className="bg-gray-100 text-ink-light px-4 py-3 rounded-lg">
          Ready for next guest
        </div>
      );
    }
  };

  const getActionButtons = () => {
    if (isInDemo && hasWaiting) {
      return (
        <button
          onClick={() =>
            setConfirmAction({
              action: 'next',
              title: `Complete ${currentDemo.guest_name}'s demo and call next guest?`,
              message: '',
            })
          }
          className="w-full sm:flex-1 py-3 px-6 rounded-lg font-medium text-base bg-teal text-white hover:bg-teal-mid transition-colors min-h-[48px]"
        >
          Complete & Call Next
        </button>
      );
    } else if (isInDemo && !hasWaiting) {
      return (
        <button
          onClick={() =>
            setConfirmAction({
              action: 'finish',
              title: `Finish ${currentDemo.guest_name}'s demo?`,
              message: '',
            })
          }
          className="w-full sm:flex-1 py-3 px-6 rounded-lg font-medium text-base bg-teal text-white hover:bg-teal-mid transition-colors min-h-[48px]"
        >
          Finish Demo
        </button>
      );
    } else if (isCalled) {
      return (
        <div className="flex gap-3">
          <button
            onClick={() =>
              handleAction({ type: 'start_demo', entryId: calledEntry.entry_id })
            }
            disabled={loading}
            className="flex-1 py-3 px-6 rounded-lg font-medium text-base bg-teal text-white hover:bg-teal-mid transition-colors min-h-[48px] disabled:opacity-50"
          >
            {loading ? <LoadingSpinner size="sm" /> : 'Start Demo'}
          </button>
          <button
            onClick={() =>
              handleAction({ type: 'no_show', entryId: calledEntry.entry_id })
            }
            disabled={loading}
            className="flex-1 py-3 px-6 rounded-lg font-medium text-base border-2 border-merlot text-merlot hover:bg-merlot-light transition-colors min-h-[48px] disabled:opacity-50"
          >
            {loading ? <LoadingSpinner size="sm" /> : 'No Show'}
          </button>
        </div>
      );
    } else if (hasWaiting) {
      return (
        <button
          onClick={() => handleAction('next')}
          disabled={loading}
          className="w-full sm:flex-1 py-3 px-6 rounded-lg font-medium text-base bg-teal text-white hover:bg-teal-mid transition-colors min-h-[48px] disabled:opacity-50 flex items-center justify-center gap-2"
        >
          {loading && <LoadingSpinner size="sm" />}
          Call Next
        </button>
      );
    } else {
      return (
        <button
          disabled
          className="w-full sm:flex-1 py-3 px-6 rounded-lg font-medium text-base bg-gray-200 text-gray-400 cursor-not-allowed min-h-[48px]"
        >
          No One Waiting
        </button>
      );
    }
  };

  return (
    <div className="min-h-screen bg-white">
      {/* Station Selector */}
      <div className="flex gap-2 overflow-x-auto pb-2 px-4 pt-4 border-b border-gray-200">
        {stations.map((station) => {
          const queueCount = station.queue_depth || 0;

          return (
            <button
              key={station.id}
              onClick={() => setSelectedStationId(station.id)}
              className={`px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition-colors ${
                selectedStationId === station.id
                  ? 'bg-teal text-white'
                  : 'bg-gray-100 text-ink-light hover:bg-gray-200'
              }`}
            >
              {station.name}
              <span
                className={`ml-1.5 inline-flex items-center justify-center w-5 h-5 text-xs rounded-full ${
                  selectedStationId === station.id
                    ? 'bg-white/20'
                    : 'bg-gray-200'
                }`}
              >
                {queueCount}
              </span>
            </button>
          );
        })}
      </div>

      {/* Queue View */}
      {selectedStationId && queueData && (
        <div className="px-4 py-4 max-w-2xl mx-auto">
          {/* Status Banner */}
          <div className="mb-4">{getStatusBanner()}</div>

          {/* Action Buttons */}
          <div className="mt-4 flex flex-col sm:flex-row gap-3">
            {getActionButtons()}
          </div>

          {/* Queue List */}
          <div className="mt-6">
            <h3 className="text-sm font-semibold text-ink-light uppercase tracking-wider mb-3">
              Waiting
            </h3>

            {waitingEntries.length > 0 ? (
              <div className="space-y-2">
                {waitingEntries.map((entry, idx) => (
                  <div
                    key={entry.entry_id}
                    className="flex items-center justify-between px-4 py-3 bg-white rounded-lg border border-gray-100"
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full bg-teal/10 text-teal text-sm font-semibold flex items-center justify-center">
                        #{idx + 1}
                      </div>
                      <span className="text-base font-medium text-ink">
                        {entry.guest_name}
                      </span>
                    </div>
                    <span className="text-sm text-ink-light">
                      {entry.waited_minutes} min
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-ink-light text-sm italic py-8 text-center">
                No one in queue
              </p>
            )}

            {/* On Hold entries */}
            {onHoldEntries.length > 0 && (
              <div className="mt-6 space-y-2">
                {onHoldEntries.map((entry) => (
                  <div
                    key={entry.entry_id}
                    className="flex items-center justify-between px-4 py-3 bg-white rounded-lg border border-gray-100 opacity-60 italic"
                  >
                    <div className="flex items-center gap-3">
                      <span className="text-base font-medium text-ink">
                        {entry.guest_name}
                      </span>
                      <span className="text-xs text-ink-light">
                        {entry.reason}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Confirmation Dialog */}
      {confirmAction && (
        <ConfirmDialog
          isOpen={true}
          title={confirmAction.title}
          message={confirmAction.message}
          confirmLabel="Confirm"
          cancelLabel="Cancel"
          onConfirm={() => handleAction(confirmAction.action)}
          onCancel={() => setConfirmAction(null)}
          loading={loading}
        />
      )}
    </div>
  );
}
