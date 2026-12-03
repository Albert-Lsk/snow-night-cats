"""Render 四只猫的雪夜 through headless Chromium on the GPU (ANGLE Metal).

  python3 tools/render.py still 0 8 15.5 [--size 540 --spp 4]   -> out/stills/t08.00.png ...
  python3 tools/render.py video [--size 1080 --spp 24 --fps 30]    -> out/snow-night-cats.mp4
  python3 tools/render.py video --start 12 --end 14 --size 540     -> partial preview clip
"""
import argparse, base64, functools, http.server, pathlib, shutil, socketserver, subprocess, sys, threading, time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
GPU_ARGS = ["--headless=new", "--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist"]


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]


def open_page(p, port):
    b = p.chromium.launch(headless=False, args=GPU_ARGS)
    pg = b.new_page(viewport={"width": 320, "height": 320})
    errs = []
    pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"http://127.0.0.1:{port}/index.html?render=1")
    try:
        pg.wait_for_function("!!window.FILM_READY || !!window.SHADER_ERROR", timeout=120000)
    except Exception as e:
        print("LOAD FAILED:", e, *errs, sep="\n"); sys.exit(1)
    err = pg.evaluate("window.SHADER_ERROR || null")
    if err:
        print("SHADER ERROR:\n" + err); sys.exit(1)
    renderer = pg.evaluate("async () => await window.FILM_READY")
    if "SwiftShader" in str(renderer) or "Apple" not in str(renderer):
        print("NOT ON THE GPU:", renderer); sys.exit(1)
    return b, pg, errs


def render(pg, t, spp, size, path, aperture=None):
    jpg = str(path).endswith(".jpg")
    url = pg.evaluate("async ([t, spp, w, h, type, q, ap]) => await FILM.renderAt(t, spp, w, h, type, q, ap)",
                      [t, spp, size, size, "image/jpeg" if jpg else "image/png", 0.95, aperture])
    pathlib.Path(path).write_bytes(base64.b64decode(url.split(",", 1)[1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["still", "video"])
    ap.add_argument("times", nargs="*", type=float)
    ap.add_argument("--size", type=int, default=540)
    ap.add_argument("--spp", type=int, default=4)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--aperture", type=float, default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--cam", default=None, help="px,py,pz,tx,ty,tz  (focus on target)")
    ap.add_argument("--tag", default="")
    ap.add_argument("--dbgl", type=float, default=0)
    a = ap.parse_args()
    port = serve()
    with sync_playwright() as p:
        b, pg, errs = open_page(p, port)
        if a.debug: pg.evaluate("window.DEBUG = true")
        if a.dbgl: pg.evaluate(f"window.DBGL = {a.dbgl}")
        if a.cam:
            v = [float(x) for x in a.cam.split(",")]
            pg.evaluate("v => { window.CAM_OVERRIDE = {pos: v.slice(0,3), tar: v.slice(3,6), fpt: v.slice(3,6)}; }", v)
        if a.mode == "still":
            outd = ROOT / "out/stills"; outd.mkdir(parents=True, exist_ok=True)
            for t in a.times or [0.0]:
                t0 = time.time()
                path = outd / f"{a.tag}t{t:05.2f}.png"
                render(pg, t, a.spp, a.size, path, a.aperture)
                print(f"{path}  {time.time() - t0:.1f}s", flush=True)
        else:
            dur = pg.evaluate("FILM.DUR")
            end = a.end if a.end is not None else dur
            frames = ROOT / "out/frames"
            shutil.rmtree(frames, ignore_errors=True); frames.mkdir(parents=True)
            n = int(round((end - a.start)*a.fps))
            t0 = time.time()
            for i in range(n):
                t = a.start + i/a.fps
                render(pg, t, a.spp, a.size, frames / f"{i:05d}.jpg", a.aperture)
                if i % 15 == 0:
                    el = time.time() - t0
                    print(f"frame {i}/{n}  t={t:.2f}  {el/(i+1):.2f}s/frame  eta {el/(i+1)*(n-i-1)/60:.1f} min", flush=True)
            out = pathlib.Path(a.out) if a.out else ROOT / "out/snow-night-cats.mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", str(frames / "%05d.jpg"),
                            "-vf", "scale=in_range=pc:in_color_matrix=bt601:flags=accurate_rnd+full_chroma_int+full_chroma_inp,format=gbrp,scale=out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", str(out)], check=True)
            print("video:", out, flush=True)
        for e in errs[:5]: print("console:", e)
        b.close()


if __name__ == "__main__":
    main()
