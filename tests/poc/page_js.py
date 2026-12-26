"""The desk page's JavaScript without a browser: the system's JavaScriptCore (WebKitGTK) through ctypes.

Page logic that only computes (resampling, voice activity, the WAV) runs here on a made-up clock: ten seconds of
microphone take milliseconds. Anything that needs a real page (sound, focus, dialogs) is in bridge_page_browser_test.py.
"""
import ctypes
import json

_NAMES = ('libjavascriptcoregtk-4.1.so.0', 'libjavascriptcoregtk-6.0.so.1', 'libjavascriptcoregtk-4.0.so.18')


def _open():
    for name in _NAMES:
        try:
            lib = ctypes.CDLL(name)
            break
        except OSError:
            continue
    else:
        return None
    ptr = ctypes.c_void_p
    for function, result, arguments in (
            ('JSGlobalContextCreate', ptr, [ptr]), ('JSGlobalContextRelease', None, [ptr]),
            ('JSStringCreateWithUTF8CString', ptr, [ctypes.c_char_p]), ('JSStringRelease', None, [ptr]),
            ('JSEvaluateScript', ptr, [ptr, ptr, ptr, ptr, ctypes.c_int, ptr]),
            ('JSCheckScriptSyntax', ctypes.c_bool, [ptr, ptr, ptr, ctypes.c_int, ptr]),
            ('JSValueToStringCopy', ptr, [ptr, ptr, ptr]),
            ('JSStringGetMaximumUTF8CStringSize', ctypes.c_size_t, [ptr]),
            ('JSStringGetUTF8CString', ctypes.c_size_t, [ptr, ctypes.c_char_p, ctypes.c_size_t])):
        getattr(lib, function).restype, getattr(lib, function).argtypes = result, arguments
    return lib


LIB = _open()


class JsError(AssertionError):
    pass


class PageJs:
    """One JavaScript world. run(code): statements; get(expression): its value through JSON."""
    def __init__(self):
        self._context = LIB.JSGlobalContextCreate(None)

    def close(self):
        if self._context:
            LIB.JSGlobalContextRelease(self._context)
            self._context = None

    def _text(self, value):
        copy = LIB.JSValueToStringCopy(self._context, value, None)
        size = LIB.JSStringGetMaximumUTF8CStringSize(copy)
        buffer = ctypes.create_string_buffer(size)
        LIB.JSStringGetUTF8CString(copy, buffer, size)
        LIB.JSStringRelease(copy)
        return buffer.value.decode('utf-8')

    def _call(self, function, code, *before_error):
        source, error = LIB.JSStringCreateWithUTF8CString(code.encode('utf-8')), ctypes.c_void_p()
        try:
            value = function(self._context, source, *before_error, 0, ctypes.byref(error))
        finally:
            LIB.JSStringRelease(source)
        if error.value:
            raise JsError(self._text(error))
        return value

    def check_syntax(self, code):
        self._call(LIB.JSCheckScriptSyntax, code, None)

    def run(self, code):
        """Promise callbacks have run when this returns."""
        return self._text(self._call(LIB.JSEvaluateScript, code, None, None))

    def get(self, expression):
        return json.loads(self.run(f'JSON.stringify({expression})'))
