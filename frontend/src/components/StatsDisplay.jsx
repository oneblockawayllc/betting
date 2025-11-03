import { useState, useEffect } from 'react';
import { getBetslipStats } from '../api';

function StatsDisplay() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      setLoading(true);
      const data = await getBetslipStats();
      setStats(data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching stats:', error);
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="text-gray-400 text-lg">Loading stats...</div>
      </div>
    );
  }

  if (!stats || stats.total_bets === 0) {
    return (
      <div className="card text-center py-12">
        <p className="text-gray-400 text-lg mb-2">No betting history yet</p>
        <p className="text-gray-500 text-sm">Place some bets to see your performance stats</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white mb-2">Performance Stats</h2>
        <p className="text-gray-400">Track your betting success and ROI</p>
      </div>

      {/* Overall Stats */}
      <div className="card">
        <h3 className="text-xl font-semibold text-white mb-4">Overall Performance</h3>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard
            label="Total Bets"
            value={stats.total_bets}
            color="blue"
          />
          <StatCard
            label="Win Rate"
            value={`${stats.win_rate.toFixed(1)}%`}
            color={stats.win_rate > 50 ? 'green' : 'red'}
            subtitle={`${stats.wins}W - ${stats.losses}L - ${stats.pushes}P`}
          />
          <StatCard
            label="ROI"
            value={`${stats.roi.toFixed(1)}%`}
            color={stats.roi > 0 ? 'green' : 'red'}
          />
          <StatCard
            label="Profit/Loss"
            value={`$${stats.total_profit_loss.toFixed(2)}`}
            color={stats.total_profit_loss > 0 ? 'green' : 'red'}
            subtitle={`$${stats.total_wagered.toFixed(2)} wagered`}
          />
        </div>
      </div>

      {/* By Type Stats */}
      <div className="grid md:grid-cols-2 gap-6">
        {/* Straight Bets */}
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-4">Straight Bets</h3>

          {stats.by_type.straight.count === 0 ? (
            <p className="text-gray-400 text-sm">No straight bets yet</p>
          ) : (
            <div className="space-y-3">
              <StatRow
                label="Total"
                value={stats.by_type.straight.count}
              />
              <StatRow
                label="Win Rate"
                value={`${stats.by_type.straight.win_rate.toFixed(1)}%`}
                highlight={stats.by_type.straight.win_rate > 50 ? 'green' : 'red'}
              />
              <StatRow
                label="ROI"
                value={`${stats.by_type.straight.roi.toFixed(1)}%`}
                highlight={stats.by_type.straight.roi > 0 ? 'green' : 'red'}
              />
              <StatRow
                label="Profit/Loss"
                value={`$${stats.by_type.straight.profit_loss.toFixed(2)}`}
                highlight={stats.by_type.straight.profit_loss > 0 ? 'green' : 'red'}
              />
            </div>
          )}
        </div>

        {/* Parlays */}
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-4">Parlays</h3>

          {stats.by_type.parlay.count === 0 ? (
            <p className="text-gray-400 text-sm">No parlays yet</p>
          ) : (
            <div className="space-y-3">
              <StatRow
                label="Total"
                value={stats.by_type.parlay.count}
              />
              <StatRow
                label="Win Rate"
                value={`${stats.by_type.parlay.win_rate.toFixed(1)}%`}
                highlight={stats.by_type.parlay.win_rate > 30 ? 'green' : 'red'}
              />
              <StatRow
                label="ROI"
                value={`${stats.by_type.parlay.roi.toFixed(1)}%`}
                highlight={stats.by_type.parlay.roi > 0 ? 'green' : 'red'}
              />
              <StatRow
                label="Profit/Loss"
                value={`$${stats.by_type.parlay.profit_loss.toFixed(2)}`}
                highlight={stats.by_type.parlay.profit_loss > 0 ? 'green' : 'red'}
              />
            </div>
          )}
        </div>
      </div>

      {/* Insights */}
      <div className="card bg-blue-900 bg-opacity-20 border border-blue-700">
        <h3 className="text-lg font-semibold text-blue-300 mb-3">Insights</h3>
        <div className="space-y-2 text-sm text-blue-200">
          {stats.win_rate > 55 && (
            <p>✓ Excellent win rate! You're beating the market.</p>
          )}
          {stats.roi > 10 && (
            <p>✓ Strong ROI - your strategy is profitable!</p>
          )}
          {stats.total_bets >= 20 && stats.win_rate < 45 && (
            <p>⚠ Win rate below 45% - consider adjusting your strategy.</p>
          )}
          {stats.by_type.parlay.count > 0 &&
            stats.by_type.parlay.roi > stats.by_type.straight.roi && (
              <p>✓ Your parlays are outperforming straight bets!</p>
            )}
          {stats.total_bets < 10 && (
            <p>ℹ Need more bets for statistically significant insights (minimum 20 recommended).</p>
          )}
        </div>
      </div>
    </div>
  );
}

function StatCard({ label, value, color, subtitle }) {
  const colorClasses = {
    blue: 'bg-blue-900 text-blue-300',
    green: 'bg-green-900 text-green-300',
    red: 'bg-red-900 text-red-300',
  };

  return (
    <div className={`rounded-lg p-4 ${colorClasses[color]} bg-opacity-30`}>
      <div className="text-sm font-medium opacity-80 mb-1">{label}</div>
      <div className="text-2xl font-bold">{value}</div>
      {subtitle && <div className="text-xs opacity-60 mt-1">{subtitle}</div>}
    </div>
  );
}

function StatRow({ label, value, highlight }) {
  const highlightClasses = {
    green: 'text-green-400',
    red: 'text-red-400',
  };

  return (
    <div className="flex justify-between items-center">
      <span className="text-gray-400">{label}</span>
      <span className={`font-semibold ${highlight ? highlightClasses[highlight] : 'text-white'}`}>
        {value}
      </span>
    </div>
  );
}

export default StatsDisplay;
