# 四只猫的雪夜 · Four Cats, One Snowy Night

一个 HTML 文件画出来的 16 秒短片：下雪的夜里，四只羊毛毡质感的猫。没有图片、没有 3D 模型、没有外部库，每一帧都是浏览器里的着色器（GLSL）现算的。

A 16-second film rendered by a single HTML file: four felted cats on a snowy night. No images, no 3D models, no libraries. Every frame is computed by a fragment shader in the browser.

## 看 · Watch

在线版 · Live: https://albert-lsk.github.io/snow-night-cats/

浏览器打开 `index.html` 就是实时版：拖动转视角，滚轮拉近，双击回到镜头。需要支持 WebGL2 的浏览器。

Open `index.html` in a WebGL2 browser. Drag to orbit, scroll to zoom, double-click to return to the film camera.

## 渲成视频 · Render the film

```bash
pip install playwright && playwright install chromium
python3 tools/render.py still 3.4 --size 1080 --spp 24      # one frame
python3 tools/render.py video --size 1080 --spp 24          # out/snow-night-cats.mp4
python3 tools/endcard.py video                              # + 3 s closing card
```

在 Apple M4 上，1080×1080、每帧 24 次采样，大约 1 秒一帧。

## 里面有什么 · What's inside

- 光线步进（raymarching）的有向距离场：猫是椭球、胶囊、三角耳朵用平滑并集捏出来的
- 三盏光：画外的炉火（主光）、落地灯、从窗户进来的月光；面光源随机采样出软阴影
- 窗外：远山、亮灯的房子、松树、五层不同远近的雪
- 窗户上的霜、灯串的光晕、月光的体积光、景深和胶片颗粒

## 猫 · The cats

fufu（窗台上的三花）、眠眠（看雪的虎斑三花）、吉吉（睡觉的白猫）、布布（地毯上的蓝猫）。照着它们的照片做的。

Written by Claude Opus 5.5 in Claude Code for [@ALSK_ai](https://x.com/ALSK_ai).

## 授权 · License

MIT + Commons Clause：可以改、可以分享，不能拿去卖。见 `LICENSE`。
