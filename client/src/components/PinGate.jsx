import { useState } from 'react';
import { api } from '../api';
import { useAdmin } from '../context/AdminContext';
import { useToast } from '../context/ToastContext';

export default function PinGate({ children }) {
  const { setPin, isAuthenticated } = useAdmin();
  const { showToast } = useToast();
  const [pinInput, setPinInput] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  if (isAuthenticated) {
    return children;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!pinInput.trim()) {
      setError('Please enter a PIN');
      return;
    }

    setLoading(true);
    setError('');

    try {
      await api.get('/api/admin/stations', { pin: pinInput });
      setPin(pinInput);
      setPinInput('');
    } catch (err) {
      setError('Invalid PIN — try again.');
      setPinInput('');
      const input = e.target.querySelector('input');
      input?.focus();
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-ivory flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-sm p-8 max-w-[360px] w-full">
        <h1 className="font-display tracking-[0.3em] text-2xl font-light text-ink text-center mb-2">
          ZULA
        </h1>
        <p className="text-xs tracking-[0.35em] text-ink-light text-center uppercase mb-8">
          MODERN MEDSPA
        </p>

        <h2 className="text-xl font-semibold text-ink text-center mb-2">
          Staff Login
        </h2>
        <p className="text-sm text-ink-light text-center mb-8">
          Enter the admin PIN to continue.
        </p>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <input
              type="password"
              inputMode="numeric"
              maxLength="8"
              autoComplete="off"
              value={pinInput}
              onChange={(e) => {
                setPinInput(e.target.value);
                if (error) setError('');
              }}
              placeholder="••••"
              className="w-full text-center text-2xl tracking-widest px-4 py-3 border-b-2 border-gray-300 focus:border-teal focus:outline-none bg-transparent"
              disabled={loading}
            />
            {error && (
              <p className="text-sm text-red-600 mt-2 text-center">{error}</p>
            )}
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-teal text-white rounded-lg font-medium hover:bg-teal-mid disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? 'Verifying...' : 'Enter'}
          </button>
        </form>
      </div>
    </div>
  );
}
