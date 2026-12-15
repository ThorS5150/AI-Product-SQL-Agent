namespace Common.Models;

public record Category(int Id, string Name);

public record NewProduct(string Name, int CategoryId, decimal Price, int Stock);
