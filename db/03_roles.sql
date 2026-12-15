CREATE ROLE sql_readonly LOGIN PASSWORD 'readonly_pw';
GRANT CONNECT ON DATABASE products TO sql_readonly;
GRANT USAGE ON SCHEMA public TO sql_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO sql_readonly;
ALTER ROLE sql_readonly SET statement_timeout = '5s';
