import { useState } from 'react';
import BetsOfTheDay from './components/BetsOfTheDay';
import BetslipManager from './components/BetslipManager';
import StatsDisplay from './components/StatsDisplay';

function App() {
  const [activeTab, setActiveTab] = useState('bets');

  return (
    <div className="min-h-screen bg-gray-900">
      {/* Header */}
      <header className="bg-gray-800 border-b border-gray-700 shadow-lg">
        <div className="container mx-auto px-4 py-4">
          <h1 className="text-3xl font-bold text-white">Betting Dashboard</h1>
          <p className="text-gray-400 mt-1">Market Intelligence + Combo-Aware Parlays</p>
        </div>
      </header>

      {/* Navigation */}
      <nav className="bg-gray-800 border-b border-gray-700">
        <div className="container mx-auto px-4">
          <div className="flex space-x-4 py-3">
            <button
              onClick={() => setActiveTab('bets')}
              className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                activeTab === 'bets'
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-400 hover:text-white hover:bg-gray-700'
              }`}
            >
              Bets of the Day
            </button>
            <button
              onClick={() => setActiveTab('betslips')}
              className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                activeTab === 'betslips'
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-400 hover:text-white hover:bg-gray-700'
              }`}
            >
              My Betslips
            </button>
            <button
              onClick={() => setActiveTab('stats')}
              className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                activeTab === 'stats'
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-400 hover:text-white hover:bg-gray-700'
              }`}
            >
              Performance Stats
            </button>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        {activeTab === 'bets' && <BetsOfTheDay />}
        {activeTab === 'betslips' && <BetslipManager />}
        {activeTab === 'stats' && <StatsDisplay />}
      </main>
    </div>
  );
}

export default App;
