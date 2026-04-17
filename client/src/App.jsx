import { Routes, Route, Navigate } from 'react-router-dom';
import Registration from './pages/Registration';
import Confirmation from './pages/Confirmation';
import QueueBoard from './pages/QueueBoard';
import AdminDashboard from './pages/AdminDashboard';
import PinGate from './components/PinGate';
import AdminLayout from './components/AdminLayout';

export default function App() {
  return (
    <Routes>
      {/* Public: Guest registration */}
      <Route path="/" element={<Registration />} />
      <Route path="/confirmation" element={<Confirmation />} />

      {/* Admin: PIN-protected */}
      <Route path="/admin" element={<PinGate><AdminLayout /></PinGate>}>
        <Route index element={<Navigate to="/admin/queue" replace />} />
        <Route path="queue" element={<QueueBoard />} />
        <Route path="dashboard" element={<AdminDashboard />} />
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
