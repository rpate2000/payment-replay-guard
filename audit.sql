WITH windows(window) AS (VALUES(1),(5),(10),(15),(20),(30)),
cohorts(cohort) AS (VALUES('All'),('Wire'),('ACH'),('Instant'))
SELECT cohort, window, SUM(n) AS events,
 SUM(CASE WHEN is_replay=1 THEN n ELSE 0 END) AS replays,
 SUM(CASE WHEN minutes<=window AND score>=80 AND is_replay=1 THEN n ELSE 0 END) AS true_holds,
 SUM(CASE WHEN minutes<=window AND score>=80 AND is_replay=0 THEN n ELSE 0 END) AS false_holds,
 SUM(CASE WHEN (minutes>window OR score<80) AND is_replay=1 THEN n ELSE 0 END) AS missed_replays
FROM windows CROSS JOIN cohorts JOIN evidence
 ON cohort='All' OR cohort=channel
GROUP BY cohort,window ORDER BY CASE cohort WHEN 'All' THEN 0 ELSE 1 END,cohort,window;
