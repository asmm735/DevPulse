CREATE DATABASE IF NOT EXISTS devpulse;

CREATE EXTERNAL TABLE IF NOT EXISTS devpulse.github_sentiment (
  `repository` string,
  `issue_id` bigint,
  `issue_number` bigint,
  `comment_id` bigint,
  `source` string,
  `author` string,
  `created_at` string,
  `text` string,
  `vader_positive` double,
  `vader_negative` double,
  `vader_neutral` double,
  `vader_compound` double,
  `sentiment_label` string,
  `processed_at` string
)
PARTITIONED BY (year string, month string, day string)
STORED AS PARQUET
LOCATION 's3://devpulse-asmita-2026/processed/github_sentiment/'
TBLPROPERTIES (
  'projection.enabled'='true',
  'projection.year.type'='integer', 'projection.year.range'='2024,2035',
  'projection.month.type'='integer', 'projection.month.range'='1,12', 'projection.month.digits'='2',
  'projection.day.type'='integer', 'projection.day.range'='1,31', 'projection.day.digits'='2',
  'storage.location.template'='s3://devpulse-asmita-2026/processed/github_sentiment/year=${year}/month=${month}/day=${day}/'
);

CREATE EXTERNAL TABLE IF NOT EXISTS devpulse.issue_intelligence (
  `repository` string,
  `issue_id` bigint,
  `issue_number` bigint,
  `title` string,
  `state` string,
  `labels` string,
  `created_at` string,
  `topic` string,
  `topic_keywords` string,
  `avg_sentiment` double,
  `negative_ratio` double,
  `comment_count` bigint,
  `reaction_count` bigint,
  `issue_age_days` bigint,
  `priority_score` double,
  `priority_level` string,
  `repo_percentile` double,
  `attention_tier` string
)
PARTITIONED BY (year string, month string, day string)
STORED AS PARQUET
LOCATION 's3://devpulse-asmita-2026/processed/issue_intelligence/'
TBLPROPERTIES (
  'projection.enabled'='true',
  'projection.year.type'='integer', 'projection.year.range'='2024,2035',
  'projection.month.type'='integer', 'projection.month.range'='1,12', 'projection.month.digits'='2',
  'projection.day.type'='integer', 'projection.day.range'='1,31', 'projection.day.digits'='2',
  'storage.location.template'='s3://devpulse-asmita-2026/processed/issue_intelligence/year=${year}/month=${month}/day=${day}/'
);

CREATE EXTERNAL TABLE IF NOT EXISTS devpulse.repository_health (
  `repository` string,
  `date` string,
  `total_issues` bigint,
  `open_issues` bigint,
  `closed_issues` bigint,
  `avg_sentiment` double,
  `negative_percentage` double,
  `high_priority_issues` bigint,
  `top_topic` string,
  `sentiment_score` bigint,
  `resolution_score` bigint,
  `priority_score` bigint,
  `feedback_score` bigint,
  `health_score` bigint
)
PARTITIONED BY (year string, month string, day string)
STORED AS PARQUET
LOCATION 's3://devpulse-asmita-2026/processed/repository_health/'
TBLPROPERTIES (
  'projection.enabled'='true',
  'projection.year.type'='integer', 'projection.year.range'='2024,2035',
  'projection.month.type'='integer', 'projection.month.range'='1,12', 'projection.month.digits'='2',
  'projection.day.type'='integer', 'projection.day.range'='1,31', 'projection.day.digits'='2',
  'storage.location.template'='s3://devpulse-asmita-2026/processed/repository_health/year=${year}/month=${month}/day=${day}/'
);

CREATE EXTERNAL TABLE IF NOT EXISTS devpulse.daily_sentiment (
  `repository` string,
  `date` date,
  `avg_sentiment` double,
  `records` bigint,
  `negative_records` bigint
)
PARTITIONED BY (year string, month string, day string)
STORED AS PARQUET
LOCATION 's3://devpulse-asmita-2026/processed/daily_sentiment/'
TBLPROPERTIES (
  'projection.enabled'='true',
  'projection.year.type'='integer', 'projection.year.range'='2024,2035',
  'projection.month.type'='integer', 'projection.month.range'='1,12', 'projection.month.digits'='2',
  'projection.day.type'='integer', 'projection.day.range'='1,31', 'projection.day.digits'='2',
  'storage.location.template'='s3://devpulse-asmita-2026/processed/daily_sentiment/year=${year}/month=${month}/day=${day}/'
);

CREATE EXTERNAL TABLE IF NOT EXISTS devpulse.topic_trends (
  `repository` string,
  `topic` string,
  `week` date,
  `issue_count` bigint,
  `pct_change` double
)
PARTITIONED BY (year string, month string, day string)
STORED AS PARQUET
LOCATION 's3://devpulse-asmita-2026/processed/topic_trends/'
TBLPROPERTIES (
  'projection.enabled'='true',
  'projection.year.type'='integer', 'projection.year.range'='2024,2035',
  'projection.month.type'='integer', 'projection.month.range'='1,12', 'projection.month.digits'='2',
  'projection.day.type'='integer', 'projection.day.range'='1,31', 'projection.day.digits'='2',
  'storage.location.template'='s3://devpulse-asmita-2026/processed/topic_trends/year=${year}/month=${month}/day=${day}/'
);

CREATE EXTERNAL TABLE IF NOT EXISTS devpulse.alerts (
  `alert_date` string,
  `repository` string,
  `alert_type` string,
  `severity` string,
  `message` string,
  `metric_value` double
)
PARTITIONED BY (year string, month string, day string)
STORED AS PARQUET
LOCATION 's3://devpulse-asmita-2026/processed/alerts/'
TBLPROPERTIES (
  'projection.enabled'='true',
  'projection.year.type'='integer', 'projection.year.range'='2024,2035',
  'projection.month.type'='integer', 'projection.month.range'='1,12', 'projection.month.digits'='2',
  'projection.day.type'='integer', 'projection.day.range'='1,31', 'projection.day.digits'='2',
  'storage.location.template'='s3://devpulse-asmita-2026/processed/alerts/year=${year}/month=${month}/day=${day}/'
);

CREATE EXTERNAL TABLE IF NOT EXISTS devpulse.release_impact (
  `repository` string,
  `tag_name` string,
  `published_at` string,
  `records_before` bigint,
  `records_after` bigint,
  `avg_sentiment_before` double,
  `avg_sentiment_after` double,
  `sentiment_change` double,
  `negative_pct_before` double,
  `negative_pct_after` double,
  `negative_change_pts` double,
  `verdict` string
)
PARTITIONED BY (year string, month string, day string)
STORED AS PARQUET
LOCATION 's3://devpulse-asmita-2026/processed/release_impact/'
TBLPROPERTIES (
  'projection.enabled'='true',
  'projection.year.type'='integer', 'projection.year.range'='2024,2035',
  'projection.month.type'='integer', 'projection.month.range'='1,12', 'projection.month.digits'='2',
  'projection.day.type'='integer', 'projection.day.range'='1,31', 'projection.day.digits'='2',
  'storage.location.template'='s3://devpulse-asmita-2026/processed/release_impact/year=${year}/month=${month}/day=${day}/'
);
