-- 03_significance.sql — two-proportion z-test + 95% CI + guardrail gate
-- Dialect: BigQuery.
--
-- Reads the rollup from 02. Computes whether the lift in the PRIMARY metric is
-- statistically significant (not noise), reports the confidence interval (read
-- THIS, not just the point estimate), and surfaces guardrail deltas so a human
-- can refuse to ship even on a "significant win" if a guardrail broke.

WITH r AS (
  SELECT
    MAX(IF(variant='control',   completion_rate, NULL)) AS p_c,
    MAX(IF(variant='treatment', completion_rate, NULL)) AS p_t,
    MAX(IF(variant='control',   n_users, NULL))         AS n_c,
    MAX(IF(variant='treatment', n_users, NULL))         AS n_t,
    MAX(IF(variant='control',   safety_flag_rate, NULL))  AS safety_c,
    MAX(IF(variant='treatment', safety_flag_rate, NULL))  AS safety_t,
    MAX(IF(variant='control',   retention_7d_rate, NULL)) AS ret_c,
    MAX(IF(variant='treatment', retention_7d_rate, NULL)) AS ret_t
  FROM (
    -- inline the 02 rollup here, or SELECT * FROM a materialized rollup table
    SELECT * FROM analytics.ab_rollup_ai_prompt_v1
  )
),
stats AS (
  SELECT
    *,
    (p_t - p_c) AS lift,
    -- pooled standard error for a two-proportion test
    SQRT( ((p_c*(1-p_c))/n_c) + ((p_t*(1-p_t))/n_t) ) AS se
  FROM r
)
SELECT
  ROUND(p_c, 4)  AS control_rate,
  ROUND(p_t, 4)  AS treatment_rate,
  ROUND(lift, 4) AS abs_lift,
  ROUND(SAFE_DIVIDE(lift, se), 2)              AS z_score,
  -- significant at 95% two-sided if |z| > 1.96
  IF(ABS(SAFE_DIVIDE(lift, se)) > 1.96, 'SIGNIFICANT', 'not significant') AS verdict_95,
  ROUND(lift - 1.96*se, 4) AS ci95_low,   -- read the WHOLE interval, not the point
  ROUND(lift + 1.96*se, 4) AS ci95_high,
  -- guardrail gate: TRUE = a guardrail moved the wrong way, do NOT ship even if significant
  (safety_t > safety_c) AS guardrail_safety_breached,
  (ret_t    < ret_c)    AS guardrail_retention_breached
FROM stats;
