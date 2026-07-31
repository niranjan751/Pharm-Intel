import { create } from 'zustand';

const useAuthStore = create((set) => ({
  user: JSON.parse(localStorage.getItem('pi_user') || 'null'),
  token: localStorage.getItem('pi_token') || null,

  login: (user, token) => {
    localStorage.setItem('pi_user', JSON.stringify(user));
    localStorage.setItem('pi_token', token);
    set({ user, token });
  },

  logout: () => {
    localStorage.removeItem('pi_user');
    localStorage.removeItem('pi_token');
    set({ user: null, token: null });
  },
}));

export default useAuthStore;
