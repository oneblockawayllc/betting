import { useState, useEffect } from 'react';
import { getRecommendations, suggestNextLeg, createBetslip } from '../api';
import ParlayBuilder from './ParlayBuilder';

function BetsOfTheDay() {
  const [loading, setLoading] = useState(true);
  const [straightBets, setStraightBets] = useState([]);
  const [parlayLegs, setParlayLegs] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [loadingSuggestions, setLoadingSuggestions] = useState(false);

  useEffect(() => {
    fetchRecommendations();
  }, []);

  const fetchRecommendations = async () => {
    try {
      setLoading(true);
      const response = await fetch('http://localhost:8000/api/recommendations/best-today');
      const data = await response.json();

      // Set top straight bets (ranked by confidence)
      setStraightBets(data.top_straight_bets || []);

      // Initialize with empty parlay
      setParlayLegs([]);

      setLoading(false);
    } catch (error) {
      console.error('Error fetching best bets:', error);
      setLoading(false);
    }
  };

  const handleAddLeg = async (bet) => {
    const newLegs = [...parlayLegs, bet];
    setParlayLegs(newLegs);

    // Fetch next suggestions
    await fetchNextSuggestions(newLegs);
  };

  const handleRemoveLeg = async (index) => {
    const newLegs = parlayLegs.filter((_, i) => i !== index);
    setParlayLegs(newLegs);

    // Fetch next suggestions with updated legs
    if (newLegs.length > 0) {
      await fetchNextSuggestions(newLegs);
    } else {
      setSuggestions([]);
    }
  };

  const fetchNextSuggestions = async (legs) => {
    try {
      setLoadingSuggestions(true);
      const data = await suggestNextLeg(legs, 5);
      setSuggestions(data.suggestions || []);
      setLoadingSuggestions(false);
    } catch (error) {
      console.error('Error fetching suggestions:', error);
      setLoadingSuggestions(false);
    }
  };

  const handleCreateBetslip = async () => {
    if (parlayLegs.length === 0) {
      alert('Add at least one bet to create a betslip');
      return;
    }

    try {
      const slipType = parlayLegs.length === 1 ? 'straight' : 'parlay';
      await createBetslip(slipType, parlayLegs);

      alert('Betslip created successfully!');

      // Reset parlay builder
      setParlayLegs([]);
      setSuggestions([]);
    } catch (error) {
      console.error('Error creating betslip:', error);
      alert('Failed to create betslip');
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="text-gray-400 text-lg">Loading bets...</div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white mb-2">Today's Bets</h2>
        <p className="text-gray-400">Market intelligence-driven recommendations</p>
      </div>

      {/* Top Straight Bets */}
      <div className="card">
        <h3 className="text-xl font-semibold text-white mb-4">Top 3 Straight Bets Today</h3>

        {straightBets.length === 0 ? (
          <p className="text-gray-400">No qualified bets today</p>
        ) : (
          <div className="space-y-3">
            {straightBets.map((bet) => (
              <div key={bet.rank} className="bg-gray-700 rounded-lg p-4">
                <div className="flex justify-between items-start mb-3">
                  <div>
                    <div className="flex items-center gap-3">
                      <span className="text-3xl font-bold text-blue-400">#{bet.rank}</span>
                      <div>
                        <div className="text-white font-semibold text-lg">{bet.pick}</div>
                        <div className="text-gray-400 text-sm">{bet.game}</div>
                      </div>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-lg font-bold text-white">
                      {bet.odds > 0 ? '+' : ''}{bet.odds}
                    </div>
                    <div className="text-sm text-gray-400">{bet.confidence}% confidence</div>
                    <div className="text-sm text-green-400">+{bet.ev}% EV</div>
                  </div>
                </div>
                <button
                  onClick={() => handleAddLeg(bet)}
                  className="btn-primary text-sm w-full"
                >
                  Add to Parlay
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Interactive Parlay Builder */}
      <ParlayBuilder
        parlayLegs={parlayLegs}
        suggestions={suggestions}
        loadingSuggestions={loadingSuggestions}
        onAddLeg={handleAddLeg}
        onRemoveLeg={handleRemoveLeg}
        onCreateBetslip={handleCreateBetslip}
      />
    </div>
  );
}

export default BetsOfTheDay;
