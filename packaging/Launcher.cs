using System;
using System.Diagnostics;
using System.IO;
using System.Text.RegularExpressions;
using System.Windows.Forms;

static class Launcher
{
    static readonly string Folder = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string Local = Environment.GetEnvironmentVariable("LOCALAPPDATA");
    static readonly string Home = Path.Combine(Local, "ToolsStudio");
    static readonly string Pointer = Path.Combine(Home, "current.txt");
    static readonly string[] Tools = ("Studio pdfimages imgpdf split compress convert blur cutout " +
        "mask frames camera screen password merge ocr imgcompress videocompress qr " +
        "clean rename capture duplicates docconvert picker clipboard").Split(' ');

    static string ReadVersion(string path)
    {
        string value = File.ReadAllText(path).Trim();
        if (!Regex.IsMatch(value, @"^[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}$"))
            throw new InvalidDataException("Invalid version.");
        return value;
    }

    static int Start(string folder, string tool, bool test)
    {
        var info = new ProcessStartInfo(Path.Combine(folder, "ToolsStudio.exe"),
            (tool == "Studio" ? "" : tool) + (test ? " --smoke-test" : ""));
        info.WorkingDirectory = folder;
        info.UseShellExecute = false;
        info.EnvironmentVariables["PYINSTALLER_RESET_ENVIRONMENT"] = "1";
        using (Process child = Process.Start(info))
        {
            if (!test) return 0;
            if (!child.WaitForExit(90000)) throw new TimeoutException("Startup timed out.");
            return child.ExitCode;
        }
    }

    static void CopyDirectory(string source, string dest)
    {
        if ((File.GetAttributes(source) & FileAttributes.ReparsePoint) != 0)
            throw new InvalidDataException("Unexpected directory link.");
        Directory.CreateDirectory(dest);
        foreach (string file in Directory.GetFiles(source))
            File.Copy(file, Path.Combine(dest, Path.GetFileName(file)));
        foreach (string sub in Directory.GetDirectories(source))
            CopyDirectory(sub, Path.Combine(dest, Path.GetFileName(sub)));
    }

    static void Install(bool test)
    {
        if (test)
        {
            string dir = Environment.GetEnvironmentVariable("TOOLS_STUDIO_TEST_DIR");
            if (String.IsNullOrEmpty(dir) || dir != Local ||
                dir != Environment.GetEnvironmentVariable("APPDATA") ||
                !Path.GetFileName(dir).StartsWith("Studio test ", StringComparison.Ordinal) ||
                !String.Equals(Path.GetDirectoryName(dir), Path.GetTempPath().TrimEnd(Path.DirectorySeparatorChar),
                    StringComparison.OrdinalIgnoreCase) ||
                (File.GetAttributes(dir) & FileAttributes.ReparsePoint) != 0)
                throw new InvalidOperationException("Use the isolated smoke checker.");
        }
        Directory.CreateDirectory(Home);
        using (var gate = new FileStream(Path.Combine(Home, "update.lock"), FileMode.OpenOrCreate,
                                         FileAccess.ReadWrite, FileShare.ReadWrite))
        {
            gate.Lock(0, 1);
            InstallLocked(test);
        }
    }

    static void Retire(string path)
    {
        if (File.Exists(path))
            File.Move(path, path + "." + Guid.NewGuid().ToString("N") + ".disabled");
    }

    static void InstallLocked(bool test)
    {
        var version = ReadVersion(Path.Combine(Folder, "version.txt"));
        string versions = Path.Combine(Home, "versions");
        Directory.CreateDirectory(versions);
        string target = Path.Combine(versions, version);
        if (File.Exists(Pointer) && new Version(ReadVersion(Pointer)) > new Version(version))
            throw new InvalidOperationException("A newer release is already installed.");
        if (!Directory.Exists(target))
        {
            string staged = Path.Combine(versions, Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(staged);
            try
            {
                File.Copy(Path.Combine(Folder, "ToolsStudio.exe"), Path.Combine(staged, "ToolsStudio.exe"));
                CopyDirectory(Path.Combine(Folder, "_internal"), Path.Combine(staged, "_internal"));
                CopyDirectory(Path.Combine(Folder, "licenses"), Path.Combine(staged, "licenses"));
                foreach (string name in new[] {"LICENSE", "NOTICE", "THIRD_PARTY_NOTICES.txt"})
                    File.Copy(Path.Combine(Folder, name), Path.Combine(staged, name));
                if (Start(staged, "Studio", true) != 0)
                    throw new InvalidOperationException("Startup check failed.");
                Directory.Move(staged, target);
            }
            finally
            {
                if (Directory.Exists(staged)) Directory.Delete(staged, true);
            }
        }
        else if (Start(target, "Studio", true) != 0)
            throw new InvalidOperationException("Installed version failed startup check.");

        string menu = test ? Path.Combine(Local, "Menu") :
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "ToolsStudio");
        Directory.CreateDirectory(menu);
        Retire(Path.Combine(Home, "download.exe"));
        Retire(Path.Combine(menu, "download.lnk"));
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        foreach (string name in Tools)
        {
            string launcher = Path.Combine(Home, name + ".exe");
            if (!File.Exists(launcher)) File.Copy(Path.Combine(Folder, name + ".exe"), launcher);
            string title = name == "Studio" ? "ToolsStudio" : name;
            dynamic link = shell.CreateShortcut(Path.Combine(menu, title + ".lnk"));
            link.TargetPath = launcher;
            link.WorkingDirectory = Home;
            link.Arguments = "";
            link.Save();
        }
        string next = Path.Combine(Home, Guid.NewGuid().ToString("N"));
        File.WriteAllText(next, version);
        if (File.Exists(Pointer)) File.Replace(next, Pointer, null);
        else File.Move(next, Pointer);
    }

    [STAThread]
    static int Main(string[] args)
    {
        bool test = args.Length == 1 && args[0] == "--smoke-test";
        try
        {
            string name = Path.GetFileNameWithoutExtension(Application.ExecutablePath);
            if (name == "Install")
            {
                if (!test && MessageBox.Show("Install ToolsStudio for this user and add Start menu shortcuts?",
                    "ToolsStudio", MessageBoxButtons.OKCancel) != DialogResult.OK) return 0;
                Install(test);
                if (!test) MessageBox.Show("Installed. Open ToolsStudio from the Start menu.", "ToolsStudio");
                return 0;
            }
            if (Array.IndexOf(Tools, name) < 0) throw new InvalidDataException("Unknown launcher.");
            string dir = File.Exists(Path.Combine(Folder, "ToolsStudio.exe")) ? Folder :
                Path.Combine(Home, "versions", ReadVersion(Pointer));
            return Start(dir, name, test);
        }
        catch (Exception ex)
        {
            if (!test) MessageBox.Show(ex.Message, "ToolsStudio", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
