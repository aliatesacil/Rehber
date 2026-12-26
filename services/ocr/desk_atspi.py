#!/usr/bin/python3
"""AT-SPI yardımcısı: masa köprüsünün "bilgisayarı sesle kullan" özelliği için etkin pencereyi okur, adı verilen
düğmeye basar, odaktaki alana yazar.

Sistem Python'u ve python3-gi (gi.repository.Atspi) ister; köprünün ortamında (.tools/placement-python) gi yok, bu
yüzden köprü bunu alt süreç olarak çalıştırır (desk_control.AtspiHelper). Ekran okuyucuların (Orca) kullandığı
erişilebilirlik ağacıdır: koordinata tıklamaz, Wayland'da da çalışır. Uygulamalar ağacı ancak masaüstünün
erişilebilirlik desteği açıkken verir (KDE: Sistem Ayarları > Erişilebilirlik > Ekran okuyucu); kapalıysa
`status` bunu söyler, bu betik ayarı kendisi değiştirmez.

Komutlar (çıktı: tek satır JSON):
  status                  erişilebilirlik açık mı, kaç uygulama ağacını veriyor
  focus                   etkin pencere ve odaktaki öğe (rol, ad, düzenlenebilir mi, parola mı)
  find AD                 etkin pencerede adı AD'ye benzeyen tıklanabilir öğeler (yol, rol, ad)
  elements                etkin pencerenin görünen tıklanabilir ve yazılabilir öğeleri, sırayla numaralı (görev
                          planlayıcısı için kısa liste: numara, yol, rol, ad, durum; parola alanının değeri yok)
  press YOL AD [UYG]      yoldaki öğenin adı hâlâ AD ise (ve etkin uygulama hâlâ UYG ise) varsayılan eylemini yap
  fill YOL AD METİN [UYG] yoldaki yazı alanının adı hâlâ AD ise içeriğini METİN yap (parola, uçbirim, düzenlenemez
                          alan olmaz); görevin "Ad alanına Ali Yılmaz yaz" adımı
  type METİN [UYG [ALAN]] odaktaki düzenlenebilir alana imlecin yerine yaz (parola ve uçbirim alanına yazmaz);
                          UYG/ALAN verilirse odak hâlâ o uygulamanın o alanı değilse yazmaz (kullanıcı onaydan
                          sonra başka pencereye geçtiyse)
  read                    odaktaki alanın metni (parola alanını okumaz)
"""
import difflib
import json
import sys

MAX_NODES = 4000
MAX_DEPTH = 40
MAX_ELEMENTS = 60
NAME_MAX = 120          # names listed (find, elements) and names checked (press, fill) are cut at the same length
VALUE_MAX_CHARS = 80
_TR_FOLD = str.maketrans('çğıöşüâîûÇĞİIÖŞÜÂÎÛ', 'cgiosuaiucgiiosuaiu')
CLICKABLE = {'push button', 'toggle button', 'check box', 'radio button', 'menu item', 'check menu item',
             'radio menu item', 'link', 'page tab', 'combo box', 'list item', 'tree item', 'button', 'menu',
             'spin button', 'switch'}


def fold(text):
    return ' '.join((text or '').translate(_TR_FOLD).lower().split())


def out(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + '\n')
    return 0


def _atspi():
    import gi
    gi.require_version('Atspi', '2.0')
    from gi.repository import Atspi
    try:
        Atspi.set_timeout(800, 6000)   # a hung application must not hang the bridge
    except Exception:   # noqa: BLE001
        pass
    return Atspi


def _enabled():
    try:
        from gi.repository import Gio
        proxy = Gio.DBusProxy.new_for_bus_sync(Gio.BusType.SESSION, 0, None, 'org.a11y.Bus', '/org/a11y/bus',
                                               'org.a11y.Status', None)
        en, sr = proxy.get_cached_property('IsEnabled'), proxy.get_cached_property('ScreenReaderEnabled')
        return bool(en and en.unpack()) or bool(sr and sr.unpack())
    except Exception:   # noqa: BLE001
        return None


def _states(Atspi, acc):
    try:
        ss = acc.get_state_set()
    except Exception:   # noqa: BLE001
        return set()
    names = set()
    for key in ('ACTIVE', 'FOCUSED', 'EDITABLE', 'SHOWING', 'VISIBLE', 'ENABLED', 'SENSITIVE', 'IS_DEFAULT', 'CHECKED',
                'REQUIRED'):
        st = getattr(Atspi.StateType, key, None)
        if st is not None and ss.contains(st):
            names.add(key.lower())
    return names


def _role(acc):
    try:
        return acc.get_role_name() or ''
    except Exception:   # noqa: BLE001
        return ''


def _name(acc):
    try:
        return acc.get_name() or ''
    except Exception:   # noqa: BLE001
        return ''


def _label(Atspi, acc):
    """Öğenin adı; adsız yazı alanında ona bağlı etiket (LABELLED_BY) ya da açıklama."""
    name = _name(acc)
    if name:
        return name
    try:
        for rel in acc.get_relation_set() or []:
            if rel.get_relation_type() == Atspi.RelationType.LABELLED_BY and rel.get_n_targets():
                got = _name(rel.get_target(0))
                if got:
                    return got
    except Exception:   # noqa: BLE001
        pass
    try:
        return acc.get_description() or ''
    except Exception:   # noqa: BLE001
        return ''


def _text(Atspi, acc, limit):
    """Alanın metni (en çok limit karakter). acc.get_text(0, n) DEĞİL: o, Accessible'ın eski tek argümanlı get_text'i
    ve TypeError verir (16 Ara 2026, GTK3: "Yazdığımı oku" bu yüzden hep "Alan boş" diyordu)."""
    n = acc.get_character_count()
    return (Atspi.Text.get_text(acc, 0, min(int(n), limit)) or '') if n else ''


def _same_name(Atspi, acc, name):
    """Öğenin adı hâlâ onaylanan ad mı (listelenen ad NAME_MAX'ta kesildi; burada da aynı yerden kesilir)."""
    return fold(_label(Atspi, acc)[:NAME_MAX]) == fold((name or '')[:NAME_MAX])


def _children(acc):
    try:
        n = acc.get_child_count()
    except Exception:   # noqa: BLE001
        return
    for i in range(min(n, 500)):
        try:
            child = acc.get_child_at_index(i)
        except Exception:   # noqa: BLE001
            child = None
        if child is not None:
            yield i, child


def active_window(Atspi):
    """(application name, window accessible) of the window that has the keyboard, or (None, None)."""
    desktop = Atspi.get_desktop(0)
    for _, app in _children(desktop):
        for _, win in _children(app):
            if 'active' in _states(Atspi, win):
                return _name(app), win
    return None, None


def walk(Atspi, root):
    """Depth-first (path, accessible, depth), at most MAX_NODES."""
    stack, seen = [((), root, 0)], 0
    while stack and seen < MAX_NODES:
        path, acc, depth = stack.pop()
        seen += 1
        yield path, acc, depth
        if depth < MAX_DEPTH:
            kids = list(_children(acc))
            for i, child in reversed(kids):
                stack.append((path + (i,), child, depth + 1))


def describe(Atspi, acc):
    role, st = _role(acc), _states(Atspi, acc)
    try:
        ifaces = set(acc.get_interfaces() or [])
    except Exception:   # noqa: BLE001
        ifaces = set()
    return {'role': role, 'name': _name(acc)[:200], 'editable': 'editable' in st or 'EditableText' in ifaces,
            'password': role == 'password text', 'terminal': role == 'terminal', 'focused': 'focused' in st}


def focused(Atspi, win):
    for path, acc, _ in walk(Atspi, win):
        if 'focused' in _states(Atspi, acc):
            return path, acc
    return None, None


def cmd_status(Atspi):
    desktop = Atspi.get_desktop(0)
    apps = [a for _, a in _children(desktop)]
    with_tree = sum(1 for a in apps if any(True for _ in _children(a)))
    return out({'ok': True, 'enabled': _enabled(), 'apps': len(apps), 'apps_with_windows': with_tree})


def cmd_focus(Atspi):
    app, win = active_window(Atspi)
    if win is None:
        return out({'ok': False, 'error': 'no_active_window', 'enabled': _enabled()})
    _, acc = focused(Atspi, win)
    return out({'ok': True, 'app': app, 'window': _name(win)[:200],
                'focus': describe(Atspi, acc) if acc is not None else None})


def cmd_find(Atspi, name):
    app, win = active_window(Atspi)
    if win is None:
        return out({'ok': False, 'error': 'no_active_window', 'enabled': _enabled()})
    want, found = fold(name), []
    for path, acc, _ in walk(Atspi, win):
        role = _role(acc)
        if role not in CLICKABLE:
            continue
        st = _states(Atspi, acc)
        if 'showing' not in st:
            continue
        got = fold(_name(acc))
        if not got:
            continue
        score = 1.0 if got == want else difflib.SequenceMatcher(None, got, want).ratio()
        if got.startswith(want) or want in got.split():
            score = max(score, 0.9)
        if score >= 0.8:
            found.append({'path': list(path), 'role': role, 'name': _name(acc)[:NAME_MAX], 'score': round(score, 3),
                          'enabled': 'enabled' in st or 'sensitive' in st})
    found.sort(key=lambda f: (-f['score'], len(f['path'])))
    return out({'ok': True, 'app': app, 'window': _name(win)[:200], 'matches': found[:8]})


def cmd_elements(Atspi):
    """Görev planlayıcısının göreceği liste: görünen düğme/bağlantı/kutu ve yazı alanları, ağaç sırasıyla."""
    app, win = active_window(Atspi)
    if win is None:
        return out({'ok': False, 'error': 'no_active_window', 'enabled': _enabled()})
    items, more = [], False
    for path, acc, _ in walk(Atspi, win):
        role = _role(acc)
        st = _states(Atspi, acc)
        editable = 'editable' in st or role in ('password text', 'terminal')
        if (role not in CLICKABLE and not editable) or 'showing' not in st:
            continue
        name = _label(Atspi, acc)[:NAME_MAX]
        if not name and not editable:
            continue   # an unnamed icon button: nothing to say to the person, nothing to choose
        if len(items) >= MAX_ELEMENTS:
            more = True
            break
        item = {'i': len(items), 'path': list(path), 'role': role, 'name': name,
                'enabled': 'enabled' in st or 'sensitive' in st}
        if editable:
            item['editable'] = True
        if role == 'password text':
            item['password'] = True          # its value is never read; only whether the person has typed in it
            try:
                item['filled'] = acc.get_character_count() > 0
            except Exception:   # noqa: BLE001
                pass
        elif role == 'terminal':
            item['terminal'] = True
        elif editable:
            try:
                item['value'] = _text(Atspi, acc, VALUE_MAX_CHARS)
            except Exception:   # noqa: BLE001
                item['value'] = ''
        for key in ('focused', 'checked', 'required'):
            if key in st:
                item[key] = True
        if 'is_default' in st:
            item['default'] = True
        items.append(item)
    return out({'ok': True, 'app': app, 'window': _name(win)[:200], 'enabled': _enabled(), 'elements': items,
                'more': more})


def _at(win, path):
    acc = win
    for i in path:
        try:
            acc = acc.get_child_at_index(int(i))
        except Exception:   # noqa: BLE001
            return None
        if acc is None:
            return None
    return acc


def _parse_path(path_text):
    try:
        return [int(p) for p in path_text.split('/') if p != '']
    except ValueError:
        return None


def cmd_press(Atspi, path_text, name, want_app=None):
    app, win = active_window(Atspi)
    if win is None:
        return out({'ok': False, 'error': 'no_active_window'})
    if want_app is not None and fold(want_app) != fold(app):
        return out({'ok': False, 'error': 'moved'})   # another program is in front now
    path = _parse_path(path_text)
    if path is None:
        return out({'ok': False, 'error': 'bad_path'})
    acc = _at(win, path)
    if acc is None or not _same_name(Atspi, acc, name):
        return out({'ok': False, 'error': 'moved'})   # the window changed since the user confirmed: do nothing
    try:
        n = acc.get_n_actions()
    except Exception:   # noqa: BLE001
        n = 0
    if not n:
        return out({'ok': False, 'error': 'no_action'})
    names = []
    for i in range(n):
        try:
            names.append((acc.get_action_name(i) or '').lower())
        except Exception:   # noqa: BLE001
            names.append('')
    pick = next((i for i, a in enumerate(names) if a in ('click', 'press', 'activate', 'jump', 'toggle', 'select')), 0)
    try:
        done = acc.do_action(pick)
    except Exception as e:   # noqa: BLE001
        return out({'ok': False, 'error': f'action_failed: {type(e).__name__}'})
    return out({'ok': bool(done), 'action': names[pick] if pick < len(names) else '', 'app': app})


def cmd_type(Atspi, text, want_app=None, want_field=None):
    app, win = active_window(Atspi)
    if win is None:
        return out({'ok': False, 'error': 'no_active_window'})
    _, acc = focused(Atspi, win)
    if acc is None:
        return out({'ok': False, 'error': 'no_focus'})
    info = describe(Atspi, acc)
    if info['password']:
        return out({'ok': False, 'error': 'password'})
    if info['terminal']:
        return out({'ok': False, 'error': 'terminal'})
    if not info['editable']:
        return out({'ok': False, 'error': 'not_editable', 'focus': info})
    if (want_app is not None and fold(want_app) != fold(app)) or \
            (want_field is not None and fold(want_field) != fold(info['name'])):
        return out({'ok': False, 'error': 'moved'})   # the focus moved after the user said "evet": nothing typed
    try:
        pos = acc.get_caret_offset()
    except Exception:   # noqa: BLE001
        pos = -1
    if pos is None or pos < 0:
        try:
            pos = acc.get_character_count()
        except Exception:   # noqa: BLE001
            pos = 0
    try:
        # length is in BYTES (16 Dec 2026, GTK3: len(text) cut 'çağrı ışık' to 'çağrı ı')
        done = acc.insert_text(pos, text, len(text.encode('utf-8')))
    except Exception as e:   # noqa: BLE001
        return out({'ok': False, 'error': f'insert_failed: {type(e).__name__}'})
    return out({'ok': bool(done), 'app': app, 'focus': info})


def cmd_fill(Atspi, path_text, name, text, want_app=None):
    """Yoldaki yazı alanının içeriğini METİN yap: önce odak, sonra set_text_contents (olmazsa sil + ekle)."""
    app, win = active_window(Atspi)
    if win is None:
        return out({'ok': False, 'error': 'no_active_window'})
    if want_app is not None and fold(want_app) != fold(app):
        return out({'ok': False, 'error': 'moved'})
    path = _parse_path(path_text)
    if path is None:
        return out({'ok': False, 'error': 'bad_path'})
    acc = _at(win, path)
    if acc is None or not _same_name(Atspi, acc, name):
        return out({'ok': False, 'error': 'moved'})
    info = describe(Atspi, acc)
    if info['password']:
        return out({'ok': False, 'error': 'password'})
    if info['terminal']:
        return out({'ok': False, 'error': 'terminal'})
    if not info['editable']:
        return out({'ok': False, 'error': 'not_editable'})
    try:
        acc.grab_focus()
    except Exception:   # noqa: BLE001  (some toolkits refuse; the text still goes in)
        pass
    try:
        done = bool(acc.set_text_contents(text))
    except Exception:   # noqa: BLE001
        done = False
    if not done:
        try:
            n = acc.get_character_count()
            if n:
                acc.delete_text(0, n)
            # length is in BYTES (see cmd_type)
            done = bool(acc.insert_text(0, text, len(text.encode('utf-8'))))
        except Exception as e:   # noqa: BLE001
            return out({'ok': False, 'error': f'insert_failed: {type(e).__name__}'})
    try:
        got = _text(Atspi, acc, 4000)
    except Exception:   # noqa: BLE001
        got = None
    return out({'ok': done, 'app': app, 'same': got == text if got is not None else None})


def cmd_read(Atspi):
    app, win = active_window(Atspi)
    if win is None:
        return out({'ok': False, 'error': 'no_active_window'})
    _, acc = focused(Atspi, win)
    if acc is None:
        return out({'ok': False, 'error': 'no_focus'})
    info = describe(Atspi, acc)
    if info['password']:
        return out({'ok': False, 'error': 'password'})
    try:
        text = _text(Atspi, acc, 2000)
    except Exception:   # noqa: BLE001
        text = ''
    return out({'ok': True, 'app': app, 'window': _name(win)[:200], 'focus': info, 'text': text})


def main(argv):
    if not argv:
        return out({'ok': False, 'error': 'usage'})
    try:
        Atspi = _atspi()
    except (ImportError, ValueError) as e:
        return out({'ok': False, 'error': f'no_atspi: {e}'})
    cmd, args = argv[0], argv[1:]
    if cmd == 'status':
        return cmd_status(Atspi)
    if cmd == 'focus':
        return cmd_focus(Atspi)
    if cmd == 'find' and len(args) == 1:
        return cmd_find(Atspi, args[0])
    if cmd == 'elements' and not args:
        return cmd_elements(Atspi)
    if cmd == 'press' and len(args) in (2, 3):
        return cmd_press(Atspi, *args)
    if cmd == 'fill' and len(args) in (3, 4):
        return cmd_fill(Atspi, *args)
    if cmd == 'type' and 1 <= len(args) <= 3:
        return cmd_type(Atspi, *args)
    if cmd == 'read':
        return cmd_read(Atspi)
    return out({'ok': False, 'error': 'usage'})


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
