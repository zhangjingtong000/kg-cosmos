# 第三方依赖与许可证留存（THIRD-PARTY NOTICES）

本仓库自带一批**第三方前端库与字体**（为了「断网可跑」而本地化，见 README 与
`docs/REPO_HYGIENE.md`）。它们**不是本项目原创**，各自的许可证与版权归原作者所有。
本文件按 `git ls-files` 口径列出这些本地化文件、版本、许可证与上游地址。

- 一次性核对：2026-11-29，对照 `web/lib/` 内文件的实际版本横幅与 `tools/fetch_*.py`
  里锁定的版本号。
- **本项目自己的代码**以根目录 [LICENSE](LICENSE)（MIT）授权；本文件列的第三方件按其各自条款授权。
- 若上游许可证文本要求随分发附带全文（如 Apache-2.0、OFL、GSAP 标准许可），
  请以本文件给出的上游链接为准并保留本说明；再次分发时不要删除本文件。

## 一、JavaScript 库

| 组件 | 版本 | 许可证 | 仓库内文件 | 上游 |
|---|---|---|---|---|
| three.js | r160 | MIT | `web/lib/three/build/three.module.js`、`web/lib/three/examples/jsm/**` | https://github.com/mrdoob/three.js |
| 3d-force-graph | 1.80.0（约 1.2 MB 打包件） | MIT | `web/lib/3d-force-graph.min.js` | https://github.com/vasturiano/3d-force-graph |
| three-spritetext | 1.9.0 | MIT | `web/lib/three-spritetext.min.js` | https://github.com/vasturiano/three-spritetext |
| pdf.js（pdfjs-dist） | 4.6.82 | Apache-2.0 | `web/lib/pdfjs/pdf.min.mjs`、`web/lib/pdfjs/pdf.worker.min.mjs` | https://github.com/mozilla/pdf.js |
| GSAP + 11 个插件（共 12 个文件） | 3.15.0 | GreenSock Standard License（**免版税，但不是 MIT**） | `web/lib/gsap/*.min.js`（gsap / ScrollTrigger / ScrollSmoother / SplitText / DrawSVGPlugin / ScrambleTextPlugin / Flip / Observer / MotionPathPlugin / ScrollToPlugin / CustomEase / CustomWiggle） | https://gsap.com · 条款 https://gsap.com/standard-license |

说明：

- **`3d-force-graph.min.js` 是打包件**，内部已内联其依赖：`d3-force-3d` 与 `d3-*` 系列
  （ISC）、`kapsule`（MIT）、`three`（MIT）、`debounce`（MIT）等。上游打包件未逐条附带
  各依赖的许可证全文；如需精确到子依赖的版权声明，请以上游 `package.json`/`node_modules`
  为准，或按 https://github.com/vasturiano/3d-force-graph 的 `dist/` 重新取件。
- **GSAP 3.13 起，原「Club GreenSock」插件（DrawSVGPlugin、SplitText、ScrambleTextPlugin、
  ScrollSmoother 等）已并入标准许可**，本项目使用时按上述标准许可执行；它不是 OSI
  开源许可，不能按 MIT 转载。
- three.js 版本号来自 `web/lib/three/build/three.module.js` 的 `REVISION = '160'` 与
  `tools/fetch_three_local.py` 里的 `VER = "0.160.0"`；pdf.js 版本来自
  `tools/fetch_pdfjs_local.py` 的 `VER = "4.6.82"`。
- **5 个 `web/legacy/` 历史原型页**仍从 `esm.sh` 运行时拉取依赖（README 与
  `docs/REPO_HYGIENE.md` 有口径）；那是运行时依赖，不在本仓库内，也不由本文件留存。

## 二、字体（`web/lib/fonts/`，由 `tools/build_fonts.py` 下载并子集化）

| 字体 | 许可证 | 仓库内文件 | 上游 |
|---|---|---|---|
| Noto Sans SC | SIL OFL 1.1 | `notosanssc-{300,400,500}-0.woff2` | https://fonts.google.com/noto |
| Noto Serif SC | SIL OFL 1.1 | `notoserifsc-{400,600,700,900}-0.woff2` | https://fonts.google.com/noto |
| Playfair Display | SIL OFL 1.1 | `playfair-{400,700,900}-0.woff2` | https://fonts.google.com/specimen/Playfair+Display |
| 得意黑 Smiley Sans | SIL OFL 1.1 | `smiley-sans.woff2` | https://github.com/atelier-anchor/smiley-sans |

字体文件是按项目实际用字**子集化**后的产物（`web/lib/fonts/_subset-chars.json` 记录用字集），
不是上游完整字体；OFL 允许修改与再分发，但**不得单独售卖字体**，且保留本说明。

## 三、Python 依赖

Python 侧依赖见 [requirements.lock](requirements.lock)（精确版本）与
[requirements.txt](requirements.txt)（下界）。它们通过 pip 安装、不随仓库分发，
各自许可证以其 PyPI 页面为准，本仓库不复制其代码。
