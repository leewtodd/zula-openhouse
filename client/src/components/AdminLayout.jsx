import { Outlet, NavLink } from 'react-router-dom';
import { useAdmin } from '../context/AdminContext';

export default function AdminLayout() {
  const { logout } = useAdmin();

  return (
    <div className="min-h-screen bg-white">
      {/* Top nav bar */}
      <nav className="border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex items-center justify-between">
          {/* Left: Logo */}
          <div className="flex items-center gap-3">
            <h1 className="font-display tracking-[0.3em] text-xl font-light text-ink">
              ZULA
            </h1>
            <span className="text-sm text-ink-light">Open House Admin</span>
          </div>

          {/* Center/Right: Navigation links */}
          <div className="flex items-center gap-6">
            <NavLink
              to="/admin/queue"
              className={({ isActive }) =>
                `text-sm font-medium py-2 border-b-2 transition-colors ${
                  isActive
                    ? 'border-teal text-teal'
                    : 'border-transparent text-ink-light hover:text-ink'
                }`
              }
            >
              Queue Board
            </NavLink>
            <NavLink
              to="/admin/dashboard"
              className={({ isActive }) =>
                `text-sm font-medium py-2 border-b-2 transition-colors ${
                  isActive
                    ? 'border-teal text-teal'
                    : 'border-transparent text-ink-light hover:text-ink'
                }`
              }
            >
              Dashboard
            </NavLink>
            <button
              onClick={logout}
              className="text-sm font-medium text-ink-light hover:text-ink transition-colors"
            >
              Log Out
            </button>
          </div>
        </div>
      </nav>

      {/* Content area */}
      <div className="px-4 sm:px-6 lg:px-8 py-6">
        <div className="max-w-7xl mx-auto">
          <Outlet />
        </div>
      </div>
    </div>
  );
}
