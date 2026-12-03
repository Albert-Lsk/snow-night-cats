"""Render the 3 s closing card and join it to the film.

  python3 tools/endcard.py still 2.0          -> out/endcard_t2.0.jpg (preview)
  python3 tools/endcard.py video              -> out/endcard.mp4, out/snow-night-cats-x.mp4 (film + card)
"""
import base64, functools, http.server, pathlib, shutil, socketserver, subprocess, sys, threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FPS, DUR = 30, 3.0


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "video"
    port = serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1080})
        pg.goto(f"http://127.0.0.1:{port}/tools/endcard.html")
        info = pg.evaluate("async () => await window.CARD_READY")
        print("source:", info)
        if mode == "still":
            t = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
            url = pg.evaluate("t => CARD.draw(t)", t)
            out = ROOT / f"out/endcard_t{t}.jpg"
            out.write_bytes(base64.b64decode(url.split(",", 1)[1])); print(out)
        else:
            fr = ROOT / "out/endframes"
            shutil.rmtree(fr, ignore_errors=True); fr.mkdir(parents=True)
            for i in range(int(FPS*DUR)):
                url = pg.evaluate("t => CARD.draw(t)", i/FPS)
                (fr / f"{i:05d}.jpg").write_bytes(base64.b64decode(url.split(",", 1)[1]))
            card = ROOT / "out/endcard.mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(fr / "%05d.jpg"),
                            "-vf", "scale=in_range=pc:in_color_matrix=bt601:flags=accurate_rnd+full_chroma_int+full_chroma_inp,format=gbrp,scale=out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", str(card)], check=True)
            film = ROOT / "out/snow-night-cats.mp4"
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(film)],
                                       capture_output=True, text=True, check=True).stdout)
            out = ROOT / "out/snow-night-cats-x.mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(film), "-i", str(card), "-filter_complex",
                            f"[0][1]xfade=transition=fade:duration=0.6:offset={dur - 0.6:.3f},format=yuv420p",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", str(out)], check=True)
            print("video:", out)
        b.close()


if __name__ == "__main__":
    main()
