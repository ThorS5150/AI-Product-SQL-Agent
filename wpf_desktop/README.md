# ProductSqlSuite

WPF applications for the Product SQL Agent database.

- **ProductEditor:** creates products. Writes with the role `sql_writer`.
- **SqlChat:** asks questions through the FastAPI backend (`POST /ask`).

## Setup

1. Run `db/04_writer_role.sql` in database `products` (after 01 to 03).
2. Set the environment variable `PG_WRITER_DSN`, for example:
   `postgresql://sql_writer:writer_pw@localhost:5432/products`
   In PowerShell: `setx PG_WRITER_DSN "postgresql://..."`, then restart the terminal or Visual Studio.
3. Start the backend as described in the main README.
4. Create the solution once:
   ```
   dotnet new sln -n ProductSqlSuite
   dotnet sln add Common/Common.csproj ProductEditor/ProductEditor.csproj SqlChat/SqlChat.csproj
   ```
5. Run either app: `dotnet run --project ProductEditor` or `dotnet run --project SqlChat`.

The chat app uses no database credentials. It only calls the backend, which keeps the read-only boundary.
