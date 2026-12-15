using Common.Models;
using Npgsql;

namespace Common.Data;

public class ProductRepository
{
    private readonly string _connectionString;

    // Is getting the connection string from the environmental variable "postgresql://sql_writer:writer_pw@localhost:5432/products"
    public ProductRepository(string connectionString) => _connectionString = connectionString;

    public async Task<List<Category>> GetCategoriesAsync(CancellationToken ct = default)
    {
        const string sql = "SELECT id, name FROM categories ORDER BY name";
        var result = new List<Category>();

        await using var conn = new NpgsqlConnection(_connectionString);
        await conn.OpenAsync(ct);
        await using var cmd = new NpgsqlCommand(sql, conn);
        await using var reader = await cmd.ExecuteReaderAsync(ct);

        while (await reader.ReadAsync(ct))
            result.Add(new Category(reader.GetInt32(0), reader.GetString(1)));

        return result;
    }

    public async Task<int> InsertProductAsync(NewProduct product, CancellationToken ct = default)
    {
        const string sql = """
            INSERT INTO products (name, category_id, price, stock)
            VALUES (@name, @category_id, @price, @stock)
            RETURNING id
            """;

        await using var conn = new NpgsqlConnection(_connectionString);
        await conn.OpenAsync(ct);
        await using var cmd = new NpgsqlCommand(sql, conn);
        cmd.Parameters.AddWithValue("name", product.Name);
        cmd.Parameters.AddWithValue("category_id", product.CategoryId);
        cmd.Parameters.AddWithValue("price", product.Price);
        cmd.Parameters.AddWithValue("stock", product.Stock);

        return (int)(await cmd.ExecuteScalarAsync(ct))!;
    }
}
