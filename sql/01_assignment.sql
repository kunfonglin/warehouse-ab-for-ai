-- 01_assignment.sql — deterministic, sticky user-level A/B split
-- Dialect: BigQuery. One row per user, assigned once, never re-rolled.
--
-- WHY hash-based (not RAND()): a user must land in the SAME variant every time
-- they appear, across days and across query re-runs. Hashing a stable user_id
-- with the experiment name as salt gives a stable 50/50 split with no state table
-- to maintain.

CREATE OR REPLACE TABLE analytics.ab_assignment_ai_prompt_v1 AS
WITH exposed_users AS (
  -- the population eligible for this experiment: users who actually hit the
  -- AI feature in the window (don't assign users who never saw it — dilutes power)
  SELECT DISTINCT user_id, MIN(event_ts) AS first_exposed_ts
  FROM analytics.feature_events
  WHERE feature = 'ai_prompt'
    AND event_ts >= TIMESTAMP('2026-06-21')   -- experiment start
  GROUP BY user_id
)
SELECT
  user_id,
  first_exposed_ts,
  -- stable 50/50: hash(user_id + salt) -> bucket. Change the salt per experiment.
  IF(MOD(ABS(FARM_FINGERPRINT(CONCAT(CAST(user_id AS STRING), '|ai_prompt_v1'))), 100) < 50,
     'control', 'treatment') AS variant
FROM exposed_users;

-- Sanity check the split is ~50/50 before trusting downstream:
-- SELECT variant, COUNT(*) FROM analytics.ab_assignment_ai_prompt_v1 GROUP BY variant;
