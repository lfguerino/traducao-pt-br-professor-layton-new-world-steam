// Instalador com assistente da Tradução Professor Layton NWS (WinForms, C# 5 / .NET Framework 4).
// Os arquivos do mod vão embutidos como recursos .gz (ver build_installer.sh).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text.RegularExpressions;
using System.ComponentModel;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Tradução Professor Layton NWS")]
[assembly: AssemblyProduct("Tradução Professor Layton NWS")]
[assembly: AssemblyDescription("Instalador da tradução não oficial para português do Brasil")]
[assembly: AssemblyFileVersion("0.9.0.0")]
[assembly: AssemblyVersion("0.9.0.0")]

static class Setup
{
    public const string Version = "0.9-beta";
    public const string GameFolderName = "Professor Layton and the New World of Steam";
    public const string PaksRel = @"L5LT_UE\Content\Paks";
    public const long ExpectedUtocSize = 16274526;
    public const string UninstallerName = "Desinstalar_Traducao_Professor_Layton_NWS.exe";
    public const string RegKey = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\Traducao_Professor_Layton_NWS";
    public static readonly string[] Files = { "zzz_PTBR_P.pak", "zzz_PTBR_P.ucas", "zzz_PTBR_P.utoc" };

    public static bool IsGameDir(string dir)
    {
        return File.Exists(Path.Combine(dir, "LaytonGame.exe"))
            && File.Exists(Path.Combine(dir, PaksRel, "L5LT_UE-Windows.utoc"));
    }

    // Aceita a pasta do jogo, qualquer subpasta dela ou a pasta "common" da Steam.
    public static string FindGameRoot(string path)
    {
        if (string.IsNullOrWhiteSpace(path)) return null;
        try
        {
            path = path.Trim().Trim('"');
            string child = Path.Combine(path, GameFolderName);
            if (Directory.Exists(child) && IsGameDir(child)) return Path.GetFullPath(child);
            DirectoryInfo d = new DirectoryInfo(path);
            for (int i = 0; i < 5 && d != null; i++, d = d.Parent)
                if (IsGameDir(d.FullName)) return d.FullName;
        }
        catch { }
        return null;
    }

    static void AddReg(List<string> list, RegistryKey hive, string key, string value)
    {
        try
        {
            using (RegistryKey k = hive.OpenSubKey(key))
            {
                string v = k == null ? null : k.GetValue(value) as string;
                if (!string.IsNullOrEmpty(v)) list.Add(v.Replace('/', '\\'));
            }
        }
        catch { }
    }

    static List<string> SteamLibraries()
    {
        List<string> roots = new List<string>();
        AddReg(roots, Registry.CurrentUser, @"Software\Valve\Steam", "SteamPath");
        AddReg(roots, Registry.LocalMachine, @"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath");
        AddReg(roots, Registry.LocalMachine, @"SOFTWARE\Valve\Steam", "InstallPath");
        roots.Add(@"C:\Program Files (x86)\Steam");
        List<string> libs = new List<string>(roots);
        foreach (string r in roots)
        {
            try
            {
                string vdf = Path.Combine(r, @"steamapps\libraryfolders.vdf");
                if (!File.Exists(vdf)) continue;
                foreach (Match m in Regex.Matches(File.ReadAllText(vdf), "\"path\"\\s+\"([^\"]+)\""))
                    libs.Add(m.Groups[1].Value.Replace(@"\\", @"\"));
            }
            catch { }
        }
        return libs;
    }

    public static string DetectGame()
    {
        List<string> cands = new List<string>();
        cands.Add(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location));
        foreach (string lib in SteamLibraries())
            cands.Add(Path.Combine(lib, "steamapps", "common", GameFolderName));
        foreach (string c in cands)
        {
            string g = FindGameRoot(c);
            if (g != null) return g;
        }
        return null;
    }

    public static bool VersionMatches(string game)
    {
        try { return new FileInfo(Path.Combine(game, PaksRel, "L5LT_UE-Windows.utoc")).Length == ExpectedUtocSize; }
        catch { return false; }
    }

    public static string ModsDir(string game) { return Path.Combine(game, PaksRel, "~mods"); }

    public static bool IsInstalled(string game)
    {
        return game != null && File.Exists(Path.Combine(ModsDir(game), Files[0]));
    }

    public static void Install(string game, bool register, Action<int, string> progress)
    {
        Assembly asm = Assembly.GetExecutingAssembly();
        string mods = ModsDir(game);
        progress(5, "Criando a pasta " + mods);
        Directory.CreateDirectory(mods);

        long total = 0;
        for (int i = 0; i < Files.Length; i++)
        {
            string f = Files[i];
            progress(10 + i * 25, "Extraindo " + f + "...");
            string dst = Path.Combine(mods, f), tmp = dst + ".tmp";
            using (Stream rs = asm.GetManifestResourceStream(f + ".gz"))
            {
                if (rs == null) throw new Exception("Recurso interno ausente: " + f);
                using (GZipStream gz = new GZipStream(rs, CompressionMode.Decompress))
                using (FileStream fs = File.Create(tmp))
                    gz.CopyTo(fs);
            }
            if (File.Exists(dst)) File.Delete(dst);
            File.Move(tmp, dst);
            total += new FileInfo(dst).Length;
        }

        progress(85, "Copiando o desinstalador...");
        string self = asm.Location;
        string un = Path.Combine(game, UninstallerName);
        if (!string.Equals(Path.GetFullPath(self), Path.GetFullPath(un), StringComparison.OrdinalIgnoreCase))
            File.Copy(self, un, true);

        if (register)
        {
            progress(92, "Registrando em Aplicativos instalados do Windows...");
            using (RegistryKey k = Registry.CurrentUser.CreateSubKey(RegKey))
            {
                k.SetValue("DisplayName", "Tradução Professor Layton NWS");
                k.SetValue("DisplayVersion", Version);
                k.SetValue("Publisher", "Tradução de fãs (não oficial)");
                k.SetValue("InstallLocation", game);
                k.SetValue("DisplayIcon", Path.Combine(game, "LaytonGame.exe"));
                k.SetValue("UninstallString", "\"" + un + "\" /uninstall \"" + game + "\"");
                k.SetValue("NoModify", 1, RegistryValueKind.DWord);
                k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
                k.SetValue("EstimatedSize", (int)(total / 1024), RegistryValueKind.DWord);
            }
        }
        progress(100, "Concluído.");
    }

    public static void Uninstall(string game, bool silent)
    {
        string self = Assembly.GetExecutingAssembly().Location;
        if (FindGameRoot(game) == null) game = FindGameRoot(Path.GetDirectoryName(self));
        if (game == null)
        {
            try
            {
                using (RegistryKey k = Registry.CurrentUser.OpenSubKey(RegKey))
                    if (k != null) game = FindGameRoot(k.GetValue("InstallLocation") as string);
            }
            catch { }
        }
        if (game == null) game = DetectGame();
        if (game == null)
        {
            if (!silent) MessageBox.Show("Não encontrei a pasta do jogo.\nApague manualmente os arquivos zzz_PTBR_P.* de L5LT_UE\\Content\\Paks\\~mods.",
                "Desinstalar - Tradução Professor Layton NWS", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            Environment.ExitCode = 2;
            return;
        }
        if (!silent && MessageBox.Show("Remover a Tradução Professor Layton NWS do jogo em:\n\n" + game + "\n\nO jogo voltará ao texto original em inglês.",
                "Desinstalar - Tradução Professor Layton NWS", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes)
            return;

        foreach (string f in Files)
        {
            string p = Path.Combine(ModsDir(game), f);
            try { if (File.Exists(p)) File.Delete(p); } catch { }
        }
        try { Registry.CurrentUser.DeleteSubKeyTree(RegKey, false); } catch { }

        string un = Path.Combine(game, UninstallerName);
        if (File.Exists(un))
        {
            if (string.Equals(Path.GetFullPath(self), Path.GetFullPath(un), StringComparison.OrdinalIgnoreCase))
            {
                // Não dá para apagar o próprio exe em execução: pede ao cmd para apagar depois.
                ProcessStartInfo psi = new ProcessStartInfo("cmd.exe", "/c timeout /t 2 /nobreak >nul & del /f /q \"" + un + "\"");
                psi.CreateNoWindow = true; psi.UseShellExecute = false; psi.WindowStyle = ProcessWindowStyle.Hidden;
                Process.Start(psi);
            }
            else { try { File.Delete(un); } catch { } }
        }
        if (!silent) MessageBox.Show("Tradução removida com sucesso.", "Desinstalar - Tradução Professor Layton NWS", MessageBoxButtons.OK, MessageBoxIcon.Information);
    }
}

class Wizard : Form
{
    const int W = 620, H = 440, BodyTop = 66, FootTop = 390;
    static readonly Color Brown = Color.FromArgb(62, 38, 24), Gold = Color.FromArgb(214, 172, 92);

    Font fNormal = new Font("Segoe UI", 9f);
    Font fBold = new Font("Segoe UI", 9.5f, FontStyle.Bold);
    Font fBig = new Font("Segoe UI", 15f, FontStyle.Bold);

    Panel header;
    Label hTitle, hSub;
    Button bBack, bNext, bCancel;
    List<Panel> pages = new List<Panel>();
    int cur;

    TextBox tbPath, tbLog;
    Label lbStatus, lbReady, lbStep;
    CheckBox cbReg;
    ProgressBar pb;
    string game;
    bool busy;

    static readonly string[,] Headers = {
        { "", "" },
        { "Informações", "Leia antes de continuar." },
        { "Pasta do jogo", "Onde o Professor Layton and the New World of Steam está instalado?" },
        { "Pronto para instalar", "Confira as opções e clique em Instalar." },
        { "Instalando", "Aguarde enquanto a tradução é copiada." },
        { "", "" },
    };

    public Wizard()
    {
        AutoScaleDimensions = new SizeF(96f, 96f);
        AutoScaleMode = AutoScaleMode.Dpi;
        Text = "Tradução Professor Layton NWS";
        ClientSize = new Size(W, H);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        Font = fNormal;
        BackColor = SystemColors.Control;
        try { Icon = Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location); } catch { }

        header = new Panel { Bounds = new Rectangle(0, 0, W, BodyTop - 2), BackColor = Color.White };
        hTitle = new Label { Location = new Point(20, 12), AutoSize = true, Font = fBold };
        hSub = new Label { Location = new Point(34, 36), AutoSize = true };
        header.Controls.Add(hTitle);
        header.Controls.Add(hSub);
        Controls.Add(header);
        Controls.Add(new Label { Bounds = new Rectangle(0, BodyTop - 2, W, 2), BorderStyle = BorderStyle.Fixed3D });
        Controls.Add(new Label { Bounds = new Rectangle(0, FootTop, W, 2), BorderStyle = BorderStyle.Fixed3D });

        bBack = new Button { Text = "< Voltar", Bounds = new Rectangle(W - 330, FootTop + 14, 95, 28) };
        bNext = new Button { Text = "Avançar >", Bounds = new Rectangle(W - 230, FootTop + 14, 95, 28) };
        bCancel = new Button { Text = "Cancelar", Bounds = new Rectangle(W - 115, FootTop + 14, 95, 28) };
        bBack.Click += delegate { ShowPage(cur - 1); };
        bNext.Click += delegate { Next(); };
        bCancel.Click += delegate { Close(); };
        Controls.AddRange(new Control[] { bBack, bNext, bCancel });
        Controls.Add(new Label { Text = "Tradução Professor Layton NWS v" + Setup.Version, Location = new Point(14, FootTop + 20), AutoSize = true, ForeColor = SystemColors.GrayText });
        AcceptButton = bNext;

        game = Setup.DetectGame();
        BuildWelcome();
        BuildInfo();
        BuildFolder();
        BuildReady();
        BuildProgress();
        BuildFinish();
        foreach (Panel p in pages) Controls.Add(p);
        ShowPage(0);
    }

    Panel NewPage(bool full)
    {
        Panel p = new Panel { Bounds = full ? new Rectangle(0, 0, W, FootTop) : new Rectangle(0, BodyTop, W, FootTop - BodyTop), Visible = false };
        if (full) p.BackColor = Color.White;
        pages.Add(p);
        return p;
    }

    Panel Band()
    {
        Panel band = new Panel { Bounds = new Rectangle(0, 0, 170, FootTop) };
        band.Paint += delegate(object s, PaintEventArgs e)
        {
            Rectangle r = band.ClientRectangle;
            using (LinearGradientBrush br = new LinearGradientBrush(r, Brown, Color.FromArgb(120, 74, 40), 90f))
                e.Graphics.FillRectangle(br, r);
            e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
            using (Pen pen = new Pen(Color.FromArgb(90, Gold), 3f))
            {
                // Engrenagens decorativas
                e.Graphics.DrawEllipse(pen, 30, 210, 110, 110);
                e.Graphics.DrawEllipse(pen, 62, 242, 46, 46);
                e.Graphics.DrawEllipse(pen, 95, 150, 60, 60);
            }
            using (Font f1 = new Font("Georgia", 13f, FontStyle.Bold))
            using (Font f2 = new Font("Georgia", 22f, FontStyle.Bold))
            using (SolidBrush gb = new SolidBrush(Gold))
            {
                e.Graphics.DrawString("Tradução", f1, gb, 16, 26);
                e.Graphics.DrawString("Professor\nLayton", f1, gb, 16, 50);
                e.Graphics.DrawString("NWS", f2, gb, 12, 96);
            }
        };
        return band;
    }

    Label AddLabel(Panel p, string text, int x, int y, int w, int h)
    {
        Label l = new Label { Text = text, Bounds = new Rectangle(x, y, w, h) };
        p.Controls.Add(l);
        return l;
    }

    void BuildWelcome()
    {
        Panel p = NewPage(true);
        p.Controls.Add(Band());
        AddLabel(p, "Bem-vindo ao instalador da\nTradução Professor Layton NWS", 190, 24, 410, 60).Font = fBig;
        AddLabel(p, "Este assistente vai instalar a tradução em português do Brasil de\n" +
                "Professor Layton and the New World of Steam.\n\n" +
                "Nenhum arquivo original do jogo é modificado: a tradução é\n" +
                "adicionada como um pacote separado e pode ser removida a\n" +
                "qualquer momento.\n\n" +
                "Feche o jogo antes de continuar.\n\n" +
                "Clique em Avançar para continuar.", 192, 100, 410, 220);
        if (Setup.IsInstalled(game))
        {
            LinkLabel ll = new LinkLabel { Text = "A tradução já está instalada. Clique aqui para removê-la.", Bounds = new Rectangle(192, 340, 410, 20) };
            ll.LinkClicked += delegate { Setup.Uninstall(game, false); ll.Visible = Setup.IsInstalled(game); };
            p.Controls.Add(ll);
        }
    }

    void BuildInfo()
    {
        Panel p = NewPage(false);
        TextBox tb = new TextBox
        {
            Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, BackColor = Color.White,
            Bounds = new Rectangle(20, 14, W - 40, FootTop - BodyTop - 28),
            Text = "O QUE ESTÁ TRADUZIDO\r\n" +
                   "  • História, diálogos e conversas com os personagens\r\n" +
                   "  • Menus, telas de ajuda, diário, itens e minijogos\r\n" +
                   "  • Todos os enigmas: enunciados, dicas, superdica e respostas\r\n" +
                   "  • Desafios diários\r\n\r\n" +
                   "CONTINUA EM INGLÊS\r\n" +
                   "  • Nomes próprios, créditos e licenças\r\n" +
                   "  • Textos que fazem parte de imagens (logotipos, banners e palavras\r\n" +
                   "    desenhadas nos enigmas, que ganham explicação entre parênteses)\r\n\r\n" +
                   "COMO USAR\r\n" +
                   "  No jogo, deixe o idioma em English (US) nas opções.\r\n" +
                   "  (English (UK) também mostra o texto em português, mas algumas\r\n" +
                   "  imagens de cutscene ficam em inglês.)\r\n\r\n" +
                   "VERSÃO DO JOGO\r\n" +
                   "  Feita para a versão atual da Steam. Se o jogo for atualizado, pode ser\r\n" +
                   "  necessária uma nova versão da tradução. O instalador avisa se detectar\r\n" +
                   "  uma versão diferente.\r\n\r\n" +
                   "AVISO\r\n" +
                   "  Esta é uma tradução de fãs, não oficial, sem vínculo com a LEVEL-5.\r\n" +
                   "  É necessário possuir o jogo original. Versão de testes (beta): relate\r\n" +
                   "  textos errados ou cortados para quem te enviou a tradução."
        };
        p.Controls.Add(tb);
    }

    void BuildFolder()
    {
        Panel p = NewPage(false);
        AddLabel(p, "Selecione a pasta onde o jogo está instalado (a que contém o LaytonGame.exe).\n" +
                "Na Steam: clique com o botão direito no jogo > Gerenciar > Ver arquivos locais.", 20, 16, W - 40, 40);
        tbPath = new TextBox { Bounds = new Rectangle(20, 66, W - 150, 24), Text = game ?? "" };
        Button bBrowse = new Button { Text = "Procurar...", Bounds = new Rectangle(W - 120, 64, 100, 27) };
        bBrowse.Click += delegate
        {
            using (FolderBrowserDialog fd = new FolderBrowserDialog())
            {
                fd.Description = "Escolha a pasta do Professor Layton and the New World of Steam";
                fd.ShowNewFolderButton = false;
                if (Directory.Exists(tbPath.Text)) fd.SelectedPath = tbPath.Text;
                if (fd.ShowDialog(this) == DialogResult.OK) tbPath.Text = fd.SelectedPath;
            }
        };
        lbStatus = AddLabel(p, "", 20, 104, W - 40, 80);
        tbPath.TextChanged += delegate { CheckPath(); };
        p.Controls.Add(tbPath);
        p.Controls.Add(bBrowse);
        CheckPath();
    }

    void CheckPath()
    {
        string g = Setup.FindGameRoot(tbPath.Text);
        game = g;
        if (g == null)
        {
            lbStatus.ForeColor = Color.Firebrick;
            lbStatus.Text = tbPath.Text.Trim().Length == 0
                ? "Informe a pasta do jogo."
                : "✗ O jogo não foi encontrado nesta pasta.\nEla precisa conter o LaytonGame.exe e a pasta L5LT_UE.";
        }
        else
        {
            bool ok = Setup.VersionMatches(g);
            lbStatus.ForeColor = ok ? Color.ForestGreen : Color.DarkOrange;
            lbStatus.Text = "✓ Jogo encontrado em:\n    " + g +
                (ok ? "" : "\n\n⚠ A versão do jogo parece diferente da usada na tradução. Pode haver textos faltando.") +
                (Setup.IsInstalled(g) ? "\n\nJá existe uma tradução instalada: ela será atualizada." : "");
        }
        if (cur == 2) bNext.Enabled = g != null;
    }

    void BuildReady()
    {
        Panel p = NewPage(false);
        lbReady = AddLabel(p, "", 20, 16, W - 40, 180);
        cbReg = new CheckBox
        {
            Text = "Adicionar a \"Aplicativos instalados\" do Windows (para desinstalar por lá)",
            Checked = true, Bounds = new Rectangle(20, 210, W - 40, 24)
        };
        p.Controls.Add(cbReg);
    }

    void BuildProgress()
    {
        Panel p = NewPage(false);
        lbStep = AddLabel(p, "Preparando...", 20, 18, W - 40, 20);
        pb = new ProgressBar { Bounds = new Rectangle(20, 42, W - 40, 22) };
        tbLog = new TextBox
        {
            Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical, BackColor = Color.White,
            Bounds = new Rectangle(20, 76, W - 40, FootTop - BodyTop - 92)
        };
        p.Controls.Add(pb);
        p.Controls.Add(tbLog);
    }

    void BuildFinish()
    {
        Panel p = NewPage(true);
        p.Controls.Add(Band());
        AddLabel(p, "Tradução Professor Layton NWS instalada!", 190, 24, 410, 64).Font = fBig;
        AddLabel(p, "A Tradução Professor Layton NWS foi instalada com sucesso.\n\n" +
                "Para jogar em português, abra o jogo e deixe o idioma em\n" +
                "English (US) nas opções.\n\n" +
                "Para remover depois, use \"Aplicativos instalados\" do Windows\n" +
                "ou o arquivo " + Setup.UninstallerName + "\n" +
                "na pasta do jogo.\n\n" +
                "Bom jogo e bons enigmas!", 192, 100, 410, 240);
    }

    void ShowPage(int i)
    {
        if (i < 0 || i >= pages.Count) return;
        cur = i;
        for (int k = 0; k < pages.Count; k++) pages[k].Visible = k == i;
        bool full = i == 0 || i == pages.Count - 1;
        header.Visible = !full;
        hTitle.Text = Headers[i, 0];
        hSub.Text = Headers[i, 1];
        pages[i].BringToFront();
        bBack.Enabled = i >= 1 && i <= 3;
        bNext.Text = i == 3 ? "Instalar" : i == 5 ? "Concluir" : "Avançar >";
        bNext.Enabled = i != 4 && (i != 2 || game != null);
        bCancel.Enabled = i != 4;
        bCancel.Visible = i != 5;
        bBack.Visible = i != 5;
        if (i == 2) CheckPath();
        bNext.Focus();
    }

    void Next()
    {
        if (cur == 5) { Close(); return; }
        if (cur == 2)
        {
            if (game == null) return;
            if (!Setup.VersionMatches(game) &&
                MessageBox.Show(this, "A versão do jogo nesta pasta parece diferente da usada na tradução.\n" +
                    "Pode haver textos faltando ou problemas no jogo.\n\nInstalar mesmo assim?",
                    "Versão diferente", MessageBoxButtons.YesNo, MessageBoxIcon.Warning) != DialogResult.Yes)
                return;
            lbReady.Text = "A tradução será instalada em:\n    " + game + "\n\n" +
                "Arquivos que serão adicionados:\n" +
                "    L5LT_UE\\Content\\Paks\\~mods\\zzz_PTBR_P.pak / .ucas / .utoc\n" +
                "    " + Setup.UninstallerName + "\n\n" +
                (Setup.IsInstalled(game) ? "Uma tradução já instalada será substituída por esta versão.\n\n" : "") +
                "Clique em Instalar para continuar.";
        }
        if (cur == 3) { ShowPage(4); RunInstall(); return; }
        ShowPage(cur + 1);
    }

    void RunInstall()
    {
        busy = true;
        bool register = cbReg.Checked;
        string g = game;
        BackgroundWorker bw = new BackgroundWorker { WorkerReportsProgress = true };
        bw.DoWork += delegate { Setup.Install(g, register, delegate(int pct, string msg) { bw.ReportProgress(pct, msg); }); };
        bw.ProgressChanged += delegate(object s, ProgressChangedEventArgs e)
        {
            pb.Value = Math.Min(100, e.ProgressPercentage);
            lbStep.Text = (string)e.UserState;
            tbLog.AppendText((string)e.UserState + "\r\n");
        };
        bw.RunWorkerCompleted += delegate(object s, RunWorkerCompletedEventArgs e)
        {
            busy = false;
            if (e.Error != null)
            {
                tbLog.AppendText("\r\nERRO: " + e.Error.Message + "\r\n");
                lbStep.Text = "A instalação falhou.";
                MessageBox.Show(this, "Não foi possível instalar a tradução:\n\n" + e.Error.Message +
                    "\n\nVerifique se o jogo está fechado e tente novamente.", "Erro", MessageBoxButtons.OK, MessageBoxIcon.Error);
                bCancel.Text = "Fechar";
                bCancel.Enabled = true;
                bBack.Enabled = true;
                return;
            }
            ShowPage(5);
        };
        bw.RunWorkerAsync();
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        if (busy) { e.Cancel = true; return; }
        if (cur > 0 && cur < 4 && e.CloseReason == CloseReason.UserClosing &&
            MessageBox.Show(this, "Deseja sair do instalador? A tradução não será instalada.", "Sair",
                MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes)
            e.Cancel = true;
        base.OnFormClosing(e);
    }
}

static class Program
{
    [STAThread]
    static int Main(string[] args)
    {
        bool silent = Array.IndexOf(args, "/silent") >= 0;
        List<string> rest = new List<string>();
        foreach (string a in args) if (a != "/silent") rest.Add(a);

        if (rest.Count > 0 && rest[0] == "/uninstall")
        {
            if (!silent) { Application.EnableVisualStyles(); }
            Setup.Uninstall(rest.Count > 1 ? rest[1] : null, silent);
            return Environment.ExitCode;
        }
        if (silent)
        {
            // Instalação sem janela: Instalador.exe /silent ["pasta do jogo"]
            string g = Setup.FindGameRoot(rest.Count > 0 ? rest[0] : null) ?? Setup.DetectGame();
            if (g == null) return 2;
            try { Setup.Install(g, true, delegate { }); return 0; }
            catch { return 1; }
        }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Wizard());
        return 0;
    }
}
