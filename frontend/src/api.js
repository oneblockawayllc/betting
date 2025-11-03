import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Recommendations API
export const getRecommendations = async (legCount = 2) => {
  const response = await api.get(`/recommendations/today?leg_count=${legCount}`);
  return response.data;
};

// Parlay Building API
export const suggestNextLeg = async (existingLegs, topN = 5) => {
  const response = await api.post('/parlays/suggest-next-leg', {
    existing_legs: existingLegs,
    top_n: topN,
  });
  return response.data;
};

// Betslip API
export const createBetslip = async (slipType, legs, wagerAmount = null, expectedOdds = null) => {
  const response = await api.post('/betslips', {
    slip_type: slipType,
    legs: legs,
    wager_amount: wagerAmount,
    expected_odds: expectedOdds,
  });
  return response.data;
};

export const getBetslips = async (status = null, limit = 50) => {
  const params = new URLSearchParams();
  if (status) params.append('status', status);
  params.append('limit', limit);

  const response = await api.get(`/betslips?${params.toString()}`);
  return response.data;
};

export const updateBetslip = async (betslipId, updates) => {
  const response = await api.patch(`/betslips/${betslipId}`, updates);
  return response.data;
};

// Stats API
export const getBetslipStats = async () => {
  const response = await api.get('/betslips/stats');
  return response.data;
};

export default api;
