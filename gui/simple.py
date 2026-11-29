# The simple window of a single-game edition of the app (ONLY_GAME, porter/paths.py locked_game): choose the game's folder, the keys and the phone, then one button. Everything else
# is decided here: the tools are downloaded with one question, the phone is found by itself, the Vulkan driver is chosen by its GPU (--vulkan-driver auto), the game's text is
# in Spanish unless another language is picked. Spanish is the default language of the window too (a switch in the corner gives English). The full window (gui/app.py Window)
# is one click away under "Advanced".
import json, os, re, sys, time
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPalette
from PySide6.QtWidgets import (QApplication, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QLayout, QSizePolicy, QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QVBoxLayout,
                               QWidget)

from porter import config
from porter.paths import locked_game, user_dir
from gui.runner import Porter, call_json

TEXT = {
    'es': dict(
        title='Victory Road en tu móvil Android',
        intro='Elige la carpeta de tu juego y tus claves, conecta el móvil y pulsa el botón. El resto lo hace la aplicación.',
        s1='1. El juego', s2='2. Tus claves', s3='3. Tu móvil', choose='Elegir…', refresh='Buscar de nuevo',
        game_hint='Carpeta con el juego (.nsp, .xci…) y su actualización 7.1.0. También puedes arrastrarla aquí.',
        keys_hint='El archivo prod.keys de tu propia Switch.', keys_found='Encontradas automáticamente.',
        phone_hint='Conecta el móvil por cable. En Ajustes > Opciones de desarrollador activa «Depuración USB» y acepta el aviso que sale en el móvil.',
        no_phone='No veo ningún móvil. Conéctalo por cable y acepta la depuración USB.', unauthorized='El móvil pide permiso: acéptalo en su pantalla.',
        phone_ok='Móvil listo.', no_adb='Falta descargar las herramientas (se hace al empezar).',
        game_language='Idioma del juego', install='Instalar en mi móvil', cancel='Cancelar', details='Ver detalles', hide_details='Ocultar detalles', advanced='Avanzado…',
        pick_game='Carpeta del juego', pick_keys='prod.keys', none='(ninguna)',
        ok_base='Juego: {name}', ok_update='Actualización: {file}', no_update='Falta la actualización {ver}: pon su archivo en la misma carpeta (sin ella no funcionan los 60 fps).',
        other_game='Esta carpeta es de otro juego. Esta edición solo funciona con INAZUMA ELEVEN: Victory Road.', bad_folder='No encuentro un juego en esa carpeta: {why}',
        tools_title='Herramientas necesarias',
        tools_ask='Para preparar el juego hacen falta unas herramientas de Google que esta aplicación descarga una sola vez:\n\n{rows}\n\nSe bajan directamente de Google, con sus propias licencias '
                  '(los enlaces están arriba): al continuar las aceptas. Ocupan unos {size} y se guardan en tu carpeta de usuario.',
        tools_yes='Descargar', tools_no='Ahora no', tools_fail='No se pudieron descargar las herramientas. Comprueba la conexión a internet y vuelve a intentarlo.',
        need_game='Elige primero la carpeta del juego.', need_keys='Elige tu archivo prod.keys.', need_phone='Conecta el móvil por cable y activa la depuración USB.',
        first_time='La primera vez tarda entre 15 y 40 minutos y necesita unos 35 GB libres en el disco de la carpeta del juego. No cierres la aplicación ni desconectes el móvil.',
        working='Trabajando…', done='¡Listo! Abre «{name}» en tu móvil.', failed='Algo ha fallado.', failed_hint='Pulsa «Ver detalles» para ver el motivo; si pides ayuda, copia las últimas líneas.',
        cancelled='Cancelado.', downloading='Descargando herramientas…', elapsed='Tiempo: {t}',
        stages=[('nx_extract', 'Preparando la herramienta de lectura'), ('extract', 'Leyendo los archivos del juego'), ('rewrite', 'Adaptando el código del juego'),
                ('shader split', 'Buscando los shaders (gráficos). Es lo más lento'), ('Vulkan shaders', 'Traduciendo los shaders'), ('host', 'Compilando el motor para Android'),
                ('APK', 'Creando la aplicación'), ('data pack', 'Preparando los datos del juego'), ('install', 'Instalando en el móvil (copiando el juego)')]),
    'en': dict(
        title='Victory Road on your Android phone',
        intro='Choose your game folder and your keys, connect the phone and press the button. The app does the rest.',
        s1='1. The game', s2='2. Your keys', s3='3. Your phone', choose='Choose…', refresh='Look again',
        game_hint='The folder with the game (.nsp, .xci…) and its 7.1.0 update. You can also drag it here.',
        keys_hint="The prod.keys file of your own Switch.", keys_found='Found automatically.',
        phone_hint='Connect the phone by cable. In Settings > Developer options turn on "USB debugging" and accept the prompt on the phone.',
        no_phone='No phone found. Connect it by cable and accept USB debugging.', unauthorized='The phone asks for permission: accept it on its screen.',
        phone_ok='Phone ready.', no_adb='The tools still have to be downloaded (it happens at start).',
        game_language='Game language', install='Install on my phone', cancel='Cancel', details='Show details', hide_details='Hide details', advanced='Advanced…',
        pick_game='Game folder', pick_keys='prod.keys', none='(none)',
        ok_base='Game: {name}', ok_update='Update: {file}', no_update='The {ver} update is missing: put its file in the same folder (60 fps needs it).',
        other_game='That folder is another game. This edition only works with INAZUMA ELEVEN: Victory Road.', bad_folder='No game found in that folder: {why}',
        tools_title='Tools needed',
        tools_ask='Some tools from Google are needed to prepare the game; this app downloads them once:\n\n{rows}\n\nThey come straight from Google under their own licenses '
                  '(links above): continuing means you accept them. About {size}, kept in your user folder.',
        tools_yes='Download', tools_no='Not now', tools_fail='The tools could not be downloaded. Check your internet connection and try again.',
        need_game='Choose the game folder first.', need_keys='Choose your prod.keys file.', need_phone='Connect the phone by cable and turn on USB debugging.',
        first_time='The first time it takes 15 to 40 minutes and needs about 35 GB free on the game folder\'s disk. Do not close the app or unplug the phone.',
        working='Working…', done='Done! Open "{name}" on your phone.', failed='Something failed.', failed_hint='Press "Show details" to see why; if you ask for help, copy the last lines.',
        cancelled='Cancelled.', downloading='Downloading tools…', elapsed='Time: {t}',
        stages=[('nx_extract', 'Preparing the reading tool'), ('extract', 'Reading the game files'), ('rewrite', 'Adapting the game code'),
                ('shader split', 'Finding the shaders (graphics). The slowest step'), ('Vulkan shaders', 'Translating the shaders'), ('host', 'Building the engine for Android'),
                ('APK', 'Creating the app'), ('data pack', 'Preparing the game data'), ('install', 'Installing on the phone (copying the game)')]),
}
GAME_LANGUAGES = [('es', 'Español'), ('en-US', 'English'), ('fr', 'Français'), ('de', 'Deutsch'), ('it', 'Italiano'), ('pt-BR', 'Português (Brasil)'), ('ja', '日本語'),
                  ('zh-Hans', '简体中文'), ('zh-Hant', '繁體中文')]


# ---- the look: dark, flat, one accent ----
BG, CARD, EDGE, FG, MUTED, ACCENT, OK, WARN, BAD = '#0e1117', '#161b24', '#252c3a', '#e8ecf4', '#8d97ab', '#4c8dff', '#4ade80', '#fbbf24', '#f87171'
STYLE = f"""
QMainWindow, QWidget#root {{ background: {BG}; }}
QWidget {{ color: {FG}; font-size: 14px; }}
QLabel {{ background: transparent; }}
QLabel#h1 {{ font-size: 26px; font-weight: 700; letter-spacing: 0.3px; }}
QLabel#hint {{ color: {MUTED}; }}
QLabel#cardTitle {{ font-size: 15px; font-weight: 700; color: {ACCENT}; }}
QLabel#path {{ color: {FG}; }}
QFrame#card {{ background: {CARD}; border: 1px solid {EDGE}; border-radius: 14px; }}
QFrame#card QLabel {{ background: transparent; }}
QPushButton {{ background: #202735; border: 1px solid {EDGE}; border-radius: 9px; padding: 7px 16px; }}
QPushButton:hover {{ background: #28324a; border-color: #34405a; }}
QPushButton:disabled {{ color: #5b6478; background: #181d28; }}
QPushButton#primary {{ background: {ACCENT}; border: none; color: white; font-size: 17px; font-weight: 700; padding: 15px; border-radius: 12px; }}
QPushButton#primary:hover {{ background: #6aa0ff; }}
QPushButton#primary:disabled {{ background: #232b3d; color: #5b6478; }}
QPushButton#ghost {{ background: transparent; border: none; color: {MUTED}; padding: 6px 8px; }}
QPushButton#ghost:hover {{ color: {FG}; }}
QComboBox {{ background: #202735; border: 1px solid {EDGE}; border-radius: 9px; padding: 7px 12px; }}
QComboBox:hover {{ border-color: #34405a; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox QAbstractItemView {{ background: {CARD}; border: 1px solid {EDGE}; selection-background-color: {ACCENT}; outline: none; }}
QProgressBar {{ background: #202735; border: none; border-radius: 5px; height: 10px; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 5px; }}
QPlainTextEdit {{ background: #0a0d13; border: 1px solid {EDGE}; border-radius: 10px; color: #b8c0d0; font-family: monospace; font-size: 12px; padding: 6px; }}
QMessageBox {{ background: {CARD}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: #2c3446; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
"""


def apply_theme(app):
    pal = QPalette()
    for role, col in ((QPalette.Window, BG), (QPalette.WindowText, FG), (QPalette.Base, CARD), (QPalette.AlternateBase, '#1b212c'), (QPalette.Text, FG), (QPalette.Button, '#202735'),
                      (QPalette.ButtonText, FG), (QPalette.ToolTipBase, CARD), (QPalette.ToolTipText, FG), (QPalette.Highlight, ACCENT), (QPalette.HighlightedText, '#ffffff'),
                      (QPalette.PlaceholderText, MUTED), (QPalette.Link, ACCENT)):
        pal.setColor(role, QColor(col))
    pal.setColor(QPalette.Disabled, QPalette.Text, QColor('#5b6478')); pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor('#5b6478'))
    app.setPalette(pal); app.setStyleSheet(STYLE)


def prefs_path(): return user_dir() / 'ievcr.json'


def load_prefs():
    try: return json.loads(prefs_path().read_text(encoding='utf-8'))
    except (OSError, ValueError): return {}


def save_prefs(p):
    try: prefs_path().write_text(json.dumps(p, indent=2), encoding='utf-8')
    except OSError: pass


def find_keys():
    """A prod.keys the player's emulator or Switch tools already keep: the configured one first"""
    home, appdata = Path.home(), Path(os.environ.get('APPDATA') or Path.home() / 'AppData/Roaming')
    names = ('eden', 'yuzu', 'suyu', 'sudachi', 'citron')
    cands = [config.load().get('keys'), home / '.switch/prod.keys']
    cands += [home / '.local/share' / n / 'keys/prod.keys' for n in names] + [appdata / n / 'keys/prod.keys' for n in names]
    cands += [home / '.config/Ryujinx/system/prod.keys', appdata / 'Ryujinx/system/prod.keys', home / 'Library/Application Support/Ryujinx/system/prod.keys']
    for c in cands:
        if c and Path(c).is_file(): return str(c)
    return ''


def short(name, n=54):   # a long file name in the middle, not at the end: the version stays visible
    return name if len(name) <= n else name[:n // 2 - 1] + '…' + name[-(n // 2):]


def size(n):
    return f'{n / 2**30:.1f} GB' if n >= 2**30 else f'{n / 2**20:.0f} MB'


def hms(s):
    s = int(s); return f'{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}' if s >= 3600 else f'{s // 60}:{s % 60:02d}'


class SimpleWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.prefs = load_prefs(); self.lang = self.prefs.get('lang', 'es') if self.prefs.get('lang') in TEXT else 'es'
        self.keys_auto = False; self.info = None; self.devices = []; self.busy = False; self.adv = None
        self.porter = Porter(self); self.porter.event.connect(self.on_event); self.porter.finished.connect(self.on_finished)
        self.step = None; self.frac = 0.0; self.stage_k = (0, 1); self.t0 = 0; self.errors = []; self.result = None; self.cancelled = False
        self.setAcceptDrops(True); self.resize(760, 820)
        root = QWidget(); root.setObjectName('root'); self.setCentralWidget(root); v = QVBoxLayout(root); v.setContentsMargins(30, 24, 30, 22); v.setSpacing(14)
        top = QHBoxLayout(); self.h1 = QLabel(); self.h1.setObjectName('h1')
        self.lang_btn = QPushButton(); self.lang_btn.setObjectName('ghost'); self.lang_btn.clicked.connect(self.switch_lang)
        top.addWidget(self.h1, 1); top.addWidget(self.lang_btn); v.addLayout(top)
        self.intro = QLabel(); self.intro.setObjectName('hint'); self.intro.setWordWrap(True); v.addWidget(self.intro)
        # 1: the game
        self.game_box, self.game_title, self.game_hint, self.game_edit, self.game_btn = self.card(v, self.pick_game)
        self.game_status = QLabel(); self.game_status.setWordWrap(True); self.game_status.setTextFormat(Qt.RichText); self.game_box.layout().addWidget(self.game_status)
        # 2: the keys
        self.keys_box, self.keys_title, self.keys_hint, self.keys_edit, self.keys_btn = self.card(v, self.pick_keys)
        # 3: the phone
        self.phone_box = QFrame(); self.phone_box.setObjectName('card'); pl = QVBoxLayout(self.phone_box); pl.setContentsMargins(18, 14, 18, 16); pl.setSpacing(8); pl.setSizeConstraint(QLayout.SetMinimumSize)
        self.phone_title = QLabel(); self.phone_title.setObjectName('cardTitle'); pl.addWidget(self.phone_title)
        self.phone_hint = QLabel(); self.phone_hint.setObjectName('hint'); self.phone_hint.setWordWrap(True); pl.addWidget(self.phone_hint)
        row = QHBoxLayout(); self.phone_combo = QComboBox(); self.phone_combo.setMinimumWidth(320); self.refresh_btn = QPushButton(); self.refresh_btn.clicked.connect(self.refresh_devices)
        row.addWidget(self.phone_combo, 1); row.addWidget(self.refresh_btn); pl.addLayout(row)
        self.phone_status = QLabel(); self.phone_status.setWordWrap(True); pl.addWidget(self.phone_status); v.addWidget(self.phone_box)
        # the game's language
        lr = QHBoxLayout(); self.lang_label = QLabel(); self.game_lang = QComboBox()
        for c, n in GAME_LANGUAGES: self.game_lang.addItem(n, c)
        self.game_lang.setCurrentIndex(max(0, self.game_lang.findData(self.prefs.get('game_lang', 'es'))))
        lr.addWidget(self.lang_label); lr.addWidget(self.game_lang); lr.addStretch(1); v.addLayout(lr)
        # go
        self.go_btn = QPushButton(); self.go_btn.setObjectName('primary'); self.go_btn.setMinimumHeight(56); self.go_btn.setCursor(Qt.PointingHandCursor)
        self.go_btn.clicked.connect(self.go); v.addWidget(self.go_btn)
        self.note = QLabel(); self.note.setObjectName('hint'); self.note.setWordWrap(True); v.addWidget(self.note)
        self.prog = QProgressBar(); self.prog.setRange(0, 1000); self.prog.setTextVisible(False); self.prog.setFixedHeight(10); self.prog.setVisible(False); v.addWidget(self.prog)
        self.status = QLabel(); self.status.setWordWrap(True); self.status.setTextFormat(Qt.RichText); v.addWidget(self.status)
        self.log = QPlainTextEdit(); self.log.setReadOnly(True); self.log.setVisible(False); self.log.setMaximumBlockCount(5000); self.log.setMaximumHeight(170); v.addWidget(self.log, 1)
        foot = QHBoxLayout(); self.det_btn = QPushButton(); self.det_btn.setObjectName('ghost'); self.det_btn.clicked.connect(self.toggle_log)
        self.cancel_btn = QPushButton(); self.cancel_btn.clicked.connect(self.cancel); self.cancel_btn.setVisible(False)
        self.adv_btn = QPushButton(); self.adv_btn.setObjectName('ghost'); self.adv_btn.clicked.connect(self.advanced)
        foot.addWidget(self.det_btn); foot.addWidget(self.cancel_btn); foot.addStretch(1); foot.addWidget(self.adv_btn); v.addLayout(foot); v.addStretch(1)
        self.tick = QTimer(self); self.tick.timeout.connect(self.on_tick); self.tick.start(1000)
        self.poll = QTimer(self); self.poll.timeout.connect(self.refresh_devices); self.poll.start(4000)
        self.show_path(self.game_edit, self.prefs.get('folder', ''))
        k = find_keys(); self.show_path(self.keys_edit, k); self.keys_auto = bool(k)
        self.retranslate(); self.check_game(); self.update_go()
        QTimer.singleShot(300, self.startup)

    def card(self, layout, pick):
        box = QFrame(); box.setObjectName('card'); bl = QVBoxLayout(box); bl.setContentsMargins(18, 14, 18, 16); bl.setSpacing(8); bl.setSizeConstraint(QLayout.SetMinimumSize)
        title = QLabel(); title.setObjectName('cardTitle'); hint = QLabel(); hint.setObjectName('hint'); hint.setWordWrap(True)
        row = QHBoxLayout(); edit = QLabel(); edit.setObjectName('path'); edit.setTextInteractionFlags(Qt.TextSelectableByMouse); edit.setWordWrap(True); btn = QPushButton(); btn.clicked.connect(pick)
        row.addWidget(edit, 1); row.addWidget(btn)
        for w in (title, hint): bl.addWidget(w)
        bl.addLayout(row); layout.addWidget(box)
        return box, title, hint, edit, btn

    def fit(self):
        """A word-wrapped label in a card is given the height of its wrapped text (a card's layout does not ask for it)"""
        w = max(200, self.width() - 60 - 36)
        for lb in self.findChildren(QLabel):
            if lb.wordWrap():
                lb.setMinimumHeight(0); lb.setMinimumHeight(max(0, lb.heightForWidth(w - (110 if lb.objectName() == "path" else 0))))

    def later_fit(self): QTimer.singleShot(0, self.fit)

    def resizeEvent(self, e): super().resizeEvent(e); self.fit()

    def showEvent(self, e): super().showEvent(e); self.later_fit()

    def t(self, k, **kw):
        s = TEXT[self.lang][k]
        return s.format(**kw) if kw else s

    def retranslate(self):
        t = self.t; self.setWindowTitle('IEVCR'); self.h1.setText(t('title')); self.intro.setText(t('intro')); self.lang_btn.setText('English' if self.lang == 'es' else 'Español')
        self.game_title.setText(t('s1')); self.game_hint.setText(t('game_hint')); self.game_btn.setText(t('choose'))
        self.keys_title.setText(t('s2')); self.keys_hint.setText(t('keys_hint') + (' ' + t('keys_found') if self.keys_auto else '')); self.keys_btn.setText(t('choose'))
        self.phone_title.setText(t('s3')); self.phone_hint.setText(t('phone_hint')); self.refresh_btn.setText(t('refresh')); self.lang_label.setText(t('game_language'))
        self.go_btn.setText(t('install')); self.cancel_btn.setText(t('cancel')); self.adv_btn.setText(t('advanced')); self.note.setText(t('first_time'))
        self.det_btn.setText(t('hide_details') if self.log.isVisible() else t('details'))
        self.show_path(self.game_edit, self.game_edit.property('p')); self.show_path(self.keys_edit, self.keys_edit.property('p'))
        self.refresh_phone_status(); self.show_game_status(); self.later_fit()

    def show_path(self, label, p): label.setProperty('p', p); label.setText(p or self.t('none'))

    def switch_lang(self):
        self.lang = 'en' if self.lang == 'es' else 'es'; self.prefs['lang'] = self.lang; save_prefs(self.prefs); self.retranslate()

    # ---- the files ----
    def setText_game(self, p): self.show_path(self.game_edit, p)

    def pick_game(self):
        p = QFileDialog.getExistingDirectory(self, self.t('pick_game'), self.game_edit.property('p') or str(Path.home()))
        if p: self.set_game(p)

    def pick_keys(self):
        p = QFileDialog.getOpenFileName(self, self.t('pick_keys'), self.keys_edit.property('p') or str(Path.home()), 'prod.keys (*.keys);;*')[0]
        if p: self.set_keys(p)

    def set_game(self, p):
        p = str(Path(p).parent if Path(p).is_file() else p); self.show_path(self.game_edit, p); self.prefs['folder'] = p; save_prefs(self.prefs); self.check_game()

    def set_keys(self, p):
        self.keys_auto = False; self.show_path(self.keys_edit, p); self.keys_hint.setText(self.t('keys_hint'))
        try: config.set_value('keys', p)
        except OSError: pass
        self.check_game(); self.update_go()

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()

    def dropEvent(self, e):
        for u in e.mimeData().urls():
            p = u.toLocalFile()
            if p.lower().endswith('.keys'): self.set_keys(p)
            elif p: self.set_game(p)

    def check_game(self):
        p = self.game_edit.property('p'); self.info = None
        if not p or not Path(p).is_dir(): self.show_game_status(); self.update_go(); return
        args = ['inspect', p, '--json'] + (['-k', self.keys_edit.property('p')] if self.keys_edit.property('p') else [])
        call_json(self, args, self.got_info, failed=lambda msg, code: self.got_info(None, code, msg))

    def got_info(self, info, code, err=''):
        self.info = info if isinstance(info, dict) else {'supported': False, 'reason': err or '?', 'error': True}; self.show_game_status(); self.update_go()

    def show_game_status(self):
        i = self.info
        if i is None: self.game_status.setText(''); return
        if i.get('supported'):
            ver = (i.get('registered') or {}).get(i.get('pack'), '') or '7.1.0'
            rows = [f'<span style="color:{OK}">✓ {self.t("ok_base", name=i.get("name", ""))}</span>']
            ups = i.get('updates') or []
            if ups and not i.get('derived'): rows.append(f'<span style="color:{OK}">✓ {self.t("ok_update", file=short(ups[-1]["file"]))}</span>')
            else: rows.append(f'<span style="color:{WARN}">⚠ {self.t("no_update", ver=ver)}</span>')
            self.game_status.setText('<br>'.join(rows))
        else:
            r = i.get('reason') or ''
            msg = self.t('other_game') if 'ports only' in r else self.t('bad_folder', why=r.splitlines()[0] if r else '')
            self.game_status.setText(f'<span style="color:{BAD}">✗ {msg}</span>')
        self.later_fit()

    # ---- the phone ----
    def refresh_devices(self):
        if self.busy: return
        call_json(self, ['devices', '--json'], self.got_devices, failed=lambda msg, code: self.got_devices(None, code))

    def got_devices(self, rows, code):
        if self.busy: return
        self.devices = rows if isinstance(rows, list) else None   # None: adb is not there yet
        cur = self.phone_combo.currentData(); self.phone_combo.clear()
        for r in self.devices or []:
            if r['state'] == 'device': self.phone_combo.addItem(r['info'] or r['serial'], r['serial'])
        i = self.phone_combo.findData(cur or config.load().get('device'))
        if i >= 0: self.phone_combo.setCurrentIndex(i)
        self.refresh_phone_status(); self.update_go()

    def refresh_phone_status(self):
        d = self.devices
        if d is None: s, c = self.t('no_adb'), MUTED
        elif self.phone_combo.count(): s, c = '✓ ' + self.t('phone_ok'), OK
        elif any(r['state'] == 'unauthorized' for r in d): s, c = '⚠ ' + self.t('unauthorized'), WARN
        else: s, c = self.t('no_phone'), MUTED
        self.phone_status.setText(s); self.phone_status.setStyleSheet(f'color:{c}'); self.later_fit()

    # ---- the tools ----
    def startup(self): self.ensure_tools(lambda: self.refresh_devices(), quiet=True)

    def ensure_tools(self, then, quiet=False):
        """The NDK and platform-tools, from Google, with one question that shows their licenses; then(): what comes next"""
        self.after_tools = then
        call_json(self, ['tools', '--json'], self.got_tools, failed=lambda msg, code: self.tools_done(0) if quiet else self.fail(msg))

    def got_tools(self, items, code):
        if not items: self.tools_done(0); return
        rows = '\n'.join(f'• {it["name"]} {it["version"]} ({size(it["size"])}): {it["license"]}' for it in items)
        box = QMessageBox(QMessageBox.Question, self.t('tools_title'), self.t('tools_ask', rows=rows, size=size(sum(it['size'] for it in items))), parent=self)
        yes = box.addButton(self.t('tools_yes'), QMessageBox.YesRole); box.addButton(self.t('tools_no'), QMessageBox.NoRole); box.exec()
        if box.clickedButton() is not yes: return
        self.start_run(['tools', '--download', '--progress', 'json'], self.t('downloading'), after=self.tools_done)

    def tools_done(self, code):
        if code == 0 and getattr(self, 'after_tools', None): f, self.after_tools = self.after_tools, None; f()

    # ---- the port ----
    def update_go(self):
        ok = bool(self.info and self.info.get('supported') and self.keys_edit.property('p')) and not self.busy
        self.go_btn.setEnabled(ok)

    def go(self):
        t = self.t
        if not (self.info and self.info.get('supported')): QMessageBox.warning(self, 'IEVCR', t('need_game')); return
        if not self.keys_edit.property('p'): QMessageBox.warning(self, 'IEVCR', t('need_keys')); return
        self.ensure_tools(self.go2)

    def go2(self):
        def got(rows, code):
            self.devices = rows if isinstance(rows, list) else []
            if not any(r['state'] == 'device' for r in self.devices): QMessageBox.warning(self, 'IEVCR', self.t('need_phone')); self.refresh_phone_status(); return
            serial = self.phone_combo.currentData() or next(r['serial'] for r in self.devices if r['state'] == 'device')
            self.prefs['game_lang'] = self.game_lang.currentData(); save_prefs(self.prefs)
            try: config.set_value('device', serial)
            except OSError: pass
            self.start_run(['port', self.game_edit.property('p'), '--progress', 'json', '-k', self.keys_edit.property('p'), '--language', self.game_lang.currentData(),
                            '--install', '--device', serial, '--vulkan-driver', 'auto'], self.t('working'), after=self.port_done)
        call_json(self, ['devices', '--json'], got, failed=lambda msg, code: got(None, code))

    def start_run(self, args, label, after):
        self.busy = True; self.after_run = after; self.result = None; self.errors = []; self.cancelled = False; self.t0 = time.time(); self.frac = 0.0; self.stage_k = (0, 1)
        self.log.clear(); self.step = label; self.status.setText(''); self.prog.setVisible(True); self.prog.setRange(0, 0); self.cancel_btn.setVisible(True)
        for w in (self.go_btn, self.game_btn, self.keys_btn, self.refresh_btn, self.game_lang): w.setEnabled(False)
        self.show_step(label); self.log.appendPlainText('$ porter ' + ' '.join(args)); self.porter.start(args)

    def stage_text(self, name):
        for key, text in self.t('stages'):
            if key.lower() in name.lower(): return text
        return name

    def show_step(self, text): self.status.setText(f'{text}<br><span style="color:{MUTED}">{self.t("elapsed", t=hms(time.time() - self.t0))}</span>'); self.cur_text = text

    def on_event(self, ev):
        e = ev.get('ev')
        if e == 'stage':
            self.stage_k = (ev['k'], ev['n']); self.frac = 0.0; self.show_step(self.stage_text(ev['name'])); self.set_bar()
        elif e == 'progress':
            if ev.get('frac') is not None: self.frac = float(ev['frac'])
            self.set_bar()
        elif e == 'stage_end': self.frac = 1.0; self.set_bar()
        elif e == 'say':
            m = ev.get('msg', ''); self.log.appendPlainText(m)
            if m.startswith('[RED] '): self.errors.append(m.removeprefix('[RED] '))
        elif e == 'result': self.result = ev

    def set_bar(self):
        k, n = self.stage_k
        if k: self.prog.setRange(0, 1000); self.prog.setValue(int(1000 * (k - 1 + max(0.0, min(1.0, self.frac))) / max(1, n)))

    def on_tick(self):
        if self.busy and getattr(self, 'cur_text', None): self.show_step(self.cur_text)

    def on_finished(self, code):
        self.busy = False; self.cancel_btn.setVisible(False); self.prog.setVisible(False)
        for w in (self.game_btn, self.keys_btn, self.refresh_btn, self.game_lang): w.setEnabled(True)
        self.update_go()
        if code == 0: self.after_run(0); return
        if self.cancelled or code == 130: self.status.setText(self.t('cancelled'))
        else: self.fail(self.errors[-1] if self.errors else '')

    def port_done(self, code):
        name = (self.result or {}).get('name') or 'INAZUMA ELEVEN: Victory Road'
        self.prog.setVisible(True); self.prog.setRange(0, 1000); self.prog.setValue(1000)
        self.status.setText(f'<span style="color:{OK};font-weight:bold">✓ {self.t("done", name=name)}</span>')

    def fail(self, msg=''):
        self.status.setText(f'<span style="color:{BAD};font-weight:bold">✗ {self.t("failed")}</span><br>{self.t("failed_hint")}' + (f'<br><span style="color:{MUTED}">{msg[:300]}</span>' if msg else ''))

    def cancel(self): self.cancelled = True; self.porter.cancel()

    def toggle_log(self): self.log.setVisible(not self.log.isVisible()); self.det_btn.setText(self.t('hide_details') if self.log.isVisible() else self.t('details'))

    def advanced(self):
        from gui.app import Window
        self.adv = Window(); self.adv.show()


def main(argv):
    app = QApplication(argv); app.setApplicationName('ievcr'); app.setStyle('Fusion'); apply_theme(app)
    app.setWindowIcon(QIcon(str(Path(__file__).parent / 'icon.png')))
    w = SimpleWindow(); w.show()
    return app.exec()
