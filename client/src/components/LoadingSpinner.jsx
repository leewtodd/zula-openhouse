export default function LoadingSpinner({ size = 'md' }) {
  const sizeClass = {
    sm: 'w-6 h-6',
    md: 'w-8 h-8',
    lg: 'w-12 h-12',
  }[size];

  return (
    <div className={`${sizeClass} border-4 border-teal/20 border-t-teal rounded-full animate-spin`} />
  );
}
