export default function Toast({ toasts, onDismiss }) {
  const getBackgroundColor = (type) => {
    switch (type) {
      case 'success':
        return 'bg-teal';
      case 'error':
        return 'bg-merlot';
      default:
        return 'bg-ink';
    }
  };

  return (
    <div className="fixed top-4 left-1/2 -translate-x-1/2 sm:left-auto sm:right-4 sm:translate-x-0 flex flex-col gap-2 pointer-events-none z-50">
      {toasts.map((toast) => (
        <div
          key={toast.id}
          className={`${getBackgroundColor(toast.type)} text-white px-4 py-3 rounded-lg shadow-lg flex items-center justify-between gap-3 animate-in fade-in slide-in-from-top-2 pointer-events-auto`}
        >
          <p className="text-sm font-medium">{toast.message}</p>
          <button
            onClick={() => onDismiss(toast.id)}
            className="text-white/70 hover:text-white text-lg leading-none"
          >
            ×
          </button>
        </div>
      ))}
    </div>
  );
}
