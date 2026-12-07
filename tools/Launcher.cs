using System; using System.Diagnostics; using System.IO; using System.IO.Compression; using System.Reflection; using System.Windows.Forms;
[assembly: System.Reflection.AssemblyTitle("Pokemon Platinum Hebrew")]
[assembly: System.Reflection.AssemblyVersion("1.2.0.0")]
class Launcher {
  const string Title = "פוקימון פלטינום בעברית";
  const string Ver = "1.2.0.0";

  [STAThread] static void Main(string[] args) {
    if (args.Length == 4 && args[0] == "--apply") {   // command-line patching: --apply rom.nds patch.bps out.nds
      File.WriteAllBytes(args[3], Bps.Apply(File.ReadAllBytes(args[1]), File.ReadAllBytes(args[2])));
      return;
    }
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

    if (needsExtract) {
      using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip")) {
        if (s != null) {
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
    }

    if (!File.Exists(emu)) { Error("חסר הקובץ emulator\\melonDS.exe"); return; }
    if (!File.Exists(rom)) {
      if (!File.Exists(patch)) { Error("חסר הקובץ pokemon_platinum_hebrew.bps"); return; }
      Info("בהפעלה הראשונה צריך לבחור את קובץ ה-ROM המקורי שלך של\n" +
        "Pokémon Platinum (US, קוד CPUE).\nהמשחק יתורגם לעברית ויישמר במחשב.");
      var dlg = new OpenFileDialog();
      dlg.Title = "בחר את Pokémon Platinum (.nds)";
      dlg.Filter = "Nintendo DS ROM (*.nds)|*.nds|כל הקבצים|*.*";
      if (dlg.ShowDialog() != DialogResult.OK) return;
      try {
        byte[] outp = Bps.Apply(File.ReadAllBytes(dlg.FileName), File.ReadAllBytes(patch));
        Directory.CreateDirectory(Path.GetDirectoryName(rom));
        File.WriteAllBytes(rom, outp);
      } catch (Exception e) { Error(e.Message); return; }
      Info("התרגום הותקן! בהפעלות הבאות המשחק ייפתח ישר.");
    }
    var psi = new ProcessStartInfo(emu, "\"" + rom + "\"");
    psi.WorkingDirectory = Path.GetDirectoryName(emu);
    psi.UseShellExecute = false;
    Process.Start(psi);
  }

  const MessageBoxOptions Rtl = MessageBoxOptions.RtlReading | MessageBoxOptions.RightAlign;
  static void Info(string m) { MessageBox.Show(m, Title, MessageBoxButtons.OK, MessageBoxIcon.Information, MessageBoxDefaultButton.Button1, Rtl); }
  static void Error(string m) { MessageBox.Show(m, Title, MessageBoxButtons.OK, MessageBoxIcon.Error, MessageBoxDefaultButton.Button1, Rtl); }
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
      throw new Exception("זה לא קובץ ה-ROM הנכון.\nצריך Pokémon Platinum בגרסה האמריקאית (CPUE), לא מכווץ ולא ערוך.");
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
