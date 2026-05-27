import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
});

api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    console.error('API Error:', error);
    return Promise.reject(error);
  }
);

export const patentAPI = {
  getStats: () => api.get('/stats'),

  uploadPatents: (files) => {
    const formData = new FormData();
    Array.from(files).forEach((file) => {
      formData.append('files', file);
    });
    return api.post('/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },

  getPatents: (limit = 100, offset = 0) =>
    api.get('/patents', { params: { limit, offset } }),

  getPatent: (id) => api.get(`/patents/${id}`),

  deletePatent: (id) => api.delete(`/patents/${id}`),

  getPatentClaims: (id) => api.get(`/patents/${id}/claims`),
};

export const analysisAPI = {
  analyzeInfringement: (targetPatentId, comparedPatentIds = null, threshold = 0.7) =>
    api.post('/analyze/infringement', {
      target_patent_id: targetPatentId,
      compared_patent_ids: comparedPatentIds,
      threshold,
    }),

  comparePatents: (patentIds) =>
    api.post('/analyze/comparison', {
      patent_ids: patentIds,
    }),

  semanticSearch: (query, topK = 10, searchType = 'all') =>
    api.post('/search', {
      query,
      top_k: topK,
      search_type: searchType,
    }),
};

export const reportAPI = {
  generateInfringementReport: (analysisResult, format = 'json') =>
    api.post('/reports/infringement', analysisResult, {
      params: { format },
    }),

  generateComparisonReport: (comparisonResult, format = 'json') =>
    api.post('/reports/comparison', comparisonResult, {
      params: { format },
    }),

  listReports: () => api.get('/reports'),

  getReport: (filename) => api.get(`/reports/${filename}`),

  downloadReport: (filename) =>
    api.get(`/reports/download/${filename}`, {
      responseType: 'blob',
    }),
};

export default api;
