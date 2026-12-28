// Starts the toolbox with the Python in "runtime". Built by make_release.py with the compiler that is part of Windows.
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("Gate Toolbox")]
[assembly: AssemblyProduct("Gate Toolbox")]
[assembly: AssemblyVersion("1.1.0.0")]

static class Launcher
{
    [STAThread]
    static void Main()
    {
        string here = AppDomain.CurrentDomain.BaseDirectory;
        string python = Path.Combine(here, "runtime", "pythonw.exe"), script = Path.Combine(here, "app", "toolbox", "gate_toolbox.py");
        if (!File.Exists(python) || !File.Exists(script))
        {
            MessageBox.Show("请先把压缩包完整解压，再打开。\nPlease unpack the whole archive first.", "Gate Toolbox", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return;
        }
        try
        {
            var start = new ProcessStartInfo(python, "-B \"" + script + "\"") { UseShellExecute = false, WorkingDirectory = here };
            start.EnvironmentVariables["GATE_DATA"] = Path.Combine(here, "data");
            Process.Start(start);
        }
        catch (Exception e)
        {
            MessageBox.Show(e.Message, "Gate Toolbox", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}
