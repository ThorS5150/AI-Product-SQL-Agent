using System.Collections.ObjectModel;
using System.Globalization;
using Common.Data;
using Common.MVVM;
using Common.Models;
using System.Diagnostics;
using System.IO;

namespace ProductEditor.ViewModels;

// Class to be used as DataContext
public class ProductEditorViewModel : ViewModelBase
{
    private readonly ProductRepository _repo; // handles connection to the DB
    private string _name = "";
    private Category? _selectedCategory;
    private string _price = "";
    private string _stock = "0";
    private string _status = "";

    // function called when App is loaded 
    public ProductEditorViewModel(ProductRepository repo)
    {
      // is getting the DB-connection informations
        _repo = repo;
      // if Button save is pressed, call function SaveAsync()
      // therefore a MVVM.RelayCommand (_execute and _canExecute) instance is created and used
        SaveCommand = new RelayCommand(_ => SaveAsync());
        OpenChatCommand = new RelayCommand(_ => OpenChat());
    }

    public ObservableCollection<Category> Categories { get; } = new();

    public string Name { get => _name; set => Set(ref _name, value); }
    public Category? SelectedCategory { get => _selectedCategory; set => Set(ref _selectedCategory, value); }
    public string Price { get => _price; set => Set(ref _price, value); }
    public string Stock { get => _stock; set => Set(ref _stock, value); }
    public string Status { get => _status; set => Set(ref _status, value); }

    public RelayCommand SaveCommand { get; }
    public RelayCommand OpenChatCommand { get; }

    public async Task LoadAsync()
    {
        Categories.Clear();
        foreach (var c in await _repo.GetCategoriesAsync())
            Categories.Add(c);
    }

    private async Task SaveAsync()
    {
        var errors = Validate(out var product);
        if (errors.Count > 0)
        {
            Status = string.Join("\n", errors);
            return;
        }

        try
        {
            var id = await _repo.InsertProductAsync(product!);
            Status = $"Product saved (ID {id}).";
            Name = "";
            Price = "";
            Stock = "0";
        }
        catch (Exception ex)
        {
            Status = $"Error: {ex.Message}";
        }
    }

    private Task OpenChat()
    {
        var exe = @"C:\Users\Thorty\Documents\Projekte\AI-sql-agent\wpf_desktop\SqlChat\bin\Debug\net8.0-windows10.0.19041.0\SqlChat.exe";

        if (string.IsNullOrWhiteSpace(exe) || !File.Exists(exe))
        {
            Status = "SQLCHAT_EXE is not set or file is missing";
            return Task.CompletedTask;
        }

        Process.Start(new ProcessStartInfo(exe) { UseShellExecute = true });
        return Task.CompletedTask;
    }

    private List<string> Validate(out NewProduct? product)
    {
        var errors = new List<string>();
        product = null;

        if (string.IsNullOrWhiteSpace(Name))
            errors.Add("Name is necassary.");

        if (SelectedCategory is null)
            errors.Add("Please choose a category.");

        if (!decimal.TryParse(Price, NumberStyles.Number, CultureInfo.CurrentCulture, out var price) || price <= 0)
            errors.Add("Price has to be number bigger than 0.");

        if (!int.TryParse(Stock, out var stock) || stock < 0)
            errors.Add("Price has to be a whole number ≥ 0.");

        if (errors.Count == 0)
            product = new NewProduct(Name.Trim(), SelectedCategory!.Id, price, stock);

        return errors;
    }
}
