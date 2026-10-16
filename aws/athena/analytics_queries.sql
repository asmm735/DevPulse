-- Add AND year='2026' AND month='10' AND day='14' (the latest run) to avoid double counting older runs.
SELECT repository, issue_number, topic, priority_score FROM devpulse.issue_intelligence
WHERE priority_level='HIGH' ORDER BY priority_score DESC LIMIT 20;

SELECT topic, COUNT(*) AS issue_count, ROUND(AVG(avg_sentiment),3) AS sentiment
FROM devpulse.issue_intelligence GROUP BY topic ORDER BY issue_count DESC;

SELECT repository, health_score, negative_percentage, high_priority_issues FROM devpulse.repository_health ORDER BY health_score DESC;
