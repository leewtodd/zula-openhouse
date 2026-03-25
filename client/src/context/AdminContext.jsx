import { createContext, useContext, useState, useCallback } from 'react';
import { setAdminPin, clearAdminPin } from '../api';

const AdminContext = createContext(null);

export function AdminProvider({ children }) {
  const [pin, setPinState] = useState(() => {
    return sessionStorage.getItem('adminPin');
  });

  const setPin = useCallback((newPin) => {
    setPinState(newPin);
    sessionStorage.setItem('adminPin', newPin);
    setAdminPin(newPin);
  }, []);

  const logout = useCallback(() => {
    setPinState(null);
    sessionStorage.removeItem('adminPin');
    clearAdminPin();
  }, []);

  const isAuthenticated = pin !== null;

  return (
    <AdminContext.Provider value={{ pin, setPin, isAuthenticated, logout }}>
      {children}
    </AdminContext.Provider>
  );
}

export function useAdmin() {
  const context = useContext(AdminContext);
  if (!context) throw new Error('useAdmin must be used within AdminProvider');
  return context;
}
