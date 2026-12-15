CREATE TABLE categories (
  id   serial PRIMARY KEY,
  name text NOT NULL
);

CREATE TABLE products (
  id          serial PRIMARY KEY,
  name        text NOT NULL,
  category_id int REFERENCES categories(id),
  price       numeric(10,2) NOT NULL,
  stock       int NOT NULL DEFAULT 0,
  created_at  date NOT NULL DEFAULT current_date
);

CREATE TABLE sales (
  id         serial PRIMARY KEY,
  product_id int REFERENCES products(id),
  quantity   int NOT NULL,
  sold_at    timestamp NOT NULL
);
