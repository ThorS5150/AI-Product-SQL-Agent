using System.Data;
using Common.MVVM;
using SqlChat.Models;
using SqlChat.Services;
using System.IO;
using System;
using System.Windows.Media.Imaging;


namespace SqlChat.ViewModels;

public class ChatViewModel : ViewModelBase
{
    private readonly ChatClient _client;
    private readonly SpeechService _speech;
    private string _question = "";
    private string _answer = "";
    private string _sql = "";
    private string _error = "";
    private bool _isBusy;
    private string _language = "en";
    private bool _isListening;
    private bool _readAloud = true;
    private DataView? _table;
    private readonly AudioRecorder _recorder = new();

    private BitmapImage? _chartImage; // NULL Values allowed

    public BitmapImage? ChartImage
    {
        get => _chartImage;
        private set => Set(ref _chartImage,value);
    }

    private static BitmapImage? ToBitmap(string? base64)
    {
        if (string.IsNullOrWhiteSpace(base64))
            return null;
        var bytes = Convert.FromBase64String(base64);
        using var ms = new MemoryStream(bytes);

        var image = new BitmapImage();
        image.BeginInit();
        image.CacheOption = BitmapCacheOption.OnLoad;
        image.StreamSource = ms;
        image.EndInit();
        image.Freeze();
        return image;
    }

    public ChatViewModel(ChatClient client, SpeechService speech)
    {
        _client = client;
        _speech = speech;

        AskCommand = new RelayCommand(
            _ => AskAsync(),
            _ => !IsBusy && !string.IsNullOrWhiteSpace(Question));

        ToggleMicCommand = new RelayCommand(_ =>
        {
            ToggleMicAsync();
            return Task.CompletedTask;
        });
        StopVoiceCommand = new RelayCommand(_ =>
        {
            StopVoice();
            return Task.CompletedTask;
        });
    }

    public IReadOnlyList<LanguageOption> Languages { get; } =
    new[] { new LanguageOption("en", "English"), new LanguageOption("fr", "Français") };

    public string Question { get => _question; set => Set(ref _question, value); }
    public string Answer { get => _answer; set => Set(ref _answer, value); }
    public string Sql { get => _sql; set => Set(ref _sql, value); }
    public string Error { get => _error; set => Set(ref _error, value); }
    public bool IsBusy { get => _isBusy; set => Set(ref _isBusy, value); }
    public DataView? Table { get => _table; set => Set(ref _table, value); }
    public bool IsListening { get => _isListening; set => Set(ref _isListening, value); }
    public string Language { get => _language; set => Set(ref _language, value); }

    public bool ReadAloud
    {
        get => _readAloud;
        set
        {
            if (Set(ref _readAloud, value) && !value)
                _speech.StopSpeaking();
        }
    }

    public RelayCommand AskCommand { get; }
    public RelayCommand ToggleMicCommand { get; }

    public RelayCommand StopVoiceCommand { get; }

    private async Task StopVoice()
    {
        _speech.StopSpeaking();
    }

    private async Task ToggleMicAsync()
    {
        if (!IsListening)
        {
            try
            {
                _recorder.Start();
                IsListening = true;
            }
            catch (Exception ex)
            {
                Error = $"Microphone error: {ex.Message}";
            }
            return;
        }

        IsListening = false;
        IsBusy = true;
        try
        {
            var wav = _recorder.Stop();
            Question = await _client.TranscribeAsync(wav, Language);
        }
        catch (Exception ex)
        {
            Error = $"Transcription error: {ex.Message}";
        }
        finally
        {
            IsBusy = false;
        }
    }

    private async Task AskAsync()
    {
        IsBusy = true;
        Error = "";
        ChartImage = null;
        try
        {
            var result = await _client.AskAsync(Question.Trim(), Language);
            Answer = result.Answer ?? "";
            Sql = result.Sql ?? "";
            Table = result.Table is null ? null : BuildTable(result.Table);
            try
            {
                ChartImage = ToBitmap(result.Chart);
            }
            catch (Exception ex)
            {
                Error = $"Chart error: {ex.Message}";
            }

            if (ReadAloud && Answer.Length > 0)
                await _speech.Speak(Answer, Language);
        }
        catch (Exception ex)
        {
            Error = $"Fehler: {ex.Message}";
            Answer = "";
            Sql = "";
            Table = null;
        }
        finally
        {
            IsBusy = false;
        }
    }

    private static DataView BuildTable(QueryTable source)
    {
        var dt = new DataTable();

        // DataTable demands unique columnsnames, SQL cann deliver duplicates
        foreach (var col in source.Columns)
        {
            var name = col;
            var n = 2;
            while (dt.Columns.Contains(name))
                name = $"{col} ({n++})";
            dt.Columns.Add(name);
        }

        foreach (var row in source.Rows)
            dt.Rows.Add(row.Cast<object>().ToArray());

        return dt.DefaultView;
    }
}
