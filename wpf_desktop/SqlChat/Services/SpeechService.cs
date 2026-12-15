using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Media;
using System.Threading.Tasks;
using Windows.Media.SpeechSynthesis;

namespace SqlChat.Services;


public class SpeechService : IDisposable
{
    private readonly SpeechSynthesizer _synth = new();
    private SoundPlayer? _player;

    public static CultureInfo CultureFor(string lang) =>
        new(lang == "fr" ? "fr-FR" : "en-US");

    // Nimmt genau eine Äußerung auf und gibt den erkannten Text zurück


    public async Task Speak(string text, string lang)
    {
        StopSpeaking();

        var wanted = CultureFor(lang).Name; // "fr-CA" oder "en-US"
        var voice = SpeechSynthesizer.AllVoices
                        .FirstOrDefault(v => v.Language.Equals(wanted, StringComparison.OrdinalIgnoreCase))
                    ?? SpeechSynthesizer.AllVoices
                        .FirstOrDefault(v => v.Language.StartsWith(wanted[..2], StringComparison.OrdinalIgnoreCase));
        if (voice is not null)
            _synth.Voice = voice;


        // Ergebnis ist ein WAV-Stream, wir speichern ihn kurz als Datei und spielen ihn ab
        using var stream = await _synth.SynthesizeTextToStreamAsync(text);
        var path = Path.Combine(Path.GetTempPath(), $"{Guid.NewGuid():N}.wav");
        using (var file = File.Create(path))
        {
            await stream.AsStreamForRead().CopyToAsync(file);
        }

        _player = new SoundPlayer(path);
        _player.Play();
    }

    public void StopSpeaking()
    {
        _player?.Stop();
        _player?.Dispose();
        _player = null;
    }

    public void Dispose()
    {
        StopSpeaking();
        _synth.Dispose();
    }
}