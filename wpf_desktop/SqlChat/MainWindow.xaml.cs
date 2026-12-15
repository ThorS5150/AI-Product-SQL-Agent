using System.Net.Http;
using System.Windows;
using SqlChat.Services;
using SqlChat.ViewModels;

namespace SqlChat;

public partial class MainWindow : Window
{
    private readonly SpeechService _speech = new();
    public MainWindow()
    {
        InitializeComponent();
        // creates an http client to connect with the Backend (FastAPI)
        var http = new HttpClient
        {
            BaseAddress = new Uri("http://localhost:8000/"),
            Timeout = TimeSpan.FromSeconds(120)   // the LLM needs maybe longer if many steps 
        };

        DataContext = new ChatViewModel(new ChatClient(http), _speech);
        Closed += (_, _) => _speech.Dispose();
    }
}
