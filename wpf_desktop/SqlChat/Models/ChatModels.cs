namespace SqlChat.Models;

public record AskRequest(string Question, string Language);

public record AskResponse(string? Answer, string? Sql, QueryTable? Table, string? Chart);

public record QueryTable(List<string> Columns, List<List<string>> Rows);

public record LanguageOption(string Code, string Label);

public record TranscribeResponse(string Text);