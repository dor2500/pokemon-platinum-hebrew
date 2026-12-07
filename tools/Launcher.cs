using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Threading.Tasks;
using System.Windows.Forms;

[assembly: AssemblyTitle("Pokemon Platinum Hebrew")]
[assembly: AssemblyVersion("1.3.0.0")]

class Launcher {
  public const string Title = "פוקימון פלטינום בעברית";
  const string Ver = "1.3.0.0";

  [STAThread]
  static void Main(string[] args) {
    if (args.Length == 4 && args[0] == "--apply") {
      File.WriteAllBytes(args[3], Bps.Apply(File.ReadAllBytes(args[1]), File.ReadAllBytes(args[2])));
      return;
    }

    Application.EnableVisualStyles();
    Application.SetCompatibleTextRenderingDefault(false);

    string baseDir = AppDomain.CurrentDomain.BaseDirectory;
    string dir = File.Exists(Path.Combine(baseDir, "emulator", "melonDS.exe"))
      ? baseDir
      : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "PokemonPlatinumHebrew");

    string emu = Path.Combine(dir, "emulator", "melonDS.exe");
    string rom = Path.Combine(dir, "game", "pokemon_platinum_he.nds");
    string patch = Path.Combine(dir, "pokemon_platinum_hebrew.bps");
    string verFile = Path.Combine(dir, "version.txt");

    bool needsExtract = !File.Exists(emu) || !File.Exists(patch)
      || !File.Exists(verFile) || File.ReadAllText(verFile).Trim() != Ver;

    if (!needsExtract && File.Exists(emu) && File.Exists(rom)) {
      LaunchEmulator(emu, rom);
      return;
    }

    Application.Run(new SetupForm(dir, emu, rom, patch, verFile, needsExtract));
  }

  public static void LaunchEmulator(string emu, string rom) {
    var psi = new ProcessStartInfo(emu, "\"" + rom + "\"");
    psi.WorkingDirectory = Path.GetDirectoryName(emu);
    psi.UseShellExecute = false;
    Process.Start(psi);
  }
}

class SetupForm : Form {
  readonly string dir, emu, rom, patch, verFile;
  readonly Label status;
  readonly Button btn;

  public SetupForm(string dir, string emu, string rom, string patch, string verFile, bool needsExtract) {
    this.dir = dir; this.emu = emu; this.rom = rom; this.patch = patch; this.verFile = verFile;

    Text = Launcher.Title;
    ClientSize = new Size(460, 250);
    FormBorderStyle = FormBorderStyle.FixedDialog;
    MaximizeBox = false;
    StartPosition = FormStartPosition.CenterScreen;
    RightToLeft = RightToLeft.Yes;
    RightToLeftLayout = true;
    BackColor = Color.FromArgb(15, 23, 42);
    ForeColor = Color.FromArgb(248, 250, 252);
    Font = new Font("Segoe UI", 10.5f);

    var header = new Label {
      Text = "פוקימון פלטינום בעברית · גרסה 1.3",
      Font = new Font("Segoe UI", 14f, FontStyle.Bold),
      ForeColor = Color.White,
      Location = new Point(24, 20),
      Size = new Size(412, 32),
      TextAlign = ContentAlignment.MiddleRight
    };

    var desc = new Label {
      Text = "בהפעלה הראשונה יש לבחור את קובץ ה-ROM המקורי שלך:\r\nPokémon Platinum (USA, קוד CPUE).\r\nהמשחק יתורגם לעברית, יישמר במחשב וייפתח אוטומטית.",
      ForeColor = Color.FromArgb(203, 213, 225),
      Location = new Point(24, 62),
      Size = new Size(412, 66),
      TextAlign = ContentAlignment.TopRight
    };

    btn = new Button {
      Text = "בחר קובץ ROM (.nds) ושחק",
      Font = new Font("Segoe UI", 11f, FontStyle.Bold),
      BackColor = Color.FromArgb(37, 99, 235),
      ForeColor = Color.White,
      FlatStyle = FlatStyle.Flat,
      Location = new Point(24, 142),
      Size = new Size(412, 44),
      Cursor = Cursors.Hand
    };
    btn.FlatAppearance.BorderSize = 0;
    btn.Click += OnPickRom;

    status = new Label {
      Text = needsExtract ? "מכין את קבצי האמולטור..." : "מוכן לבחירת קובץ ה-ROM.",
      ForeColor = Color.FromArgb(148, 163, 184),
      Location = new Point(24, 200),
      Size = new Size(412, 32),
      TextAlign = ContentAlignment.MiddleRight
    };

    Controls.AddRange(new Control[] { header, desc, btn, status });

    if (needsExtract) {
      btn.Enabled = false;
      Shown += async (s, e) => {
        try {
          await Task.Run(() => ExtractPayload());
          if (File.Exists(emu) && File.Exists(rom)) {
            Launcher.LaunchEmulator(emu, rom);
            Close();
            return;
          }
          status.Text = "הקבצים מוכנים. לחץ לבחירת ה-ROM.";
          status.ForeColor = Color.FromArgb(74, 222, 128);
          btn.Enabled = true;
        } catch (Exception ex) {
          status.Text = "שגיאה בחילוץ: " + ex.Message;
          status.ForeColor = Color.FromArgb(248, 113, 113);
        }
      };
    }
  }

  void ExtractPayload() {
    using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip")) {
      if (s == null) return;
      Directory.CreateDirectory(dir);
      string tmp = Path.Combine(dir, "_payload.zip");
      using (var fs = File.Create(tmp)) s.CopyTo(fs);
      using (var z = ZipFile.OpenRead(tmp)) {
        foreach (var entry in z.Entries) {
          if (string.IsNullOrEmpty(entry.Name)) continue;
          string dest = Path.GetFullPath(Path.Combine(dir, entry.FullName));
          if (!dest.StartsWith(Path.GetFullPath(dir), StringComparison.OrdinalIgnoreCase)) continue;
          Directory.CreateDirectory(Path.GetDirectoryName(dest));
          entry.ExtractToFile(dest, true);
        }
      }
      File.Delete(tmp);
      File.WriteAllText(verFile, Ver);
    }
  }

  async void OnPickRom(object sender, EventArgs e) {
    if (!File.Exists(emu)) { SetError("חסר הקובץ emulator\\melonDS.exe"); return; }
    if (!File.Exists(patch)) { SetError("חסר הקובץ pokemon_platinum_hebrew.bps"); return; }

    var dlg = new OpenFileDialog {
      Title = "בחר את Pokémon Platinum (.nds)",
      Filter = "Nintendo DS ROM (*.nds)|*.nds|כל הקבצים|*.*",
      CheckFileExists = true
    };
    if (dlg.ShowDialog(this) != DialogResult.OK) return;

    btn.Enabled = false;
    status.ForeColor = Color.FromArgb(250, 204, 21);
    status.Text = "מתרגם את המשחק לעברית, נא להמתין...";

    try {
      string srcPath = dlg.FileName;
      await Task.Run(() => {
        byte[] outp = Bps.Apply(File.ReadAllBytes(srcPath), File.ReadAllBytes(patch));
        Directory.CreateDirectory(Path.GetDirectoryName(rom));
        File.WriteAllBytes(rom, outp);
      });
      Launcher.LaunchEmulator(emu, rom);
      Close();
    } catch (Exception ex) {
      btn.Enabled = true;
      SetError(ex.Message);
    }
  }

  void SetError(string msg) {
    status.ForeColor = Color.FromArgb(248, 113, 113);
    status.Text = msg.Replace("\n", " ");
  }

  const string Ver = "1.3.0.0";
}

static class Bps {
  static uint[] table;
  static uint Crc(byte[] d, int len) {
    if (table == null) {
      table = new uint[256];
      for (uint i = 0; i < 256; i++) { uint c = i; for (int k = 0; k < 8; k++) c = (c & 1) != 0 ? 0xEDB88320 ^ (c >> 1) : c >> 1; table[i] = c; }
    }
    uint r = 0xFFFFFFFF;
    for (int i = 0; i < len; i++) r = table[(r ^ d[i]) & 0xFF] ^ (r >> 8);
    return r ^ 0xFFFFFFFF;
  }
  static ulong Num(byte[] d, ref int p) {
    ulong n = 0, shift = 1;
    while (true) { byte x = d[p++]; n += (ulong)(x & 0x7F) * shift; if ((x & 0x80) != 0) return n; shift <<= 7; n += shift; }
  }
  static uint U32(byte[] d, int p) { return BitConverter.ToUInt32(d, p); }

  public static byte[] Apply(byte[] src, byte[] patch) {
    if (patch.Length < 16 || patch[0] != 'B' || patch[1] != 'P' || patch[2] != 'S' || patch[3] != '1')
      throw new Exception("קובץ התיקון פגום.");
    if (Crc(patch, patch.Length - 4) != U32(patch, patch.Length - 4)) throw new Exception("קובץ התיקון פגום.");
    if (Crc(src, src.Length) != U32(patch, patch.Length - 12))
      throw new Exception("זה לא קובץ ה-ROM הנכון (נדרש Pokémon Platinum US).");
    int p = 4;
    Num(patch, ref p); int tsize = (int)Num(patch, ref p); int msize = (int)Num(patch, ref p); p += msize;
    byte[] o = new byte[tsize];
    int op = 0, srel = 0, trel = 0, end = patch.Length - 12;
    while (p < end) {
      ulong d = Num(patch, ref p); int cmd = (int)(d & 3); int len = (int)(d >> 2) + 1;
      if (cmd == 0) Buffer.BlockCopy(src, op, o, op, len);
      else if (cmd == 1) { Buffer.BlockCopy(patch, p, o, op, len); p += len; }
      else {
        ulong v = Num(patch, ref p); int off = (int)(v >> 1); if ((v & 1) != 0) off = -off;
        if (cmd == 2) { srel += off; Buffer.BlockCopy(src, srel, o, op, len); srel += len; }
        else { trel += off; for (int i = 0; i < len; i++) o[op + i] = o[trel + i]; trel += len; }
      }
      op += len;
    }
    if (Crc(o, o.Length) != U32(patch, patch.Length - 8)) throw new Exception("שגיאה ביצירת המשחק.");
    return o;
  }
}
