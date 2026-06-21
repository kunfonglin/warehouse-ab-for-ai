-- 02_metric_rollup.sql — per-variant rollup of primary metric + guardrails
-- Dialect: BigQuery.
--
-- The point of this file: NEVER report the primary metric alone. An AI feature
-- can lift completion while quietly hurting a safety floor or retention. Roll up
-- the primary metric AND every guardrail side by side, per variant, so step 03
-- can refuse to ship on a guardrail breach.

WITH assigned AS (
  SELECT user_id, variant FROM analytics.ab_assignment_ai_prompt_v1
),
outcomes AS (
  SELECT
    a.variant,
    a.user_id,
    -- PRIMARY: did the user complete the AI-assisted task?
    MAX(IF(o.event = 'task_completed', 1, 0))            AS completed,
    -- GUARDRAIL 1: any safety/refusal/bad-output flag (must NOT rise)
    MAX(IF(o.event = 'safety_flag', 1, 0))               AS safety_flagged,
    -- GUARDRAIL 2: did the user return within 7 days (retention must NOT drop)
    MAX(IF(o.event = 'returned_7d', 1, 0))               AS retained_7d
  FROM assigned a
  LEFT JOIN analytics.feature_events o USING (user_id)
  GROUP BY a.variant, a.user_id
)
SELECT
  variant,
  COUNT(*)                              AS n_users,
  -- primary
  SUM(completed)                        AS n_completed,
  SAFE_DIVIDE(SUM(completed), COUNT(*)) AS completion_rate,
  -- guardrails
  SAFE_DIVIDE(SUM(safety_flagged), COUNT(*)) AS safety_flag_rate,
  SAFE_DIVIDE(SUM(retained_7d),    COUNT(*)) AS retention_7d_rate
FROM outcomes
GROUP BY variant
ORDER BY variant;
