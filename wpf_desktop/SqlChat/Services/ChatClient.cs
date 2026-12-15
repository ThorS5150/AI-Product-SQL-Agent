using System.Net.Http.Json;
using SqlChat.Models;
using System.Net.Http;
using System.Net.Http.Headers;

namespace SqlChat.Services;

public class ChatClient
{
    private readonly HttpClient _http;

    public ChatClient(HttpClient http) => _http = http;

    public async Task<AskResponse> AskAsync(string question, string language, CancellationToken ct = default)
    {
        var response = await _http.PostAsJsonAsync("ask", new AskRequest(question, language), ct);
        response.EnsureSuccessStatusCode();

        var result = await response.Content.ReadFromJsonAsync<AskResponse>(cancellationToken: ct);

        return result ?? throw new InvalidOperationException("Empty response from backend.");
    }
    public async Task<string> TranscribeAsync(byte[] wav, string language, CancellationToken ct = default)
    {
        using var form = new MultipartFormDataContent();

        var audio = new ByteArrayContent(wav);
        audio.Headers.ContentType = new MediaTypeHeaderValue("audio/wav");
        form.Add(audio, "audio", "speech.wav");
        form.Add(new StringContent(language), "language");

        var response = await _http.PostAsync("voice/transcribe", form, ct);
        response.EnsureSuccessStatusCode();

        var result = await response.Content.ReadFromJsonAsync<TranscribeResponse>(cancellationToken: ct);
        return result?.Text ?? "";
    }
}
