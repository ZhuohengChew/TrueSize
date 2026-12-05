"""Open a public HTTPS address to the web app and show it as a QR code.

Run from truesize-app/:  api\\.venv\\Scripts\\python tools\\tunnel.py
The address is saved to api/data/public_url.txt so the site can build phone QR codes from it.

Two ways, picked from api/.env:
  NGROK_DOMAIN set (with NGROK_AUTHTOKEN): ngrok with your free fixed address. Same address every start,
      so the Colab worker and phone bookmarks never change.
  otherwise: a Cloudflare quick tunnel. No account, but the address changes every start.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
URL_FILE = ROOT / "api" / "data" / "public_url.txt"
PORT = sys.argv[1] if len(sys.argv) > 1 else "3000"


def env_file() -> dict[str, str]:
    """api/.env as a dict. Values are never printed."""
    out = {}
    f = ROOT / "api" / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            k, sep, v = line.partition("=")
            if sep and not k.strip().startswith("#"):
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def find(name: str, guesses: tuple[str, ...]) -> str | None:
    exe = shutil.which(name)
    for g in guesses:  # just installed: this window may not have the new PATH yet
        if not exe and Path(os.path.expandvars(g)).exists():
            exe = os.path.expandvars(g)
    return exe


def domain_of(value: str) -> str:
    return re.sub(r"^https?://", "", value).strip().strip("/")


def show(url: str, fixed: bool):
    URL_FILE.parent.mkdir(parents=True, exist_ok=True)
    URL_FILE.write_text(url)
    print("\n" + "=" * 64)
    print("  Public address (phones and the Colab worker use this):")
    print("  " + url)
    print("  " + ("Fixed: it stays the same every start." if fixed else "It changes every time the tunnel starts."))
    print("=" * 64 + "\n")
    try:
        import segno
        segno.make(url).terminal(compact=True)
    except Exception:
        pass
    print("\nKeep this window open. Press Ctrl+C to stop the tunnel.\n")


def run(cmd: list[str], extra_env: dict[str, str], pick_url, fixed: bool) -> int:
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
                            env={**os.environ, **extra_env})
    shown = False
    try:
        for line in proc.stdout:
            url = pick_url(line)
            if url and not shown:
                shown = True
                show(url, fixed)
            elif not shown and ("ERR" in line or "error" in line.lower() or "lvl=eror" in line):
                print(line.rstrip())
    except KeyboardInterrupt:
        pass
    finally:
        proc.terminate()
        URL_FILE.unlink(missing_ok=True)
    return 0 if shown else 1


def ngrok(cfg: dict[str, str]) -> int:
    exe = find("ngrok", (r"%LOCALAPPDATA%\Microsoft\WindowsApps\ngrok.exe",))
    if not exe:
        print("ngrok is not installed. Install it once with:\n    winget install ngrok.ngrok\n"
              "then close this window and run start.bat again.")
        return 1
    domain = domain_of(cfg["NGROK_DOMAIN"])
    if not cfg.get("NGROK_AUTHTOKEN"):
        print("NGROK_DOMAIN is set but NGROK_AUTHTOKEN is empty in api/.env.")
        return 1
    # A config file of our own, so an older ngrok sign-in on this laptop (its own ngrok.yml, maybe another
    # account) is never used. api/data is not in git.
    conf = ROOT / "api" / "data" / "ngrok.yml"
    conf.parent.mkdir(parents=True, exist_ok=True)
    token = cfg["NGROK_AUTHTOKEN"]
    conf.write_text('version: "3"\nagent:\n  authtoken: "' + token + '"\n', encoding="utf-8")
    want = f"https://{domain}"

    def pick(line):
        m = re.search(r"url=(https://\S+)", line)
        return want if m and domain in m.group(1) else None
    code = run([exe, "http", PORT, f"--url={want}", f"--config={conf}", "--log=stdout", "--log-format=logfmt"],
               {}, pick, True)
    if code:
        print("\nngrok did not start. Check NGROK_AUTHTOKEN and NGROK_DOMAIN in api/.env "
              "(dashboard.ngrok.com: 'Your Authtoken' and 'Domains').")
    return code


def cloudflare() -> int:
    exe = find("cloudflared", (r"C:\Program Files (x86)\cloudflared\cloudflared.exe",
                               r"C:\Program Files\cloudflared\cloudflared.exe"))
    if not exe:
        print("cloudflared is not installed. Install it once with:\n"
              "    winget install Cloudflare.cloudflared\n"
              "then close this window and run start.bat again.\n"
              "Until then the site works on this laptop only: http://localhost:" + PORT)
        return 1

    def pick(line):
        m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
        return m.group(0) if m else None
    return run([exe, "tunnel", "--url", f"http://localhost:{PORT}"], {}, pick, False)


def main():
    cfg = env_file()
    if cfg.get("NGROK_DOMAIN"):
        return ngrok(cfg)
    return cloudflare()


if __name__ == "__main__":
    sys.exit(main())
