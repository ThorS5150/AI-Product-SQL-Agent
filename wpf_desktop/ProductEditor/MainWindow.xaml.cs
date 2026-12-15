using System.Windows;
using Common.Data;
using ProductEditor.ViewModels;

namespace ProductEditor;

public partial class MainWindow : Window
{
    private readonly ProductEditorViewModel _vm;

    public MainWindow()
    {
        InitializeComponent();

        var dsn = Environment.GetEnvironmentVariable("PG_WRITER_DSN")
            ?? throw new InvalidOperationException("Environment variable PG_WRITER_DSN is missing.");
     //the environment incl. the connection string is handover to the Common.Data.ProductRepository and
     //used to create a new instance _vm of ProductEditorViewModel used as DataContext in the App
        _vm = new ProductEditorViewModel(new ProductRepository(dsn)); 
        DataContext = _vm;
    }

    // Called by Loaded="Window_Loaded" in the XAML file when window is opening
    private async void Window_Loaded(object sender, RoutedEventArgs e)
    {
        try
        {
          // calls the function LoadAsync() of the _vM to load the categories
            await _vm.LoadAsync(); 
        }
        catch (Exception ex)
        {
          // if no categories could be found, error message to the user
            _vm.Status = $"Categories could not be loaded: {ex.Message}";
        }
    }
}
