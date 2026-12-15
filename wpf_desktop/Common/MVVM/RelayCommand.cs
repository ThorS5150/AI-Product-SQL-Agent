using System.Windows.Input;

namespace Common.MVVM;

// Class which is handlich the event trigger of the save or ask button to check if the form is filled correctly and a connectiion to the DB can be initiated to INSERT Data
public class RelayCommand : ICommand
{
    private readonly Func<object?, Task> _execute;  // handles the DB communication 
    private readonly Func<object?, bool>? _canExecute; //handles if button is active or not
    private bool _isRunning;

    public RelayCommand(Func<object?, Task> execute, Func<object?, bool>? canExecute = null)
    {
        _execute = execute;
        _canExecute = canExecute;
    }

    public event EventHandler? CanExecuteChanged
    {
        add => CommandManager.RequerySuggested += value;
        remove => CommandManager.RequerySuggested -= value;
    }

    public bool CanExecute(object? parameter) =>
        !_isRunning && (_canExecute?.Invoke(parameter) ?? true);

    public async void Execute(object? parameter)
    {
        _isRunning = true;
        CommandManager.InvalidateRequerySuggested();
        try
        {
            await _execute(parameter);
        }
        finally
        {
            _isRunning = false;
            CommandManager.InvalidateRequerySuggested();
        }
    }
}
