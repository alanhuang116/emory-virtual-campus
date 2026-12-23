// The browser a measuring tool has started goes before everything else that works on this machine at the same time (builds, other tests): only then are its times worth anything. Windows only; elsewhere nothing happens.
import { execFile } from 'node:child_process';
/** Gives every process started by this program a higher priority. Call it again after a new page: that is a new process. */
export const goFirst = (level = 'High') => new Promise((done) => {
  if (process.platform !== 'win32') return done(0);
  const ps = `$all = Get-CimInstance Win32_Process -Property ProcessId,ParentProcessId,Name; $mine = @(${process.pid}); do { $n = $mine.Count; $mine = @($mine + ($all | Where-Object { $mine -contains $_.ParentProcessId -and $mine -notcontains $_.ProcessId -and $_.Name -match 'chrome|firefox|playwright|webkit' } | ForEach-Object { $_.ProcessId })) } while ($mine.Count -gt $n); $k = 0; foreach ($p in $mine) { if ($p -ne ${process.pid}) { try { (Get-Process -Id $p -ErrorAction Stop).PriorityClass = '${level}'; $k++ } catch {} } }; $k`;
  execFile('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command', ps], { timeout: 20000 }, (_e, out) => done(Number(String(out).trim()) || 0));
});
