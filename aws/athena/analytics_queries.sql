-- DevPulse Analytics Queries
-- Run each query separately in Amazon Athena.

-- 1. Overall sentiment distribution
SELECT
    repository,
    sentiment_label,
    COUNT(*) AS comment_count,
    ROUND(AVG(vader_compound), 3) AS avg_compound_sentiment
FROM devpulse.github_sentiment
GROUP BY repository, sentiment_label
ORDER BY repository, comment_count DESC;


-- 2. Daily sentiment trend
SELECT
    repository,
    date,
    records,
    negative_records,
    ROUND(avg_sentiment, 3) AS avg_sentiment
FROM devpulse.daily_sentiment
ORDER BY date DESC, repository;


-- 3. High-priority issues by repository
SELECT
    repository,
    priority_level,
    COUNT(*) AS issue_count,
    ROUND(AVG(priority_score), 2) AS avg_priority_score,
    ROUND(AVG(negative_ratio), 3) AS avg_negative_ratio
FROM devpulse.issue_intelligence
GROUP BY repository, priority_level
ORDER BY repository, avg_priority_score DESC;


-- 4. Repository health overview
SELECT
    repository,
    date,
    total_issues,
    open_issues,
    closed_issues,
    ROUND(avg_sentiment, 3) AS avg_sentiment,
    negative_percentage,
    high_priority_issues,
    health_score
FROM devpulse.repository_health
ORDER BY date DESC, health_score ASC;


-- 5. Most discussed topics
SELECT
    repository,
    topic,
    SUM(issue_count) AS total_issues,
    ROUND(AVG(pct_change), 2) AS avg_pct_change
FROM devpulse.topic_trends
GROUP BY repository, topic
ORDER BY total_issues DESC
LIMIT 20;


-- 6. Issues needing attention
SELECT
    repository,
    issue_number,
    title,
    state,
    topic,
    avg_sentiment,
    negative_ratio,
    comment_count,
    priority_score,
    priority_level
FROM devpulse.issue_intelligence
WHERE LOWER(priority_level) IN ('high', 'critical')
ORDER BY priority_score DESC
LIMIT 100;

-- Add AND year='2026' AND month='10' AND day='14' (the latest run) to avoid double counting older runs.
SELECT repository, issue_number, topic, priority_score FROM devpulse.issue_intelligence
WHERE priority_level='HIGH' ORDER BY priority_score DESC LIMIT 20;

SELECT topic, COUNT(*) AS issue_count, ROUND(AVG(avg_sentiment),3) AS sentiment
FROM devpulse.issue_intelligence GROUP BY topic ORDER BY issue_count DESC;

SELECT repository, health_score, negative_percentage, high_priority_issues FROM devpulse.repository_health ORDER BY health_score DESC;
