import { useState, useEffect } from 'react';
import { api } from '../api';
import { useToast } from '../context/ToastContext';
import LoadingSpinner from '../components/LoadingSpinner';

const referralOptions = [
  'Friend/Family',
  'Social Media',
  'Google',
  'Drove By',
  "I'm a Zula Client",
  'Other',
];

export default function Registration() {
  const [step, setStep] = useState('contact');
  const [formData, setFormData] = useState({
    first_name: '',
    last_name: '',
    email: '',
    phone: '',
    referral_source: '',
    email_consent: false,
  });
  const [selectedInterests, setSelectedInterests] = useState([]);
  const [interests, setInterests] = useState([]);
  const [registrationResult, setRegistrationResult] = useState(null);
  const [queueStatus, setQueueStatus] = useState(null);
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const { showToast } = useToast();

  // Load interests when moving to step 2
  const loadInterests = async () => {
    try {
      const data = await api.get('/api/interests');
      setInterests(data.interests || []);
    } catch (err) {
      showToast('Failed to load interests', 'error');
    }
  };

  const validateEmail = (email) => {
    return /^[^\@\s]+@[^\@\s]+\.[^\@\s]+$/.test(email);
  };

  const validatePhone = (phone) => {
    if (!phone) return true; // optional field
    const digits = phone.replace(/\D/g, '');
    return digits.length >= 10 && digits.length <= 15;
  };

  const validateStep1 = () => {
    const newErrors = {};

    if (!formData.first_name.trim()) {
      newErrors.first_name = 'First name is required.';
    }
    if (!formData.last_name.trim()) {
      newErrors.last_name = 'Last name is required.';
    }
    if (!formData.email.trim()) {
      newErrors.email = 'Email is required.';
    } else if (!validateEmail(formData.email)) {
      newErrors.email = 'Please enter a valid email address.';
    }
    if (formData.phone && !validatePhone(formData.phone)) {
      newErrors.phone = 'Please enter a valid phone number.';
    }
    if (!formData.email_consent) {
      newErrors.email_consent = 'Please agree to continue.';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleNextStep1 = async () => {
    if (!validateStep1()) return;

    // Load interests and move to step 2
    await loadInterests();
    setStep('interests');
  };

  const handleSubmitRegistration = async () => {
    if (submitting) return;

    setSubmitting(true);
    const payload = {
      ...formData,
      interest_ids: selectedInterests,
    };

    try {
      const result = await api.post('/api/register', payload);
      setRegistrationResult(result);
      setStep('confirmation');
    } catch (err) {
      if (err.status === 409 && err.code === 'DUPLICATE_EMAIL') {
        showToast(
          "You're already registered! Please check in with a staff member if you need to make changes.",
          'error'
        );
      } else if (err.status === 422) {
        // Validation error - set field errors and go back to step 1
        const fieldErrors = {};
        if (err.details && typeof err.details === 'object') {
          for (const [field, message] of Object.entries(err.details)) {
            fieldErrors[field] = message;
          }
        }
        setErrors(fieldErrors);
        setStep('contact');
      } else {
        showToast('Something went wrong — please try again.', 'error');
      }
    } finally {
      setSubmitting(false);
    }
  };

  // Polling for queue status
  useEffect(() => {
    if (step !== 'confirmation' || !registrationResult?.guest?.id) return;

    const pollInterval = setInterval(async () => {
      try {
        const status = await api.get(
          `/api/queue/status/${registrationResult.guest.id}`
        );
        setQueueStatus(status);
      } catch {
        // Silently ignore errors during polling
      }
    }, 15000);

    return () => clearInterval(pollInterval);
  }, [step, registrationResult]);

  // Step 1: Contact Info
  if (step === 'contact') {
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

            {/* Heading */}
            <h2 className="text-2xl font-semibold text-ink text-center mb-2">
              Welcome to Zula's Open House!
            </h2>
            <p className="text-sm text-ink-light text-center mb-8">
              Register below — you're automatically entered to win!
            </p>

            {/* Form */}
            <div className="space-y-6">
              {/* First Name */}
              <div>
                <label className="block text-sm font-medium text-ink mb-2">
                  First Name
                </label>
                <input
                  type="text"
                  autoComplete="given-name"
                  value={formData.first_name}
                  onChange={(e) =>
                    setFormData({ ...formData, first_name: e.target.value })
                  }
                  className="w-full px-4 py-3 border border-ivory-dark rounded-lg focus:border-teal focus:ring-1 focus:ring-teal outline-none text-base bg-white"
                />
                {errors.first_name && (
                  <p className="text-sm text-red-600 mt-1">
                    {errors.first_name}
                  </p>
                )}
              </div>

              {/* Last Name */}
              <div>
                <label className="block text-sm font-medium text-ink mb-2">
                  Last Name
                </label>
                <input
                  type="text"
                  autoComplete="family-name"
                  value={formData.last_name}
                  onChange={(e) =>
                    setFormData({ ...formData, last_name: e.target.value })
                  }
                  className="w-full px-4 py-3 border border-ivory-dark rounded-lg focus:border-teal focus:ring-1 focus:ring-teal outline-none text-base bg-white"
                />
                {errors.last_name && (
                  <p className="text-sm text-red-600 mt-1">
                    {errors.last_name}
                  </p>
                )}
              </div>

              {/* Email */}
              <div>
                <label className="block text-sm font-medium text-ink mb-2">
                  Email
                </label>
                <input
                  type="email"
                  autoComplete="email"
                  value={formData.email}
                  onChange={(e) =>
                    setFormData({ ...formData, email: e.target.value })
                  }
                  className="w-full px-4 py-3 border border-ivory-dark rounded-lg focus:border-teal focus:ring-1 focus:ring-teal outline-none text-base bg-white"
                />
                {errors.email && (
                  <p className="text-sm text-red-600 mt-1">{errors.email}</p>
                )}
              </div>

              {/* Phone */}
              <div>
                <label className="block text-sm font-medium text-ink mb-2">
                  Phone (optional)
                </label>
                <input
                  type="tel"
                  autoComplete="tel"
                  value={formData.phone}
                  onChange={(e) =>
                    setFormData({ ...formData, phone: e.target.value })
                  }
                  className="w-full px-4 py-3 border border-ivory-dark rounded-lg focus:border-teal focus:ring-1 focus:ring-teal outline-none text-base bg-white"
                />
                <p className="text-xs text-ink-light mt-1">
                  We'll only text you if you win the raffle!
                </p>
                {errors.phone && (
                  <p className="text-sm text-red-600 mt-1">{errors.phone}</p>
                )}
              </div>

              {/* Referral Source */}
              <div>
                <label className="block text-sm font-medium text-ink mb-2">
                  How did you hear about us?
                </label>
                <select
                  value={formData.referral_source}
                  onChange={(e) =>
                    setFormData({ ...formData, referral_source: e.target.value })
                  }
                  className="w-full px-4 py-3 border border-ivory-dark rounded-lg focus:border-teal focus:ring-1 focus:ring-teal outline-none text-base bg-white"
                >
                  <option value="">Select one...</option>
                  {referralOptions.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
              </div>

              {/* Consent Checkbox */}
              <div className="flex items-start gap-3">
                <input
                  type="checkbox"
                  id="consent"
                  checked={formData.email_consent}
                  onChange={(e) =>
                    setFormData({ ...formData, email_consent: e.target.checked })
                  }
                  className="w-5 h-5 rounded border-gray-300 text-teal focus:ring-teal mt-1"
                />
                <label htmlFor="consent" className="text-sm text-ink">
                  I agree to receive occasional emails from Zula Modern Med Spa.
                  Unsubscribe anytime.
                </label>
              </div>
              {errors.email_consent && (
                <p className="text-sm text-red-600">
                  {errors.email_consent}
                </p>
              )}
            </div>

            {/* Next Button */}
            <button
              onClick={handleNextStep1}
              disabled={
                !formData.first_name.trim() ||
                !formData.last_name.trim() ||
                !formData.email.trim() ||
                !formData.email_consent
              }
              className="w-full mt-8 py-3.5 bg-teal text-white font-medium rounded-lg text-base hover:bg-teal-mid transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Next →
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Step 2: Interests
  if (step === 'interests') {
    return (
      <div className="min-h-screen bg-ivory flex items-center justify-center p-4">
        <div className="w-full max-w-[480px]">
          <div className="bg-white rounded-2xl shadow-sm p-8 md:p-12">
            {/* Back Button */}
            <button
              onClick={() => setStep('contact')}
              className="text-teal text-sm font-medium mb-6 hover:text-teal-mid"
            >
              ← Back
            </button>

            {/* Heading */}
            <h2 className="text-2xl font-semibold text-ink text-center mb-2">
              What brings you in today?
            </h2>
            <p className="text-sm text-ink-light text-center mb-8">
              Tap everything that interests you. We'll get you in line for
              available demos.
            </p>

            {/* Interest Tiles Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-8">
              {interests.map((interest) => (
                <button
                  key={interest.id}
                  onClick={() => {
                    setSelectedInterests((prev) =>
                      prev.includes(interest.id)
                        ? prev.filter((id) => id !== interest.id)
                        : [...prev, interest.id]
                    );
                  }}
                  className={`p-4 rounded-xl border-2 cursor-pointer transition-all duration-150 select-none text-left ${
                    selectedInterests.includes(interest.id)
                      ? 'border-teal bg-teal-light'
                      : 'border-gray-200 bg-white hover:border-gray-300'
                  }`}
                >
                  <p
                    className={`text-sm font-semibold ${
                      selectedInterests.includes(interest.id)
                        ? 'text-teal'
                        : 'text-ink'
                    }`}
                  >
                    {interest.label}
                  </p>
                  <p className="text-xs text-ink-light mt-1">
                    {interest.description}
                  </p>
                  {interest.has_demo && (
                    <span className="inline-block mt-2 px-2 py-0.5 bg-teal text-white text-[10px] font-semibold uppercase tracking-wider rounded-full">
                      Demo today!
                    </span>
                  )}
                </button>
              ))}
            </div>

            {/* Submit Button */}
            <button
              onClick={handleSubmitRegistration}
              disabled={submitting}
              className="w-full py-3.5 bg-teal text-white font-medium rounded-lg text-base hover:bg-teal-mid transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
            >
              {submitting && <LoadingSpinner size="sm" />}
              I'm All Set!
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Step 3: Confirmation
  if (step === 'confirmation' && registrationResult) {
    const displayStatus = queueStatus || registrationResult;
    const queueEntries = displayStatus.queue_entries || [];

    return (
      <div className="min-h-screen bg-ivory flex items-center justify-center p-4">
        <div className="w-full max-w-[480px]">
          <div className="text-center py-8 md:py-12">
            {/* Success Icon */}
            <svg
              className="w-16 h-16 mx-auto mb-4 text-teal"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                clipRule="evenodd"
              />
            </svg>

            {/* Heading */}
            <h2 className="text-2xl font-semibold text-ink mb-2">
              You're in, {registrationResult.guest.first_name}!
            </h2>
            <p className="text-sm text-ink-light mb-8">
              You're entered to win! Here's where you stand:
            </p>

            {/* Queue Cards */}
            <div className="space-y-3 mb-8">
              {queueEntries.length > 0 ? (
                queueEntries.map((entry, idx) => (
                  <div
                    key={idx}
                    className={`bg-white rounded-xl p-4 shadow-sm border-l-4 ${
                      entry.status === 'ON_HOLD'
                        ? 'border-amber-400'
                        : 'border-teal'
                    }`}
                  >
                    <p className="text-base font-semibold text-ink">
                      {entry.station_name}
                    </p>
                    <p className="text-sm text-teal font-medium">
                      You're #{entry.position_in_queue} in line
                    </p>
                    <p className="text-xs text-ink-light">
                      ~{entry.estimated_wait_minutes} min estimated wait
                    </p>
                    {entry.status === 'ON_HOLD' && (
                      <p className="text-xs text-amber-700 mt-1 italic">
                        On hold — you're demoing at another station
                      </p>
                    )}
                    {entry.status === 'CALLED' && (
                      <p className="text-xs text-teal font-medium mt-1 animate-pulse">
                        You've been called! Head to {entry.station_name}!
                      </p>
                    )}
                  </div>
                ))
              ) : (
                <p className="text-base text-ink-light italic py-8">
                  Explore the spa and enjoy the event! We'll be in touch.
                </p>
              )}
            </div>

            {/* Raffle note */}
            <p className="text-sm text-teal text-center">
              🎉 You're entered in the raffle!
            </p>
          </div>
        </div>
      </div>
    );
  }

  return null;
}
