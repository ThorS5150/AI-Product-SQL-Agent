using Microsoft.VisualBasic;
using NAudio.Wave;
using System.IO;

namespace SqlChat.Services;

public class AudioRecorder
{
    private WaveInEvent? _wave;
    private WaveFileWriter? _writer;
    private string? _path;

    public void Start()
    {
        _path = Path.Combine(Path.GetTempPath(), $"{Guid.NewGuid():N}.wav");
        // Whisper arbeitet mit 16 kHz, mono
        _wave = new WaveInEvent { WaveFormat = new WaveFormat(16000, 16, 1) };
        _writer = new WaveFileWriter(_path, _wave.WaveFormat);
        _wave.DataAvailable += (_, e) => _writer?.Write(e.Buffer, 0, e.BytesRecorded);
        _wave.StartRecording();
    }

    public byte[] Stop()
    {
        _wave?.StopRecording();
        _wave?.Dispose();
        _writer?.Dispose();
        _wave = null;
        _writer = null;

        var bytes = File.ReadAllBytes(_path!);
        File.Delete(_path!);
        return bytes;
    }
}