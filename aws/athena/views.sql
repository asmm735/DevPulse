-- Run each statement separately in Athena (database: devpulse).
-- Each view keeps only the LATEST upload partition, so re-running the pipeline never double counts in Power BI.

CREATE OR REPLACE VIEW devpulse.v_github_sentiment AS
SELECT * FROM devpulse.github_sentiment
WHERE concat(year, month, day) = (SELECT max(concat(year, month, day)) FROM devpulse.github_sentiment);

CREATE OR REPLACE VIEW devpulse.v_issue_intelligence AS
SELECT * FROM devpulse.issue_intelligence
WHERE concat(year, month, day) = (SELECT max(concat(year, month, day)) FROM devpulse.issue_intelligence);

CREATE OR REPLACE VIEW devpulse.v_repository_health AS
SELECT * FROM devpulse.repository_health
WHERE concat(year, month, day) = (SELECT max(concat(year, month, day)) FROM devpulse.repository_health);

CREATE OR REPLACE VIEW devpulse.v_daily_sentiment AS
SELECT * FROM devpulse.daily_sentiment
WHERE concat(year, month, day) = (SELECT max(concat(year, month, day)) FROM devpulse.daily_sentiment);

CREATE OR REPLACE VIEW devpulse.v_topic_trends AS
SELECT * FROM devpulse.topic_trends
WHERE concat(year, month, day) = (SELECT max(concat(year, month, day)) FROM devpulse.topic_trends);

CREATE OR REPLACE VIEW devpulse.v_alerts AS
SELECT * FROM devpulse.alerts
WHERE concat(year, month, day) = (SELECT max(concat(year, month, day)) FROM devpulse.alerts);

CREATE OR REPLACE VIEW devpulse.v_release_impact AS
SELECT * FROM devpulse.release_impact
WHERE concat(year, month, day) = (SELECT max(concat(year, month, day)) FROM devpulse.release_impact);

-- Sanity check: should return one row per table-day you uploaded
SELECT year, month, day, COUNT(*) AS rows_loaded FROM devpulse.issue_intelligence GROUP BY 1,2,3 ORDER BY 1,2,3;
