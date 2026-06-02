import axios from 'axios';

const API_BASE = '/api';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
});

export const sessionAPI = {
  create: (data) => api.post('/sessions', data),
  list: () => api.get('/sessions'),
  get: (id) => api.get(`/sessions/${id}`),
  finalize: (id) => api.post(`/sessions/${id}/finalize`),
  getSummary: (id) => api.get(`/sessions/${id}/summary`),
  getGroupEmotion: (id) => api.get(`/sessions/${id}/group-emotion`),
};

export const memberAPI = {
  add: (sessionId, data) => api.post(`/sessions/${sessionId}/members`, data),
  list: (sessionId) => api.get(`/sessions/${sessionId}/members`),
};

export const emotionAPI = {
  add: (sessionId, data) => api.post(`/sessions/${sessionId}/emotion`, data),
  list: (sessionId, limit = 100) => api.get(`/sessions/${sessionId}/emotion?limit=${limit}`),
};

export const audioAPI = {
  upload: (sessionId, file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/sessions/${sessionId}/audio`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
};

export const transcriptionAPI = {
  add: (sessionId, data) => api.post(`/sessions/${sessionId}/transcriptions`, data),
  list: (sessionId) => api.get(`/sessions/${sessionId}/transcriptions`),
};

export const createWebSocket = (sessionId) => {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const wsUrl = `${protocol}//${window.location.host}/ws/${sessionId}`;
  return new WebSocket(wsUrl);
};

export default api;
