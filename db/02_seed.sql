INSERT INTO categories (name) VALUES ('Elektronik'), ('Haushalt'), ('Büro'), ('Sport');

INSERT INTO products (name, category_id, price, stock)
SELECT 'Produkt ' || g, (g % 4) + 1, round((random() * 200 + 5)::numeric, 2), (random() * 500)::int
FROM generate_series(1, 40) g;

INSERT INTO sales (product_id, quantity, sold_at)
SELECT (random() * 39 + 1)::int, (random() * 5 + 1)::int,
       timestamp '2025-01-01' + random() * interval '700 days'
FROM generate_series(1, 5000);
