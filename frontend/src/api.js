import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:5000/api',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000,
});

export const getJobs = async () => {
  try {
    const response = await api.get('/jobs');
    return {
      success: true,
      data: response.data.data?.jobs || [],
      error: null
    };
  } catch (error) {
    return {
      success: false,
      data: [],
      error: error.request && !error.response 
        ? 'Unable to connect to server.' 
        : error.response?.data?.message || 'Failed to fetch jobs.'
    };
  }
};

export const addJob = async (jobData) => {
  try {
    const response = await api.post('/jobs', jobData);
    return {
      success: response.data.success,
      data: response.data.data,
      error: response.data.error
    };
  } catch (error) {
    return {
      success: false,
      data: null,
      error: error.request && !error.response 
        ? 'Unable to connect to server.' 
        : error.response?.data?.error || 'Failed to add job.'
    };
  }
};

export const editJob = async (id, jobData) => {
  try {
    const response = await api.put(`/jobs/${id}`, jobData);
    return {
      success: response.data.success,
      data: response.data.data,
      error: response.data.error
    };
  } catch (error) {
    return {
      success: false,
      data: null,
      error: error.request && !error.response 
        ? 'Unable to connect to server.' 
        : error.response?.data?.error || 'Failed to update job.'
    };
  }
};

export const deleteJob = async (id) => {
  try {
    const response = await api.delete(`/jobs/${id}`);
    return {
      success: response.data.success,
      data: response.data.data,
      error: response.data.error
    };
  } catch (error) {
    return {
      success: false,
      data: null,
      error: error.request && !error.response 
        ? 'Unable to connect to server.' 
        : error.response?.data?.error || 'Failed to delete job.'
    };
  }
};