-- Schreibrolle für die WPF-Eingabe-App (nur products und categories)
CREATE ROLE sql_writer LOGIN PASSWORD 'writer_pw';
GRANT CONNECT ON DATABASE products TO sql_writer;
GRANT USAGE ON SCHEMA public TO sql_writer;
GRANT SELECT, INSERT, UPDATE ON products, categories TO sql_writer;
GRANT USAGE ON SEQUENCE products_id_seq, categories_id_seq TO sql_writer;
