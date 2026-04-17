export default function YesNoToggle({ label, value, onChange, helperText }) {
  return (
    <div>
      <label className="block text-sm font-medium text-ink mb-2">
        {label}
      </label>
      <div className="flex gap-2">
        <button
          type="button"
          onClick={() => onChange(true)}
          className={`flex-1 py-3 px-4 rounded-lg border-2 transition font-medium ${
            value === true
              ? 'bg-teal text-white border-teal'
              : 'bg-white text-ink border-ivory-dark hover:border-teal'
          }`}
        >
          Yes
        </button>
        <button
          type="button"
          onClick={() => onChange(false)}
          className={`flex-1 py-3 px-4 rounded-lg border-2 transition font-medium ${
            value === false
              ? 'bg-teal text-white border-teal'
              : 'bg-white text-ink border-ivory-dark hover:border-teal'
          }`}
        >
          No
        </button>
      </div>
      {helperText && (
        <p className="mt-2 text-xs text-ink-light">{helperText}</p>
      )}
    </div>
  );
}
