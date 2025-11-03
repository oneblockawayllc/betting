function ParlayBuilder({
  parlayLegs,
  suggestions,
  loadingSuggestions,
  onAddLeg,
  onRemoveLeg,
  onCreateBetslip,
}) {
  const minLegs = 3; // User specified 3 min for parlays

  return (
    <div className="card">
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-xl font-semibold text-white">Parlay Builder</h3>
        {parlayLegs.length > 0 && (
          <button onClick={onCreateBetslip} className="btn-success">
            Create Betslip ({parlayLegs.length} {parlayLegs.length === 1 ? 'Leg' : 'Legs'})
          </button>
        )}
      </div>

      {/* Current Parlay Legs */}
      {parlayLegs.length === 0 ? (
        <div className="text-center py-12 text-gray-400">
          <p className="text-lg mb-2">No legs selected</p>
          <p className="text-sm">Add bets below to start building your parlay</p>
          <p className="text-sm text-gray-500 mt-2">Minimum {minLegs} legs recommended for parlays</p>
        </div>
      ) : (
        <div className="space-y-3 mb-6">
          <h4 className="text-sm font-medium text-gray-400 uppercase">Current Legs:</h4>
          {parlayLegs.map((leg, index) => (
            <div key={index} className="bg-gray-700 rounded-lg p-4 flex justify-between items-center">
              <div className="flex-1">
                <div className="text-white font-semibold">
                  {index + 1}. {leg.recommended_pick}
                </div>
                <div className="text-sm text-gray-400 mt-1">
                  EV: {(leg.ev * 100).toFixed(1)}% | Confidence: {leg.confidence.toFixed(1)}%
                </div>
              </div>
              <button
                onClick={() => onRemoveLeg(index)}
                className="btn-danger text-sm ml-4"
              >
                Remove
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Suggestions Section */}
      {parlayLegs.length > 0 && parlayLegs.length < 10 && (
        <div className="border-t border-gray-700 pt-6 mt-6">
          <h4 className="text-sm font-medium text-gray-400 uppercase mb-4">
            Suggested Next Legs (Combo-Aware):
          </h4>

          {loadingSuggestions ? (
            <div className="text-center py-8 text-gray-400">Loading suggestions...</div>
          ) : suggestions.length === 0 ? (
            <div className="text-center py-8 text-gray-400">
              No qualified suggestions available
            </div>
          ) : (
            <div className="space-y-3">
              {suggestions.map((suggestion, index) => (
                <div
                  key={index}
                  className="bg-gray-700 rounded-lg p-4 hover:bg-gray-600 transition-colors"
                >
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <div className="text-white font-semibold mb-2">
                        {suggestion.recommended_pick}
                      </div>

                      <div className="grid grid-cols-2 gap-2 text-sm mb-2">
                        <div className="text-gray-400">
                          <span className="text-gray-500">EV:</span> {(suggestion.ev * 100).toFixed(1)}%
                        </div>
                        <div className="text-gray-400">
                          <span className="text-gray-500">Confidence:</span> {suggestion.confidence.toFixed(1)}%
                        </div>
                        <div className="text-gray-400">
                          <span className="text-gray-500">Base Score:</span> {suggestion.base_score?.toFixed(1)}
                        </div>
                        <div className="text-gray-400">
                          <span className="text-gray-500">Diversity:</span> {(suggestion.diversity_multiplier * 100).toFixed(0)}%
                        </div>
                      </div>

                      <div className="text-sm text-blue-400 mt-2">
                        {suggestion.reasoning}
                      </div>
                    </div>

                    <button
                      onClick={() => onAddLeg(suggestion)}
                      className="btn-primary text-sm ml-4"
                    >
                      Add Leg
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Parlay Info */}
      {parlayLegs.length >= minLegs && (
        <div className="mt-6 bg-green-900 bg-opacity-20 border border-green-700 rounded-lg p-4">
          <div className="text-green-400 text-sm">
            ✓ Parlay ready ({parlayLegs.length} legs) - Click "Create Betslip" when satisfied
          </div>
        </div>
      )}

      {parlayLegs.length > 0 && parlayLegs.length < minLegs && (
        <div className="mt-6 bg-yellow-900 bg-opacity-20 border border-yellow-700 rounded-lg p-4">
          <div className="text-yellow-400 text-sm">
            Add {minLegs - parlayLegs.length} more {minLegs - parlayLegs.length === 1 ? 'leg' : 'legs'} to reach minimum parlay size
          </div>
        </div>
      )}
    </div>
  );
}

export default ParlayBuilder;
