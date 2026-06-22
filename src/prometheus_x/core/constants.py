"""Prometheus X — Centralized Constants

All magic numbers extracted here for configurability and maintainability.
"""

# === Evolution ===
AGENT_CEILING = 0.45  # Maximum single-agent rate before team optimization
LATERAL_PROBABILITY = 0.2  # Probability of lateral exploration per genome
REVERSE_PROBABILITY = 0.1  # Probability of reverse simplification
REVERSE_MIN_AGE = 5  # Minimum genome age before reverse is considered
ADAPTIVE_HIGH_THRESHOLD = 0.5  # Population avg fitness above this  reduce mutation
ADAPTIVE_LOW_THRESHOLD = 0.3  # Population avg fitness below this  increase mutation
MUTATION_RATE_MIN = 0.01
MUTATION_RATE_MAX = 0.5
MUTATION_RATE_DECREASE = 0.95
MUTATION_RATE_INCREASE = 1.05
STAGNATION_THRESHOLD = 0.01  # Fitness range below this = stagnation
STAGNATION_COUNT_THRESHOLD = 3  # Consecutive stagnation generations before redirect

# === Safety ===
SLOP_PASS_THRESHOLD = 35  # CodeSlopDetector total score threshold (out of 50)
SLOP_MAX_SCORE = 50
CIRCUIT_BREAKER_FAILURE_THRESHOLD = 5
CIRCUIT_BREAKER_RECOVERY_TIMEOUT = 30.0  # seconds
CIRCUIT_BREAKER_HALF_OPEN_LIMIT = 2
FORBIDDEN_OPS_COOLDOWN_VIOLATIONS = 3  # Trigger attack alert after N violations

# === Governance ===
AUTONOMY_FREQUENCY_LIMIT = 10  # Max actions per hour per action type
AUTONOMY_FREQUENCY_WINDOW = 3600  # 1 hour in seconds
TRUST_SOURCE_THRESHOLD = 2  # Sources needed for HIGH_SIGNAL
TRUST_DECAY_MAX_AGE_DAYS = 30  # Days before unused VERIFIED trust decays
GRILL_QUESTIONS_COUNT = 7
GRILL_THRESHOLDS = [0.4, 0.6, 0.8]  # Per-round thresholds

# === Lifecycle ===
WEIBULL_EXPIRY_THRESHOLD = 0.05  # Retention below this  expire
ZERO_LLM_PROMOTE_AFTER = 5  # Consecutive hits to promote tier
ZERO_LLM_DECAY_DAYS = 30  # Days since last access to trigger decay
ZERO_LLM_FORGET_UTILILITY = 0.3  # Importance below this + no access  forget
BANK_MIGRATION_MIN_CONFIDENCE_WORKING = 0.5
BANK_MIGRATION_MIN_ACCESS_WORKING = 2
BANK_MIGRATION_MIN_AGE_WORKING_DAYS = 1
CASES_TO_SKILLS_MIN_CASES = 3

# === Retrieval ===
RRF_K = 60  # RRF constant
MMR_LAMBDA = 0.7  # MMR balance between relevance and diversity
VECTOR_SEARCH_TIER_LIMIT = 200  # Max entries per tier in vector search
GRAPH_SEARCH_FTS_LIMIT = 10  # Max FTS hits per entity in graph search
RETENTION_MIN = 0.05  # Minimum retention to keep memory
CACHE_TTL = 300.0  # Cache time-to-live in seconds

# === Monitor ===
ANOMALY_Z_THRESHOLD = 2.5  # Z-score threshold for anomaly detection
ANOMALY_WINDOW_SIZE = 100  # Sliding window size for Z-score
MONOTONIC_WINDOW = 10  # Points to check for monotonic patterns
TREND_MIN_SAMPLES = 10  # Minimum samples for trend prediction
CORAL_CONSOLIDATION_INTERVAL = 10  # Tasks between consolidation cycles
CORAL_MIN_NOTES = 3  # Minimum notes for consolidation
CORAL_SUCCESS_RATE_THRESHOLD = 0.4  # Below this  redirect
CORAL_REDIRECT_FITNESS_LOW = 0.2
CORAL_REDIRECT_FITNESS_MEDIUM = 0.4

# === Organs ===
DNA_COMPLEXITY_THRESHOLD = 0.7  # Above this  simplify candidate
DNA_QUALITY_THRESHOLD = 0.5  # Below this  doc enhance candidate
DNA_RISK_THRESHOLD = 0.5  # Above this  security fix candidate
GUARD_SAFETY_THRESHOLD = 0.7  # Non-negotiable safety gate
GUARD_PROMOTION_THRESHOLD = 0.6  # Composite score for promotion
POOL_SAFETY_WEIGHT = 0.4
POOL_BENCHMARK_WEIGHT = 0.3
POOL_FITNESS_WEIGHT = 0.3

# === DreamCycle ===
DREAM_MIN_NOTES = 3  # Minimum notes for dream consolidation
DREAM_PATTERN_MIN_COUNT = 2  # Minimum pattern occurrences
DREAM_SKILL_CONFIDENCE_THRESHOLD = 0.3
DREAM_ENTROPY_BASE = 0.0

# === Speculative ===
SPECULATIVE_EARLY_TERMINATION_THRESHOLD = 0.1

# === Preflection ===
PREFLECTION_UCB_EXPLORATION = 1.5
PREFLECTION_UNEXPLORED_PRIORITY = float("inf")

# === MARS ===
MARS_EVENT_BUFFER_SIZE = 100
MARS_CONSOLIDATE_MIN_SIGNALS = 2
MARS_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "can", "shall", "to", "of", "in", "for",
    "on", "with", "at", "by", "from", "as", "into", "through", "during",
    "before", "after", "and", "but", "or", "nor", "not", "so", "yet",
    "both", "either", "neither", "each", "every", "all", "any", "few",
    "more", "most", "other", "some", "such", "no", "only", "own", "same",
    "than", "too", "very", "just", "about", "above", "below", "up",
    "down", "out", "off", "over", "under", "again", "further", "then",
    "once", "here", "there", "when", "where", "why", "how",
}

# === DDTree ===
DDTREE_BLOCK_SIZE = 8
DDTREE_MAX_DEPTH = 3
DDTREE_BEAM_WIDTH = 8
DDTREE_TEMPERATURE = 1.0
DDTREE_VERIFICATION_THRESHOLD = 0.5
DDTREE_BUILDER_CHILDREN = 3
DDTREE_BUILDER_PROBABILITY_DECAY = 0.5

# === Schema ===
WEIBULL_PARAMS = {
    "working":   {"lambda": 7.0,   "k": 1.5, "description": "rapid_decay_slow_tail"},
    "episodic":  {"lambda": 30.0,  "k": 0.8, "description": "exponential_like"},
    "semantic":  {"lambda": 90.0,  "k": 1.2, "description": "resistant_then_rapid"},
    "procedural":{"lambda": 365.0, "k": 1.5, "description": "skill_retention"},
    "archive":   {"lambda": 1095.0,"k": 2.0, "description": "near_permanent"},
}

# === Ecosystem ===
LV_CARRYING_CAPACITY = 1.0
LV_BASE_GROWTH_RATE = 0.1
EDRE_LYAPUNOV_WINDOW = 10
EDRE_MAX_REGRESSION_RATE = 0.1
EDRE_EPSILON_NASH = 0.05
