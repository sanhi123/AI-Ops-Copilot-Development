import axios from 'axios';

const api = axios.create({
  baseURL: '/api', // Vite proxy will forward to backend
});

export default api;
