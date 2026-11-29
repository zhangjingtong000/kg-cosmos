# -*- coding: utf-8 -*-
r"""控制台编码降级：非 UTF-8 终端（Windows cp936 / GBK）下把 emoji 换成 ASCII。

## 为什么需要（2026-11-29）

Windows 控制台默认 cp936，`print('✅')` 会直接抛
`UnicodeEncodeError: 'gbk' codec can't encode character '\u2705'`。
症状比错误本身更麻烦：**只有带 emoji 的那一行崩**，前面的检查结果会被 traceback 盖住；
而 `verify_all.py` 又是「跑一串子进程」的入口 —— 子脚本一崩，它只会报这一项红。

`tools/serve.py` 早先单独做过一版降级；这一次实测发现
`tools/metric_provenance.py`、`tools/apply_edit_plan.py`、`tools/verify_all.py`
都没做：干净 clone、cp936 下 `pytest -q` 是 **4 failed / 412 passed / 7 skipped**
（`test_edit_plan` 3 条 + `test_metric_archive` 1 条，全是 `UnicodeEncodeError`），
`verify_all.py` 自己也会在第 388 行崩。⇒ 把同一份逻辑抽到这里，三处共用。

## 用法

    import _console
    _console.install_ascii_fallback()      # 只包一层 stdout，不改任何检查逻辑

UTF-8 终端原样输出 emoji；其它编码下 `✅ → [OK]`、`❌ → [X]`、`⚠️ → [!]`、
`⏭ → [skip]`、`📦 → [box]`。中文不受影响（cp936 本来就能编码）。
"""
import sys

# 只列仓库里实际会打印的符号。**不把任意字符都映射掉**：中文必须原样保留。
FALLBACK = {
    '\u2705': '[OK]',            # ✅
    '\u274c': '[X]',             # ❌
    '\u26a0\ufe0f': '[!]',       # ⚠️
    '\u26a0': '[!]',             # ⚠
    '\U0001f4e6': '[box]',       # 📦
    '\U0001f389': '[done]',      # 🎉
    '\U0001f512': '[lock]',      # 🔒
    '\u23ed\ufe0f': '[skip]',    # ⏭️
    '\u23ed': '[skip]',          # ⏭
    '\u23f3': '[...]',           # ⏳
    '\u2753': '[?]',             # ❓
    '\u2b50': '[*]',             # ⭐
    '\U0001f4dd': '[note]',      # 📝
    '\U0001f50d': '[find]',      # 🔍
    '\u21d2': '=>',              # ⇒（GBK 里没有，l8_structure_audit.py 就栽在它上面）
    '\u21d4': '<=>',             # ⇔
    '\u2260': '!=',              # ≠
    '\u2248': '~=',              # ≈
}


def stdout_unicode_ok(stream=None):
    """stdout 能否安全输出 emoji。只看编码名，不做试写（试写会在控制台吐半个字符）。"""
    enc = (getattr(stream or sys.stdout, 'encoding', None) or '').lower()
    return enc.replace('-', '').replace('_', '') in ('utf8', 'cp65001')


def ascii_safe(text, encoding=None):
    """把 emoji 换成 ASCII 标记；仍编不出的字符用 `?` 兜底。中文不动。"""
    if stdout_unicode_ok():
        return text
    for k, v in FALLBACK.items():
        text = text.replace(k, v)
    enc = encoding or getattr(sys.stdout, 'encoding', None) or 'ascii'
    try:
        return text.encode(enc, 'replace').decode(enc)
    except LookupError:
        return text.encode('ascii', 'replace').decode('ascii')


def install_ascii_fallback(stream=None):
    """给 sys.stdout 装一层「emoji 降级」代理；幂等，返回包装后的流。

    为什么包流而不是包 `print`：调用点太多，逐个改 `print` 既容易漏、
    也会把检查逻辑和编码问题搅在一起。包一层后，**任何**写向 stdout 的文字
    （包括子进程输出被转载的那部分）都过同一张映射表。
    """
    out = stream or sys.stdout
    if getattr(out, '_ascii_fallback', False) or stdout_unicode_ok(out):
        return out

    class _AsciiFallback:
        _ascii_fallback = True

        def __init__(self, s):
            self._s = s
            self._enc = getattr(s, 'encoding', None) or 'ascii'

        def write(self, text):
            return self._s.write(ascii_safe(text, self._enc))

        def writelines(self, lines):
            for ln in lines:
                self.write(ln)

        def __getattr__(self, name):          # flush / isatty / fileno …
            return getattr(self._s, name)

    sys.stdout = _AsciiFallback(out)
    return sys.stdout
