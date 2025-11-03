import { useState, useEffect } from 'react';
import { getBetslips, updateBetslip } from '../api';

function BetslipManager() {
  const [betslips, setBetslips] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all'); // all, pending, won, lost, push
  const [editingBetslip, setEditingBetslip] = useState(null);

  useEffect(() => {
    fetchBetslips();
  }, [filter]);

  const fetchBetslips = async () => {
    try {
      setLoading(true);
      const statusFilter = filter === 'all' ? null : filter;
      const data = await getBetslips(statusFilter, 50);
      setBetslips(data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching betslips:', error);
      setLoading(false);
    }
  };

  const handleUpdateResult = async (betslipId, updates) => {
    try {
      await updateBetslip(betslipId, updates);

      // Refresh list
      await fetchBetslips();
      setEditingBetslip(null);

      alert('Betslip updated successfully!');
    } catch (error) {
      console.error('Error updating betslip:', error);
      alert('Failed to update betslip');
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="text-gray-400 text-lg">Loading betslips...</div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-white mb-2">My Betslips</h2>
          <p className="text-gray-400">Track your bets and enter results</p>
        </div>

        {/* Filter */}
        <div className="flex space-x-2">
          {['all', 'pending', 'won', 'lost', 'push'].map((status) => (
            <button
              key={status}
              onClick={() => setFilter(status)}
              className={`px-3 py-1 rounded-lg text-sm font-medium transition-colors ${
                filter === status
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-700 text-gray-400 hover:bg-gray-600'
              }`}
            >
              {status.charAt(0).toUpperCase() + status.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {/* Betslips List */}
      {betslips.length === 0 ? (
        <div className="card text-center py-12 text-gray-400">
          <p>No betslips found</p>
        </div>
      ) : (
        <div className="space-y-4">
          {betslips.map((betslip) => (
            <div key={betslip.id} className="card">
              <div className="flex justify-between items-start mb-4">
                <div>
                  <div className="flex items-center space-x-3">
                    <span className="text-lg font-semibold text-white">
                      {betslip.slip_type === 'parlay' ? 'Parlay' : 'Straight Bet'}
                    </span>
                    <span
                      className={`px-2 py-1 rounded text-xs font-medium ${
                        betslip.status === 'won'
                          ? 'bg-green-900 text-green-300'
                          : betslip.status === 'lost'
                          ? 'bg-red-900 text-red-300'
                          : betslip.status === 'push'
                          ? 'bg-gray-700 text-gray-300'
                          : 'bg-yellow-900 text-yellow-300'
                      }`}
                    >
                      {betslip.status.toUpperCase()}
                    </span>
                  </div>
                  <p className="text-sm text-gray-400 mt-1">
                    {new Date(betslip.created_at).toLocaleDateString()}
                  </p>
                </div>

                {betslip.status === 'pending' && (
                  <button
                    onClick={() => setEditingBetslip(betslip.id)}
                    className="btn-primary text-sm"
                  >
                    Enter Result
                  </button>
                )}
              </div>

              {/* Legs */}
              <div className="space-y-2 mb-4">
                {JSON.parse(betslip.legs).map((leg, index) => (
                  <div key={index} className="bg-gray-700 rounded p-3 text-sm">
                    <div className="text-white font-medium">{leg.recommended_pick}</div>
                    <div className="text-gray-400 text-xs mt-1">
                      EV: {(leg.ev * 100).toFixed(1)}% | Confidence: {leg.confidence.toFixed(1)}%
                    </div>
                  </div>
                ))}
              </div>

              {/* Wager Info */}
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-gray-400">Wager:</span>{' '}
                  <span className="text-white font-medium">
                    ${betslip.wager_amount?.toFixed(2) || 'Not set'}
                  </span>
                </div>
                <div>
                  <span className="text-gray-400">To Win:</span>{' '}
                  <span className="text-white font-medium">
                    ${betslip.actual_to_win?.toFixed(2) || betslip.expected_payout?.toFixed(2) || 'TBD'}
                  </span>
                </div>
                {betslip.profit_loss !== null && (
                  <>
                    <div>
                      <span className="text-gray-400">Profit/Loss:</span>{' '}
                      <span
                        className={`font-medium ${
                          betslip.profit_loss > 0 ? 'text-green-400' : 'text-red-400'
                        }`}
                      >
                        ${betslip.profit_loss.toFixed(2)}
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-400">ROI:</span>{' '}
                      <span
                        className={`font-medium ${
                          betslip.roi > 0 ? 'text-green-400' : 'text-red-400'
                        }`}
                      >
                        {betslip.roi.toFixed(1)}%
                      </span>
                    </div>
                  </>
                )}
              </div>

              {/* Edit Result Form */}
              {editingBetslip === betslip.id && (
                <div className="mt-4 p-4 bg-gray-700 rounded-lg">
                  <h4 className="text-white font-semibold mb-3">Enter Result</h4>
                  <ResultForm
                    betslip={betslip}
                    onSubmit={(updates) => handleUpdateResult(betslip.id, updates)}
                    onCancel={() => setEditingBetslip(null)}
                  />
                </div>
              )}

              {betslip.notes && (
                <div className="mt-4 text-sm text-gray-400 italic">
                  Notes: {betslip.notes}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function ResultForm({ betslip, onSubmit, onCancel }) {
  const [actualToWin, setActualToWin] = useState(betslip.actual_to_win || '');
  const [status, setStatus] = useState('');
  const [notes, setNotes] = useState(betslip.notes || '');

  const handleSubmit = (e) => {
    e.preventDefault();

    if (!status) {
      alert('Please select a result');
      return;
    }

    onSubmit({
      actual_to_win: actualToWin ? parseFloat(actualToWin) : null,
      status,
      notes: notes || null,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-gray-300 mb-1">
          Actual To Win (if odds differed)
        </label>
        <input
          type="number"
          step="0.01"
          value={actualToWin}
          onChange={(e) => setActualToWin(e.target.value)}
          className="w-full px-3 py-2 bg-gray-600 text-white rounded-lg focus:ring-2 focus:ring-blue-500"
          placeholder="Enter actual payout"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-300 mb-1">Result *</label>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="w-full px-3 py-2 bg-gray-600 text-white rounded-lg focus:ring-2 focus:ring-blue-500"
          required
        >
          <option value="">Select result...</option>
          <option value="won">Won</option>
          <option value="lost">Lost</option>
          <option value="push">Push</option>
        </select>
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-300 mb-1">Notes (optional)</label>
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          className="w-full px-3 py-2 bg-gray-600 text-white rounded-lg focus:ring-2 focus:ring-blue-500"
          rows="2"
          placeholder="Any notes about this bet..."
        />
      </div>

      <div className="flex space-x-2">
        <button type="submit" className="btn-success flex-1">
          Submit Result
        </button>
        <button type="button" onClick={onCancel} className="btn-secondary flex-1">
          Cancel
        </button>
      </div>
    </form>
  );
}

export default BetslipManager;
