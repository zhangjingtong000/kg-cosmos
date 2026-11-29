# -*- coding: utf-8 -*-
r"""首屏数字守门：**渲染出来的那个数字**必须等于权威产物。

## 为什么需要（这是 `check_doc_numbers.py` 管不到的一块）

`check_doc_numbers.py` 扫的是**文件里的字**。而 `web/index.html` 的首屏数字是
`data-count="20785"` 这样的**属性**，由 `lib/voyage.js` 在运行时写进 DOM，
文案里的「评测全集 N」还是一条手写字符串。⇒ 于是有三个层次的"对"与"错"，
**只有第三层是真对**：

| 层 | 例子 | 够不够 |
|---|---|---|
| ① HTML 属性对 | `data-count="20785"` | **不够** —— 动画或运行期覆盖可能把它改掉 |
| ② JS 读的产物对 | 页面拿到的 `analytics.json` 里是 20785 | **不够** —— 台词（"评测全集 N"）是另一处手写文案 |
| ③ **屏幕上真的显示** | 断言后的 `innerText` | ✅ 只有这一层是"评委看到的" |

**2026-11-29 修（P0）**：本脚本此前把 `nebula.json` 的 `meta` 当期望值 ——
而那份产物是**单篇论文的最小样本**（179 节点 / 163 边），于是它把实现（首页读
`nebula.json`、显示 179）钉成了"真值"，永远绿。现在期望值只取**权威产物**：

| 屏上写什么 | 期望值来源 |
|---|---|
| 实体 / 关系（概览层）/ 社区 | `web/kg-data/analytics.json` → `scale` |
| 评测全集边数 | 同上 → `meta.calibers.eval_full.edges` |
| 语料篇数 / 入库篇数（eyebrow） | `web/kg-data/corpus-index.json`；干净 clone 只有 `demo/` 那份 |

`nebula.json` **不再当真值**，只用于诊断：若渲染值恰好等于它的单篇样本口径，
报错里会直接写出"这是单篇示例，不是首页口径"。

## 缺依赖时明说「未验证」

缺权威产物（如没有 `analytics.json`）时**不抛 traceback、也不装绿**：
该组断言记为未验证，末行输出 `未验证（NOT-VERIFIED）：…` 并返回 2。
`verify_all.py` 据此记为"跳过的未验证项"并打印原因，而不是把它吞成绿。

## 技术栈

**Playwright**（`tools/check_e2e_stack.py` 的判据：新增 E2E 一律 Playwright，
不许再手搓 CDP）—— 所以本文件刻意**不叫** `cdp_verify_*.py`。

用法（需要 8098 静态服务在跑，与 `verify_all.py` 同前置）：
    cd <仓库根> && python -m http.server 8098 --bind 127.0.0.1
    python tools/verify_firstscreen_numbers.py
"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _console  # noqa: E402

_console.install_ascii_fallback()

ROOT = Path(__file__).resolve().parent.parent
BASE = os.environ.get('KG_STATIC', 'http://127.0.0.1:8098/web')
PAGE = BASE + '/index.html'

WEB = ROOT / 'web' / 'kg-data'

# 权威产物路径（缺了就报「未验证」，**不拿实现顶替**）
ANALYTICS = WEB / 'analytics.json'
CORPUS_FULL = WEB / 'corpus-index.json'
CORPUS_DEMO = WEB / 'demo' / 'corpus-index.json'
NEBULA = WEB / 'nebula.json'

UNVERIFIED = []          # 缺权威产物、无法断言的组


def _json_or_none(path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except Exception as e:                                  # noqa: BLE001
        print(f'  ⚠️ 读不了 {path.relative_to(ROOT)}：{e}')
        return None


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _load():
    """读**权威产物**。返回值里只放真的能当期望值的数，缺的进 UNVERIFIED。"""
    exp, src = {}, {}

    a = _json_or_none(ANALYTICS)
    if a is None:
        UNVERIFIED.append(f'缺权威产物 {ANALYTICS.relative_to(ROOT)}'
                          '（概览层规模与评测全集边数的唯一来源）')
    else:
        scale = a.get('scale') or {}
        cal = (a.get('meta') or {}).get('calibers') or {}
        for key, val in (('nodes', scale.get('nodes')),
                         ('edges_overview', scale.get('edges')),
                         ('communities', scale.get('communities')),
                         ('edges_eval', (cal.get('eval_full') or {}).get('edges'))):
            if _is_num(val):
                exp[key] = val
                src[key] = 'analytics.json'
            else:
                UNVERIFIED.append(f'analytics.json 缺 {key}（scale / meta.calibers）')

    # 语料索引：干净 clone 里只有 demo/ 那一份（页面读的就是它）
    c = _json_or_none(CORPUS_FULL)
    csrc = CORPUS_FULL
    if c is None:
        c = _json_or_none(CORPUS_DEMO)
        csrc = CORPUS_DEMO
    if c is None:
        UNVERIFIED.append('缺 corpus-index.json（全量与 demo/ 都没有）—'
                          ' 首屏语料篇数无法核对')
    else:
        st = c.get('stats') or {}
        for key, val in (('corpus_total', st.get('total')),
                         ('corpus_in_graph', st.get('in_graph'))):
            if _is_num(val):
                exp[key] = val
                src[key] = csrc.name if csrc == CORPUS_DEMO else 'corpus-index'
            else:
                UNVERIFIED.append(f'{csrc.relative_to(ROOT)} 缺 stats.{key}')

    neb = _json_or_none(NEBULA)
    neb_meta = (neb or {}).get('meta') or {}
    return exp, src, neb_meta, csrc


def _text_num(s):
    """把页面上的 `20,785` / `20785` 读成 int；读不出返回 None。"""
    m = re.search(r'\d[\d,]*', s or '')
    if not m:
        return None
    return int(m.group(0).replace(',', ''))


def _why(got, want, neb_meta, key):
    """给"渲染值不对"补一句最可能的原因（尤其单篇示例口径）。"""
    if not neb_meta:
        return ''
    if key == 'nodes' and neb_meta.get('nodes') == got:
        return f'（{got} 是单篇示例 nebula.json 的节点数，不是首页口径 {want}）'
    if key == 'edges_overview' and neb_meta.get('edges') == got:
        return f'（{got} 是单篇示例 nebula.json 的边数，不是首页口径 {want}）'
    return ''


def main():
    print('=' * 92)
    print('首屏数字守门（**渲染出来的数** vs 权威产物）')
    print('=' * 92)
    print(f'  页面 {PAGE}')

    exp, src, neb_meta, csrc = _load()
    print('  权威取值（不取实现、不取 nebula.json 的单篇样本）：')
    for k in ('nodes', 'edges_overview', 'communities', 'edges_eval',
              'corpus_total', 'corpus_in_graph'):
        if k in exp:
            print(f'    {k:16s} {exp[k]:>8}  ← {src[k]}')
    if csrc == CORPUS_DEMO:
        print(f'    （语料索引读的是 {csrc.relative_to(ROOT)} —— 全量索引不在仓库）')
    for u in UNVERIFIED:
        print(f'    ⚠️ 未验证：{u}')
    print()

    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:                                  # pragma: no cover
        print(f'  ❌ 没有 playwright：{e}')
        return 1

    fails = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        # `reduced_motion='reduce'` ⇒ `voyage.js` 走 `REDUCED` 分支，
        # **不走 countUp 动画**而是直接写终值。这不是"绕过"断言：
        # 终值仍由同一个 `data-count` / 运行期写入逻辑算出，
        # 而动画只是插值 —— 断言逐帧插值没有意义，断言终值才有。
        page = browser.new_page(viewport={'width': 1280, 'height': 900},
                                reduced_motion='reduce')
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.goto(PAGE, wait_until='networkidle', timeout=60000)
        page.wait_for_timeout(1200)

        # ── ① eyebrow：语料篇数（含未下载）与入库数 ─────────────────
        eyebrow = page.inner_text('.eyebrow')
        print(f'  ① 首屏主题词：{eyebrow!r}')
        if 'corpus_total' in exp:
            m = re.search(r'(\d+)\s*篇论文', eyebrow)
            if not m:
                fails.append(f'首屏主题词里找不到「N 篇论文」：{eyebrow!r}')
                print('     ❌ 找不到「N 篇论文」')
            elif int(m.group(1)) != exp['corpus_total']:
                fails.append(f'首屏主题词写「{m.group(1)} 篇论文」，'
                             f'权威产物 {src["corpus_total"]} 的 stats.total 是 '
                             f'{exp["corpus_total"]}')
                print(f'     ❌ {m.group(1)} ≠ {exp["corpus_total"]}')
            else:
                print(f'     ✅ {m.group(1)} 篇论文 = {src["corpus_total"]}')
        if 'corpus_in_graph' in exp:
            m = re.search(r'入库\s*(\d+)\s*篇', eyebrow)
            if m and int(m.group(1)) != exp['corpus_in_graph']:
                fails.append(f'首屏主题词写「入库 {m.group(1)} 篇」，'
                             f'{src["corpus_in_graph"]} 的 stats.in_graph 是 '
                             f'{exp["corpus_in_graph"]}')
                print(f'     ❌ 入库 {m.group(1)} ≠ {exp["corpus_in_graph"]}')
            elif m:
                print(f'     ✅ 入库 {m.group(1)} 篇 = stats.in_graph')

        # ── ② liveFacts：三段规模 ────────────────────────────────────
        # 它由 `voyage.js` 读完 `analytics.json` 后 `lf.innerHTML = …` 写入，
        # 所以**必须等它出现** —— 等不到就是"运行期没接上产物"，
        # 那比数字写错更严重（界面会一直显示 HTML 里的死值）。
        facts = ''
        try:
            page.wait_for_function(
                "() => { const e = document.getElementById('liveFacts');"
                " return e && e.innerText.replace(/\\s/g,'').length > 10; }",
                timeout=15000)
            facts = page.inner_text('#liveFacts')
        except Exception:
            fails.append('首屏 liveFacts 始终为空 —— 运行期没接上产物，'
                         '页面在拿 HTML 里的死值显示')
            print('  ② ❌ liveFacts 为空（运行期没接上产物）')
        if facts:
            print(f'  ② liveFacts：{facts.replace(chr(10), " | ")!r}')
            # 结构是 `<span class="v">20,785</span><span class="l">实体 · 真实抽取</span>`，
            # innerText 里两个字串相邻 ⇒ 用"数字紧跟标签词"匹配。
            for key, label, exp_key in (('nodes', '实体', 'nodes'),
                                        ('edges_overview', '关系', 'edges_overview'),
                                        ('communities', '社区', 'communities')):
                if exp_key not in exp:
                    continue
                want = exp[exp_key]
                m = re.search(r'([\d,]+)\s*' + label, facts)
                got = _text_num(m.group(1)) if m else None
                if got is None:
                    fails.append(f'liveFacts 里读不到「{label}」的数字')
                    print(f'     ❌ 读不到 {label}')
                elif got != want:
                    fails.append(f'liveFacts 的「{label}」显示 {got}，'
                                 f'权威产物是 {want}' + _why(got, want, neb_meta, key))
                    print(f'     ❌ {label} {got} ≠ {want}')
                else:
                    print(f'     ✅ {label} {got} = 产物')

            # ── ③ 评测全集边数：**文案里的手写数**（最容易漏的一处） ──
            if 'edges_eval' in exp:
                m = re.search(r'评测全集\s*(\d[\d,]*)', facts)
                if not m:
                    fails.append('liveFacts 里没有「评测全集 N」这一句 —— '
                                 '口径说明被删掉了（概览层边数会被误读成全集）')
                    print('     ❌ 缺「评测全集 N」')
                else:
                    got = _text_num(m.group(1))
                    if got != exp['edges_eval']:
                        fails.append(f'liveFacts 的「评测全集」显示 {got}，'
                                     f'analytics.json 的 calibers.eval_full.edges 是 '
                                     f'{exp["edges_eval"]}')
                        print(f'     ❌ 评测全集 {got} ≠ {exp["edges_eval"]}')
                    else:
                        print(f'     ✅ 评测全集 {got} = analytics.json')

        # ── ④ figNodes / figEdges：**渲染出来的数值** ────────────────
        # 逐屏滚动到第 2 屏触发 IntersectionObserver，再等终值稳定。
        page.evaluate("document.getElementById('ch-1').scrollIntoView()")
        page.wait_for_timeout(600)
        for fid, key, label in (('figNodes', 'nodes', '实体（概览层）'),
                                ('figEdges', 'edges_overview', '关系（概览层）')):
            if key not in exp:
                continue
            want = exp[key]
            if not page.query_selector(f'#{fid}'):
                fails.append(f'首屏找不到 #{fid} —— 尺度那一屏的结构变了')
                print(f'  ④ ❌ 找不到 #{fid}')
                continue
            # **等渲染出来的终值**：`countUp()` 是 1400ms 的缓动动画，
            # 运行期写入又会在产物到货后直接改终值。
            # 只等"等于期望值"会在超时后继续读 —— 那时读到的是错值，正是要报的。
            try:
                page.wait_for_function(
                    "([id, w]) => { const e = document.getElementById(id);"
                    " if (!e) return false;"
                    " const t = e.innerText.replace(/[^0-9]/g, '');"
                    " return t !== '' && parseInt(t, 10) === w; }",
                    arg=[fid, want], timeout=8000)
            except Exception:
                pass
            shown = page.inner_text(f'#{fid}')
            got = _text_num(shown)
            attr = page.get_attribute(f'#{fid}', 'data-count')
            print(f'  ④ {label}: 渲染 {shown!r}（data-count={attr!r}）')
            if got != want:
                fails.append(f'{fid} 渲染出 {shown!r}（{got}），权威产物是 {want}'
                             + _why(got, want, neb_meta, key)
                             + f'（data-count={attr!r} —— 属性对不代表渲染对）')
                print(f'     ❌ {got} ≠ {want}')
            else:
                print(f'     ✅ {got} = 产物')
            # 静态兜底值也必须对：产物到货前那一瞬（以及产物 404 时）显示的就是它。
            if attr is not None and _text_num(attr) is not None and _text_num(attr) != want:
                fails.append(f'#{fid} 的静态 data-count={attr!r} 与权威产物 {want} 不符'
                             '（产物取不到时界面会停在错数上）')
                print(f'     ❌ data-count {attr} ≠ {want}')

        # ── ⑤ figNodes 的社区注释文案 ────────────────────────────────
        note = (page.inner_text('#ch-1 .grid .fig:nth-child(1) .d')
                if page.query_selector('#ch-1 .grid .fig:nth-child(1) .d') else '')
        m = re.search(r'(\d+)\s*个社区', note)
        print(f'  ⑤ 社区注释：{note!r}')
        if 'communities' in exp and not m:
            fails.append(f'figNodes 的社区注释里读不到「N 个社区」：{note!r}')
            print('     ❌ 读不到社区数')
        elif 'communities' in exp and int(m.group(1)) != exp['communities']:
            fails.append(f'社区注释写 {m.group(1)}，analytics.json 的 '
                         f'scale.communities 是 {exp["communities"]}')
            print(f'     ❌ {m.group(1)} ≠ {exp["communities"]}')
        elif 'communities' in exp:
            print(f'     ✅ {m.group(1)} 个社区 = analytics.json')

        if errs:
            fails.append(f'页面有 JS 报错：{errs[:2]}')
            print(f'  ❌ 页面 JS 报错：{errs[:2]}')
        browser.close()

    print()
    print('=' * 92)
    if fails:
        print(f'发现 {len(fails)} 处问题：')
        for f in fails:
            print('  · ' + f)
        return 1
    if UNVERIFIED:
        print('未验证（NOT-VERIFIED）：')
        for u in UNVERIFIED:
            print('  · ' + u)
        # **最后一行必须是标记**：`verify_all.py` 只认最后一行，
        # 这样"既有未验证项、又有真失败"时不会被误当成跳过。
        print('NOT-VERIFIED：' + '；'.join(UNVERIFIED)[:300])
        return 2
    print('✅ 首屏渲染出的数字与权威产物一致')
    return 0


if __name__ == '__main__':
    sys.exit(main())
