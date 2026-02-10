import axios, { AxiosInstance, AxiosError } from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authApi = {
  login: (email: string, password: string) =>
    api.post('/auth/login-json', { email, password }),
  
  register: (data: { email: string; password: string; full_name?: string; company_name?: string }) =>
    api.post('/auth/register', data),
  
  getMe: () => api.get('/auth/me'),
};

// Dashboard API
export const dashboardApi = {
  getStats: () => api.get('/dashboard/stats'),
  getActivities: (limit = 10) => api.get(`/dashboard/activities?limit=${limit}`),
  getRevenueChart: (days = 30) => api.get(`/dashboard/revenue-chart?days=${days}`),
  getData: () => api.get('/dashboard/data'),
};

// Contacts API
export const contactsApi = {
  getAll: (params?: { status?: string; search?: string }) =>
    api.get('/contacts', { params }),
  
  getById: (id: number) => api.get(`/contacts/${id}`),
  
  create: (data: any) => api.post('/contacts', data),
  
  update: (id: number, data: any) => api.put(`/contacts/${id}`, data),
  
  delete: (id: number) => api.delete(`/contacts/${id}`),
};

// Invoices API
export const invoicesApi = {
  getAll: (status?: string) =>
    api.get('/invoices', { params: status ? { status } : undefined }),
  
  getById: (id: number) => api.get(`/invoices/${id}`),
  
  create: (data: any) => api.post('/invoices', data),
  
  update: (id: number, data: any) => api.put(`/invoices/${id}`, data),
  
  send: (id: number) => api.post(`/invoices/${id}/send`),
  
  markPaid: (id: number) => api.post(`/invoices/${id}/mark-paid`),
  
  downloadPdf: (id: number) =>
    api.get(`/invoices/${id}/pdf`, { responseType: 'blob' }),
  
  delete: (id: number) => api.delete(`/invoices/${id}`),
};

// Emails API
export const emailsApi = {
  getAll: (params?: { is_incoming?: boolean; is_read?: boolean; limit?: number }) =>
    api.get('/emails', { params }),
  
  getById: (id: number) => api.get(`/emails/${id}`),
  
  fetch: () => api.post('/emails/fetch'),
  
  processWithAI: (id: number) => api.post(`/emails/${id}/process`),
  
  sendReply: (id: number, reply_text: string) =>
    api.post(`/emails/${id}/send-reply`, { reply_text }),
  
  delete: (id: number) => api.delete(`/emails/${id}`),
};

// Settings API
export const settingsApi = {
  get: () => api.get('/settings'),
  
  update: (data: any) => api.put('/settings', data),
  
  getLLMProviders: () => api.get('/settings/llm-providers'),
};

// Billing API
export const billingApi = {
  getSubscription: () => api.get('/billing/subscription'),
  
  createCheckoutSession: (price_id: string) =>
    api.post('/billing/checkout-session', { price_id }),
  
  createPortalSession: () => api.post('/billing/portal-session'),
  
  getPricing: () => api.get('/billing/pricing'),
};

// Agent API
export const agentApi = {
  processEmail: (emailId: number) =>
    api.post(`/agent/process-email/${emailId}`),
  
  generateWeeklyReport: () =>
    api.post('/agent/generate-weekly-report'),
  
  getThinkingLogs: (limit = 20) =>
    api.get(`/agent/thinking-logs?limit=${limit}`),
  
  getMemories: (query?: string, limit = 10) =>
    api.get('/agent/memories', { params: { query, limit } }),
  
  executeAction: (action: string, params?: any) =>
    api.post('/agent/action', { action, params }),
};

export default api;
