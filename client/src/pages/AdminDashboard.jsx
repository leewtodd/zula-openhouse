import { useState, useEffect, useCallback, useRef } from 'react';
import { api } from '../api';
import { useToast } from '../context/ToastContext';
import ConfirmDialog from '../components/ConfirmDialog';
import LoadingSpinner from '../components/LoadingSpinner';

function formatPhone(phone) {
  if (!phone) return '';
  const digits = phone.replace(/\D/g, '');
  if (digits.length === 10) {
    return `(${digits.slice(0, 3)}) ${digits.slice(3, 6)}-${digits.slice(6)}`;
  }
  return phone;
}

export default function AdminDashboard() {
  // Stats Panel
  const [stats, setStats] = useState(null);
  const [statsLoading, setStatsLoading] = useState(false);
  const isInitialStatsLoad = useRef(true);

  // Guest Management
  const [guests, setGuests] = useState([]);
  const [guestSearch, setGuestSearch] = useState('');
  const [guestSearchTimeout, setGuestSearchTimeout] = useState(null);
  const [editingGuestId, setEditingGuestId] = useState(null);
  const [editGuestData, setEditGuestData] = useState({});
  const [queueDropdownGuestId, setQueueDropdownGuestId] = useState(null);
  const [showRegisterModal, setShowRegisterModal] = useState(false);
  const [registrationFormData, setRegistrationFormData] = useState({
    first_name: '',
    last_name: '',
    email: '',
    phone: '',
    referral_source: '',
    email_consent: false,
    is_existing_client: false,
    brought_friend: false,
  });
  const [selectedInterestsForReg, setSelectedInterestsForReg] = useState([]);

  // Interest Management
  const [interests, setInterests] = useState([]);
  const [editingInterestId, setEditingInterestId] = useState(null);
  const [editInterestData, setEditInterestData] = useState({});
  const [showAddInterest, setShowAddInterest] = useState(false);
  const [newInterestData, setNewInterestData] = useState({
    label: '',
    description: '',
    station_id: null,
    display_order: 0,
  });

  // Station Management
  const [stations, setStations] = useState([]);
  const [editingStationId, setEditingStationId] = useState(null);
  const [editStationData, setEditStationData] = useState({});
  const [showAddStation, setShowAddStation] = useState(false);
  const [newStationData, setNewStationData] = useState({
    name: '',
    description: '',
    estimated_demo_minutes: 15,
    is_active: true,
    display_order: 0,
  });

  // Collapsible panels
  const [expandedPanels, setExpandedPanels] = useState({
    stats: true,
    guests: true,
    interests: false,
    stations: false,
  });

  const { showToast } = useToast();
  const [confirmAction, setConfirmAction] = useState(null);

  // Load stats
  const loadStats = useCallback(async () => {
    if (isInitialStatsLoad.current) {
      setStatsLoading(true);
    }
    try {
      const data = await api.get('/api/admin/stats');
      setStats(data);
    } catch (err) {
      showToast('Failed to load stats', 'error');
    } finally {
      setStatsLoading(false);
      isInitialStatsLoad.current = false;
    }
  }, [showToast]);

  // Load guests
  const loadGuests = useCallback(async (search = '') => {
    try {
      const url = search ? `/api/admin/guests?search=${search}` : '/api/admin/guests';
      const data = await api.get(url);
      setGuests(data.guests || []);
    } catch (err) {
      showToast('Failed to load guests', 'error');
    }
  }, [showToast]);

  // Load interests
  const loadInterests = useCallback(async () => {
    try {
      const data = await api.get('/api/admin/interests');
      setInterests(data.interests || []);
    } catch (err) {
      showToast('Failed to load interests', 'error');
    }
  }, [showToast]);

  // Load stations
  const loadStations = useCallback(async () => {
    try {
      const data = await api.get('/api/admin/stations');
      setStations(data.stations || []);
    } catch (err) {
      showToast('Failed to load stations', 'error');
    }
  }, [showToast]);

  // Initial loads
  useEffect(() => {
    loadStats();
    loadGuests();
    loadInterests();
    loadStations();

    // Refresh stats every 30 seconds
    const statsInterval = setInterval(loadStats, 30000);
    return () => clearInterval(statsInterval);
  }, [loadStats, loadGuests, loadInterests, loadStations]);

  // Guest search with debounce
  const handleGuestSearch = (value) => {
    setGuestSearch(value);
    if (guestSearchTimeout) clearTimeout(guestSearchTimeout);

    const timeout = setTimeout(() => {
      loadGuests(value);
    }, 300);

    setGuestSearchTimeout(timeout);
  };

  // Export CSV
  const handleExport = async () => {
    try {
      const result = await api.get('/api/admin/export');
      if (result.blob) {
        const url = URL.createObjectURL(result.blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = result.filename;
        a.click();
        URL.revokeObjectURL(url);
        showToast('CSV exported successfully', 'success');
      }
    } catch (err) {
      showToast('Export failed', 'error');
    }
  };

  // Guest Management Handlers
  const handleEditGuest = (guest) => {
    setEditingGuestId(guest.id);
    setQueueDropdownGuestId(null);
    setEditGuestData({
      first_name: guest.first_name,
      last_name: guest.last_name,
      email: guest.email,
      phone: guest.phone || '',
      is_existing_client: !!guest.is_existing_client,
      brought_friend: !!guest.brought_friend,
    });
  };

  const handleSaveGuest = async () => {
    try {
      await api.put(`/api/admin/guests/${editingGuestId}`, editGuestData);
      showToast('Guest updated successfully', 'success');
      setEditingGuestId(null);
      loadGuests(guestSearch);
    } catch (err) {
      if (err.status === 409) {
        showToast('Email already in use', 'error');
      } else {
        showToast('Update failed', 'error');
      }
    }
  };

  const handleAddGuestToQueue = async (guestId, stationId) => {
    try {
      await api.post(`/api/admin/guests/${guestId}/add-to-queue`, {
        station_id: stationId,
      });
      showToast('Guest added to queue', 'success');
      setQueueDropdownGuestId(null);
      loadGuests(guestSearch);
    } catch (err) {
      if (err.status === 409) {
        showToast('Already queued for this station', 'error');
      } else {
        showToast('Failed to add to queue', 'error');
      }
    }
  };

  const handleManualRegistration = async () => {
    if (!registrationFormData.first_name || !registrationFormData.last_name || !registrationFormData.email) {
      showToast('Please fill in required fields', 'error');
      return;
    }

    try {
      await api.post('/api/admin/guests', {
        ...registrationFormData,
        interest_ids: selectedInterestsForReg,
      });
      showToast('Guest registered successfully', 'success');
      setShowRegisterModal(false);
      setRegistrationFormData({
        first_name: '',
        last_name: '',
        email: '',
        phone: '',
        referral_source: '',
        email_consent: false,
        is_existing_client: false,
        brought_friend: false,
      });
      setSelectedInterestsForReg([]);
      loadGuests(guestSearch);
    } catch (err) {
      showToast('Registration failed', 'error');
    }
  };

  // Interest Management Handlers
  const handleSaveInterest = async () => {
    try {
      if (editingInterestId) {
        await api.put(`/api/admin/interests/${editingInterestId}`, editInterestData);
        showToast('Interest updated', 'success');
      } else {
        await api.post('/api/admin/interests', newInterestData);
        showToast('Interest created', 'success');
        setShowAddInterest(false);
        setNewInterestData({
          label: '',
          description: '',
          station_id: null,
          display_order: 0,
        });
      }
      setEditingInterestId(null);
      loadInterests();
    } catch (err) {
      showToast('Failed to save interest', 'error');
    }
  };

  const handleDeleteInterest = async (id, label) => {
    setConfirmAction({
      type: 'delete_interest',
      id,
      label,
    });
  };

  // Station Management Handlers
  const handleSaveStation = async () => {
    try {
      if (editingStationId) {
        await api.put(`/api/admin/stations/${editingStationId}`, editStationData);
        showToast('Station updated', 'success');
      } else {
        await api.post('/api/admin/stations', newStationData);
        showToast('Station created', 'success');
        setShowAddStation(false);
        setNewStationData({
          name: '',
          description: '',
          estimated_demo_minutes: 15,
          is_active: true,
          display_order: 0,
        });
      }
      setEditingStationId(null);
      loadStations();
    } catch (err) {
      showToast('Failed to save station', 'error');
    }
  };

  const handleDeleteStation = async (id, name) => {
    setConfirmAction({
      type: 'delete_station',
      id,
      name,
    });
  };

  const handleToggleStationActive = async (station) => {
    try {
      await api.put(`/api/admin/stations/${station.id}`, {
        is_active: !station.is_active,
      });
      loadStations();
    } catch (err) {
      showToast('Failed to update station', 'error');
    }
  };

  // Execute confirm actions
  const executeConfirmAction = async () => {
    try {
      if (confirmAction.type === 'delete_interest') {
        await api.del(`/api/admin/interests/${confirmAction.id}`);
        showToast('Interest deleted', 'success');
        loadInterests();
      } else if (confirmAction.type === 'delete_station') {
        await api.del(`/api/admin/stations/${confirmAction.id}`);
        showToast('Station deleted', 'success');
        loadStations();
      }
    } catch (err) {
      if (err.status === 409) {
        showToast(err.message || 'Cannot delete: active queue entries exist', 'error');
      } else {
        showToast('Delete failed', 'error');
      }
    } finally {
      setConfirmAction(null);
    }
  };

  const togglePanel = (panel) => {
    setExpandedPanels((prev) => ({
      ...prev,
      [panel]: !prev[panel],
    }));
  };

  return (
    <div className="min-h-screen bg-white py-6">
      {/* Guest Management Panel */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-6">
        <button
          onClick={() => togglePanel('guests')}
          className="w-full flex items-center justify-between"
        >
          <h2 className="text-lg font-semibold text-ink">Guest Management</h2>
          <span>{expandedPanels.guests ? '▼' : '▶'}</span>
        </button>

        {expandedPanels.guests && (
          <div className="mt-4">
            {/* Search and Register button */}
            <div className="flex gap-3 mb-4">
              <input
                type="text"
                placeholder="Search by name or email..."
                value={guestSearch}
                onChange={(e) => handleGuestSearch(e.target.value)}
                className="flex-1 px-4 py-2.5 border border-gray-200 rounded-lg text-sm"
              />
              <button
                onClick={() => setShowRegisterModal(true)}
                className="px-4 py-2.5 bg-teal text-white rounded-lg text-sm font-medium hover:bg-teal-mid"
              >
                Register Guest
              </button>
            </div>

            {/* Guest list */}
            <div className="space-y-0">
              {guests.length > 0 ? (
                guests.map((guest) => (
                  <div key={guest.id}>
                    {editingGuestId === guest.id ? (
                      // Edit mode
                      <div className="py-2 border-b border-gray-100 space-y-3">
                        <input
                          type="text"
                          placeholder="First Name"
                          value={editGuestData.first_name}
                          onChange={(e) =>
                            setEditGuestData({
                              ...editGuestData,
                              first_name: e.target.value,
                            })
                          }
                          className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                        />
                        <input
                          type="text"
                          placeholder="Last Name"
                          value={editGuestData.last_name}
                          onChange={(e) =>
                            setEditGuestData({
                              ...editGuestData,
                              last_name: e.target.value,
                            })
                          }
                          className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                        />
                        <input
                          type="email"
                          placeholder="Email"
                          value={editGuestData.email}
                          onChange={(e) =>
                            setEditGuestData({
                              ...editGuestData,
                              email: e.target.value,
                            })
                          }
                          className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                        />
                        <input
                          type="tel"
                          placeholder="Phone"
                          value={editGuestData.phone}
                          onChange={(e) =>
                            setEditGuestData({
                              ...editGuestData,
                              phone: e.target.value,
                            })
                          }
                          className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                        />
                        <label className="flex items-center gap-2 text-sm text-ink">
                          <input
                            type="checkbox"
                            checked={!!editGuestData.is_existing_client}
                            onChange={(e) =>
                              setEditGuestData({
                                ...editGuestData,
                                is_existing_client: e.target.checked,
                              })
                            }
                            className="w-4 h-4 rounded"
                          />
                          Existing Zula client
                        </label>
                        <label className="flex items-center gap-2 text-sm text-ink">
                          <input
                            type="checkbox"
                            checked={!!editGuestData.brought_friend}
                            onChange={(e) =>
                              setEditGuestData({
                                ...editGuestData,
                                brought_friend: e.target.checked,
                              })
                            }
                            className="w-4 h-4 rounded"
                          />
                          Brought a friend
                        </label>
                        <div className="flex gap-2">
                          <button
                            onClick={handleSaveGuest}
                            className="flex-1 px-3 py-2 bg-teal text-white text-sm rounded font-medium hover:bg-teal-mid"
                          >
                            Save
                          </button>
                          <button
                            onClick={() => setEditingGuestId(null)}
                            className="flex-1 px-3 py-2 border border-gray-300 text-sm rounded"
                          >
                            Cancel
                          </button>
                        </div>
                      </div>
                    ) : (
                      // View mode — compact single-line row
                      <div className="flex items-center justify-between py-2 border-b border-gray-100">
                        <span className="text-sm font-medium">
                          {guest.first_name} {guest.last_name}
                        </span>
                        <div className="flex items-center gap-2 relative">
                          <button
                            onClick={() => handleEditGuest(guest)}
                            className="text-teal text-sm font-medium hover:text-teal-mid"
                          >
                            Edit
                          </button>
                          <button
                            onClick={() => {
                              setEditingGuestId(null);
                              setQueueDropdownGuestId(
                                queueDropdownGuestId === guest.id ? null : guest.id
                              );
                            }}
                            className="text-teal text-sm font-medium hover:text-teal-mid"
                          >
                            Add to Queue
                          </button>
                          {queueDropdownGuestId === guest.id && (() => {
                            const availableStations = stations.filter(
                              (s) => s.is_active && !guest.queued_station_ids?.includes(s.id)
                            );
                            return (
                              <div className="absolute right-0 mt-1 bg-white border border-gray-200 rounded-lg shadow-lg z-10 min-w-[200px] top-full">
                                {availableStations.length > 0 ? (
                                  availableStations.map((station) => (
                                    <div
                                      key={station.id}
                                      onClick={() => handleAddGuestToQueue(guest.id, station.id)}
                                      className="px-4 py-2 text-sm hover:bg-gray-50 cursor-pointer"
                                    >
                                      {station.name}
                                    </div>
                                  ))
                                ) : (
                                  <div className="px-4 py-2 text-sm text-ink-light">
                                    Already in all queues
                                  </div>
                                )}
                              </div>
                            );
                          })()}
                        </div>
                      </div>
                    )}
                  </div>
                ))
              ) : (
                <p className="text-sm text-ink-light text-center py-4">
                  No guests found
                </p>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Stats Panel */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-6">
        <button
          onClick={() => togglePanel('stats')}
          className="w-full flex items-center justify-between"
        >
          <h2 className="text-lg font-semibold text-ink">Stats</h2>
          <span>{expandedPanels.stats ? '▼' : '▶'}</span>
        </button>

        {expandedPanels.stats && (
          <div className="mt-4">
            {statsLoading ? (
              <LoadingSpinner />
            ) : stats ? (
              <div>
                {/* Hero numbers */}
                <div className="grid grid-cols-2 gap-4 mb-6">
                  <div className="bg-gray-50 rounded-xl p-4 text-center">
                    <div className="text-4xl font-bold text-teal">
                      {stats.total_registrations || 0}
                    </div>
                    <div className="text-sm text-ink-light">Total Guests</div>
                  </div>
                  <div className="bg-gray-50 rounded-xl p-4 text-center">
                    <div className="text-4xl font-bold text-teal">
                      {stats.total_demos_completed || 0}
                    </div>
                    <div className="text-sm text-ink-light">Demos Completed</div>
                  </div>
                </div>

                {/* Interest breakdowns */}
                {stats.registrations_by_interest && (
                  <div className="mb-6">
                    <h3 className="text-sm font-semibold text-ink mb-3">
                      Registrations by Interest
                    </h3>
                    {Object.keys(stats.registrations_by_interest).length > 0 ? (
                      Object.entries(stats.registrations_by_interest).map(([label, count], idx) => (
                        <div
                          key={idx}
                          className="flex items-center justify-between py-2 border-b border-gray-50"
                        >
                          <span className="text-sm">{label}</span>
                          <div className="flex items-center gap-2">
                            <div className="h-2 w-24 bg-teal/20 rounded overflow-hidden">
                              <div
                                className="h-full bg-teal"
                                style={{
                                  width: `${
                                    (count /
                                      Math.max(
                                        ...Object.values(stats.registrations_by_interest)
                                      )) *
                                    100
                                  }%`,
                                }}
                              />
                            </div>
                            <span className="text-sm text-ink-light w-8">
                              {count}
                            </span>
                          </div>
                        </div>
                      ))
                    ) : (
                      <p className="text-sm text-ink-light">No data</p>
                    )}
                  </div>
                )}

                {/* Referral source breakdowns */}
                {stats.registrations_by_referral && (
                  <div className="mb-6">
                    <h3 className="text-sm font-semibold text-ink mb-3">
                      Registrations by Referral Source
                    </h3>
                    {Object.keys(stats.registrations_by_referral).length > 0 ? (
                      Object.entries(stats.registrations_by_referral).map(([source, count], idx) => (
                        <div
                          key={idx}
                          className="flex items-center justify-between py-2 border-b border-gray-50"
                        >
                          <span className="text-sm">{source}</span>
                          <span className="text-sm text-ink-light">
                            {count}
                          </span>
                        </div>
                      ))
                    ) : (
                      <p className="text-sm text-ink-light">No data</p>
                    )}
                  </div>
                )}

                {/* Queue depths */}
                {stats.queue_depths && (
                  <div className="mb-6">
                    <h3 className="text-sm font-semibold text-ink mb-3">
                      Queue Depths
                    </h3>
                    {Object.keys(stats.queue_depths).length > 0 ? (
                      Object.entries(stats.queue_depths).map(([stationName, count], idx) => (
                        <div
                          key={idx}
                          className="flex items-center justify-between py-2 border-b border-gray-50 text-sm"
                        >
                          <span>{stationName}</span>
                          <span className="text-ink-light">{count}</span>
                        </div>
                      ))
                    ) : (
                      <p className="text-sm text-ink-light">No queue data</p>
                    )}
                  </div>
                )}
              </div>
            ) : null}
          </div>
        )}
      </div>

      {/* Interest Management Panel */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-6">
        <button
          onClick={() => togglePanel('interests')}
          className="w-full flex items-center justify-between"
        >
          <h2 className="text-lg font-semibold text-ink">Interest Management</h2>
          <span>{expandedPanels.interests ? '▼' : '▶'}</span>
        </button>

        {expandedPanels.interests && (
          <div className="mt-4">
            <button
              onClick={() => setShowAddInterest(true)}
              className="px-4 py-2 bg-teal text-white rounded-lg text-sm font-medium hover:bg-teal-mid mb-4"
            >
              + Add Interest
            </button>

            {showAddInterest && (
              <div className="border border-gray-100 rounded-lg p-4 mb-4 space-y-3">
                <input
                  type="text"
                  placeholder="Label"
                  value={newInterestData.label}
                  onChange={(e) =>
                    setNewInterestData({ ...newInterestData, label: e.target.value })
                  }
                  className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                />
                <input
                  type="text"
                  placeholder="Description (optional)"
                  value={newInterestData.description}
                  onChange={(e) =>
                    setNewInterestData({
                      ...newInterestData,
                      description: e.target.value,
                    })
                  }
                  className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                />
                <select
                  value={newInterestData.station_id || ''}
                  onChange={(e) =>
                    setNewInterestData({
                      ...newInterestData,
                      station_id: e.target.value ? parseInt(e.target.value) : null,
                    })
                  }
                  className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                >
                  <option value="">No demo</option>
                  {stations.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  placeholder="Display Order"
                  value={newInterestData.display_order}
                  onChange={(e) =>
                    setNewInterestData({
                      ...newInterestData,
                      display_order: parseInt(e.target.value),
                    })
                  }
                  className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                />
                <div className="flex gap-2">
                  <button
                    onClick={handleSaveInterest}
                    className="flex-1 px-3 py-2 bg-teal text-white text-sm rounded font-medium hover:bg-teal-mid"
                  >
                    Save
                  </button>
                  <button
                    onClick={() => setShowAddInterest(false)}
                    className="flex-1 px-3 py-2 border border-gray-300 text-sm rounded"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            )}

            {/* Interests list */}
            <div className="space-y-2">
              {interests.map((interest) => (
                <div
                  key={interest.id}
                  className="border border-gray-100 rounded-lg p-4 space-y-2"
                >
                  {editingInterestId === interest.id ? (
                    <div className="space-y-3">
                      <input
                        type="text"
                        placeholder="Label"
                        value={editInterestData.label}
                        onChange={(e) =>
                          setEditInterestData({
                            ...editInterestData,
                            label: e.target.value,
                          })
                        }
                        className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                      />
                      <input
                        type="text"
                        placeholder="Description (optional)"
                        value={editInterestData.description}
                        onChange={(e) =>
                          setEditInterestData({
                            ...editInterestData,
                            description: e.target.value,
                          })
                        }
                        className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                      />
                      <select
                        value={editInterestData.station_id || ''}
                        onChange={(e) =>
                          setEditInterestData({
                            ...editInterestData,
                            station_id: e.target.value
                              ? parseInt(e.target.value)
                              : null,
                          })
                        }
                        className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                      >
                        <option value="">No demo</option>
                        {stations.map((s) => (
                          <option key={s.id} value={s.id}>
                            {s.name}
                          </option>
                        ))}
                      </select>
                      <input
                        type="number"
                        placeholder="Display Order"
                        value={editInterestData.display_order}
                        onChange={(e) =>
                          setEditInterestData({
                            ...editInterestData,
                            display_order: parseInt(e.target.value),
                          })
                        }
                        className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                      />
                      <div className="flex gap-2">
                        <button
                          onClick={handleSaveInterest}
                          className="flex-1 px-3 py-2 bg-teal text-white text-sm rounded font-medium hover:bg-teal-mid"
                        >
                          Save
                        </button>
                        <button
                          onClick={() => setEditingInterestId(null)}
                          className="flex-1 px-3 py-2 border border-gray-300 text-sm rounded"
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div>
                      <p className="font-medium text-sm">{interest.label}</p>
                      <p className="text-xs text-ink-light">
                        {interest.description || 'No description'}
                      </p>
                      <p className="text-xs text-ink-light mt-1">
                        Station:{' '}
                        {interest.station_name || 'No demo'}
                      </p>
                      <div className="flex gap-2 mt-3">
                        <button
                          onClick={() => {
                            setEditingInterestId(interest.id);
                            setEditInterestData({
                              label: interest.label,
                              description: interest.description,
                              station_id: interest.station_id,
                              display_order: interest.display_order,
                            });
                          }}
                          className="text-teal text-sm font-medium hover:text-teal-mid"
                        >
                          Edit
                        </button>
                        <button
                          onClick={() =>
                            handleDeleteInterest(interest.id, interest.label)
                          }
                          className="text-merlot text-sm font-medium hover:text-merlot"
                        >
                          Delete
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Station Management Panel */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6 mb-6">
        <button
          onClick={() => togglePanel('stations')}
          className="w-full flex items-center justify-between"
        >
          <h2 className="text-lg font-semibold text-ink">Station Management</h2>
          <span>{expandedPanels.stations ? '▼' : '▶'}</span>
        </button>

        {expandedPanels.stations && (
          <div className="mt-4">
            <button
              onClick={() => setShowAddStation(true)}
              className="px-4 py-2 bg-teal text-white rounded-lg text-sm font-medium hover:bg-teal-mid mb-4"
            >
              + Add Station
            </button>

            {showAddStation && (
              <div className="border border-gray-100 rounded-lg p-4 mb-4 space-y-3">
                <input
                  type="text"
                  placeholder="Name"
                  value={newStationData.name}
                  onChange={(e) =>
                    setNewStationData({ ...newStationData, name: e.target.value })
                  }
                  className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                />
                <input
                  type="text"
                  placeholder="Description (optional)"
                  value={newStationData.description}
                  onChange={(e) =>
                    setNewStationData({
                      ...newStationData,
                      description: e.target.value,
                    })
                  }
                  className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                />
                <input
                  type="number"
                  placeholder="Estimated Demo Minutes"
                  min="5"
                  max="60"
                  value={newStationData.estimated_demo_minutes}
                  onChange={(e) =>
                    setNewStationData({
                      ...newStationData,
                      estimated_demo_minutes: parseInt(e.target.value),
                    })
                  }
                  className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                />
                <input
                  type="number"
                  placeholder="Display Order"
                  value={newStationData.display_order}
                  onChange={(e) =>
                    setNewStationData({
                      ...newStationData,
                      display_order: parseInt(e.target.value),
                    })
                  }
                  className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                />
                <div className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    id="active"
                    checked={newStationData.is_active}
                    onChange={(e) =>
                      setNewStationData({
                        ...newStationData,
                        is_active: e.target.checked,
                      })
                    }
                    className="w-4 h-4 rounded"
                  />
                  <label htmlFor="active" className="text-sm">
                    Active
                  </label>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={handleSaveStation}
                    className="flex-1 px-3 py-2 bg-teal text-white text-sm rounded font-medium hover:bg-teal-mid"
                  >
                    Save
                  </button>
                  <button
                    onClick={() => setShowAddStation(false)}
                    className="flex-1 px-3 py-2 border border-gray-300 text-sm rounded"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            )}

            {/* Stations list */}
            <div className="space-y-2">
              {stations.map((station) => (
                <div
                  key={station.id}
                  className="border border-gray-100 rounded-lg p-4 space-y-2"
                >
                  {editingStationId === station.id ? (
                    <div className="space-y-3">
                      <input
                        type="text"
                        placeholder="Name"
                        value={editStationData.name}
                        onChange={(e) =>
                          setEditStationData({
                            ...editStationData,
                            name: e.target.value,
                          })
                        }
                        className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                      />
                      <input
                        type="text"
                        placeholder="Description (optional)"
                        value={editStationData.description}
                        onChange={(e) =>
                          setEditStationData({
                            ...editStationData,
                            description: e.target.value,
                          })
                        }
                        className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                      />
                      <input
                        type="number"
                        placeholder="Estimated Demo Minutes"
                        min="5"
                        max="60"
                        value={editStationData.estimated_demo_minutes}
                        onChange={(e) =>
                          setEditStationData({
                            ...editStationData,
                            estimated_demo_minutes: parseInt(e.target.value),
                          })
                        }
                        className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                      />
                      <input
                        type="number"
                        placeholder="Display Order"
                        value={editStationData.display_order}
                        onChange={(e) =>
                          setEditStationData({
                            ...editStationData,
                            display_order: parseInt(e.target.value),
                          })
                        }
                        className="w-full px-3 py-2 border border-gray-200 rounded text-sm"
                      />
                      <div className="flex gap-2">
                        <button
                          onClick={handleSaveStation}
                          className="flex-1 px-3 py-2 bg-teal text-white text-sm rounded font-medium hover:bg-teal-mid"
                        >
                          Save
                        </button>
                        <button
                          onClick={() => setEditingStationId(null)}
                          className="flex-1 px-3 py-2 border border-gray-300 text-sm rounded"
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div>
                      <p className="font-medium text-sm">{station.name}</p>
                      <p className="text-xs text-ink-light">
                        {station.description || 'No description'}
                      </p>
                      <p className="text-xs text-ink-light">
                        {station.estimated_demo_minutes} min est. demo time
                      </p>
                      <div className="flex items-center gap-2 mt-2">
                        <input
                          type="checkbox"
                          checked={station.is_active}
                          onChange={() =>
                            handleToggleStationActive(station)
                          }
                          className="w-4 h-4 rounded"
                        />
                        <span className="text-xs text-ink-light">
                          {station.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </div>
                      <div className="flex gap-2 mt-3">
                        <button
                          onClick={() => {
                            setEditingStationId(station.id);
                            setEditStationData({
                              name: station.name,
                              description: station.description,
                              estimated_demo_minutes:
                                station.estimated_demo_minutes,
                              is_active: station.is_active,
                              display_order: station.display_order,
                            });
                          }}
                          className="text-teal text-sm font-medium hover:text-teal-mid"
                        >
                          Edit
                        </button>
                        <button
                          onClick={() =>
                            handleDeleteStation(station.id, station.name)
                          }
                          className="text-merlot text-sm font-medium hover:text-merlot"
                        >
                          Delete
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Export -- bottom of page */}
      <div className="mt-6 text-center">
        <button
          onClick={handleExport}
          className="inline-flex items-center gap-2 px-4 py-2 bg-teal text-white rounded-lg text-sm font-medium hover:bg-teal-mid"
        >
          ↓ Export Guest Data (CSV)
        </button>
      </div>

      {/* Confirm Dialog */}
      {confirmAction && (
        <ConfirmDialog
          isOpen={true}
          title={
            confirmAction.type === 'delete_interest'
              ? `Delete ${confirmAction.label}?`
              : `Delete ${confirmAction.name}?`
          }
          message={
            confirmAction.type === 'delete_interest'
              ? 'Guest selections will be retained for export.'
              : 'Active queue entries exist for this station.'
          }
          confirmLabel="Delete"
          cancelLabel="Cancel"
          onConfirm={executeConfirmAction}
          onCancel={() => setConfirmAction(null)}
          variant="destructive"
        />
      )}

      {/* Manual Registration Modal */}
      {showRegisterModal && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-xl shadow-lg p-6 max-w-[400px] w-full max-h-[90vh] overflow-y-auto">
            <h2 className="text-lg font-semibold text-ink mb-4">
              Register Guest
            </h2>

            <div className="space-y-4">
              <input
                type="text"
                placeholder="First Name"
                value={registrationFormData.first_name}
                onChange={(e) =>
                  setRegistrationFormData({
                    ...registrationFormData,
                    first_name: e.target.value,
                  })
                }
                className="w-full px-4 py-2.5 border border-gray-200 rounded-lg text-sm"
              />
              <input
                type="text"
                placeholder="Last Name"
                value={registrationFormData.last_name}
                onChange={(e) =>
                  setRegistrationFormData({
                    ...registrationFormData,
                    last_name: e.target.value,
                  })
                }
                className="w-full px-4 py-2.5 border border-gray-200 rounded-lg text-sm"
              />
              <input
                type="email"
                placeholder="Email"
                value={registrationFormData.email}
                onChange={(e) =>
                  setRegistrationFormData({
                    ...registrationFormData,
                    email: e.target.value,
                  })
                }
                className="w-full px-4 py-2.5 border border-gray-200 rounded-lg text-sm"
              />
              <input
                type="tel"
                placeholder="Phone (optional)"
                value={registrationFormData.phone}
                onChange={(e) =>
                  setRegistrationFormData({
                    ...registrationFormData,
                    phone: e.target.value,
                  })
                }
                className="w-full px-4 py-2.5 border border-gray-200 rounded-lg text-sm"
              />

              <label className="flex items-center gap-2 text-sm text-ink">
                <input
                  type="checkbox"
                  checked={!!registrationFormData.is_existing_client}
                  onChange={(e) =>
                    setRegistrationFormData({
                      ...registrationFormData,
                      is_existing_client: e.target.checked,
                    })
                  }
                  className="w-4 h-4 rounded"
                />
                Existing Zula client
              </label>
              <label className="flex items-center gap-2 text-sm text-ink">
                <input
                  type="checkbox"
                  checked={!!registrationFormData.brought_friend}
                  onChange={(e) =>
                    setRegistrationFormData({
                      ...registrationFormData,
                      brought_friend: e.target.checked,
                    })
                  }
                  className="w-4 h-4 rounded"
                />
                Brought a friend
              </label>

              <p className="text-sm font-medium text-ink mt-4">Interests</p>
              <div className="grid grid-cols-2 gap-2">
                {interests.map((interest) => (
                  <button
                    key={interest.id}
                    onClick={() => {
                      setSelectedInterestsForReg((prev) =>
                        prev.includes(interest.id)
                          ? prev.filter((id) => id !== interest.id)
                          : [...prev, interest.id]
                      );
                    }}
                    className={`p-3 rounded-lg border-2 text-left transition-all text-xs ${
                      selectedInterestsForReg.includes(interest.id)
                        ? 'border-teal bg-teal-light'
                        : 'border-gray-200 bg-white'
                    }`}
                  >
                    <p className="font-semibold">{interest.label}</p>
                  </button>
                ))}
              </div>

              <div className="flex gap-2 mt-6">
                <button
                  onClick={() => setShowRegisterModal(false)}
                  className="flex-1 px-4 py-2 border border-gray-300 text-sm rounded-lg"
                >
                  Cancel
                </button>
                <button
                  onClick={handleManualRegistration}
                  className="flex-1 px-4 py-2 bg-teal text-white text-sm rounded-lg font-medium hover:bg-teal-mid"
                >
                  Register
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
