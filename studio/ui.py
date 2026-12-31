"""Tools Studio window. Every tool runs in its own window and worker."""

import os
import threading
import time
from pathlib import Path
from datetime import date
from PySide6.QtCore import (
    Qt,
    QThread,
    Signal,
    QSettings,
    QLocale,
    QTimer,
    QPropertyAnimation,
    QSize,
)
from PySide6.QtGui import QPainter, QPixmap, QIcon, QImage
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QMainWindow,
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QComboBox,
    QCheckBox,
    QSpinBox,
    QDoubleSpinBox,
    QMessageBox,
    QFileDialog,
    QListWidget,
    QListWidgetItem,
    QAbstractItemView,
    QListView,
    QColorDialog,
    QProgressBar,
    QDialog,
    QGraphicsOpacityEffect,
    QScrollArea,
)
from .art import fill, artwork, Canvas
from .words import LANGS, CODES, data

TOOLS = "pdfimages imgpdf split compress convert blur cutout mask frames camera screen download password".split()
GROUPS = ["PDF", "images", "video", "password"]
MEDIA = TOOLS[7:12]
FILES = TOOLS[:9]
BATCH = ("pdfimages", "frames", "download")
REGIONS = ("blur", "mask", "screen")
LIVE = ("camera", "screen")
TAGS = "PDF → PNG|JPG → PDF|PDF / 01|PDF ↓|PNG · WEBP|FX / IMG|PNG α|FX / MP4|MP4 → JPG|CAM|REC|HTTPS|A–Z  0–9".split(
    "|"
)


def group(tool):
    i = TOOLS.index(tool)
    return 0 if i < 4 else 1 if i < 7 else 2 if i < 12 else 3


class Job(QThread):
    progress = Signal(int)
    result = Signal(object)
    error = Signal(str)

    def __init__(self, fn, parent):
        super().__init__(parent)
        self.fn = fn

    def report(self, n):
        if self.isInterruptionRequested():
            raise InterruptedError()
        self.progress.emit(n)

    def run(self):
        try:
            self.result.emit(self.fn(self.report))
        except InterruptedError:
            self.error.emit("")
        except Exception as e:
            self.error.emit(str(e)[:600])


class Backdrop(QWidget):
    light = False

    def paintEvent(self, event):
        p = QPainter(self)
        fill(p, self.rect(), self.light)
        p.end()


def row(layout):
    line = QHBoxLayout()
    line.setSpacing(10)
    layout.addLayout(line)
    return line


def button(layout, text, action, name=""):
    b = QPushButton(text)
    b.setObjectName(name)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda checked=False: action())
    layout.addWidget(b)
    return b


def label(layout, text, name=""):
    w = QLabel(text)
    w.setObjectName(name)
    w.setTextFormat(Qt.PlainText)
    layout.addWidget(w)
    return w


class Window(QMainWindow):
    def __init__(self, tool=None, prefs=None):
        super().__init__()
        self.tool = tool
        self.prefs = prefs or QSettings("ToolsStudio", "Desktop")
        default = QLocale.system().name()
        code = default if default in CODES else default.split("_")[0]
        self.lang = int(
            self.prefs.value("lang", CODES.index(code) if code in CODES else 0)
        )
        self.children_open = []
        self.sources = []
        self.job = None
        self.color = ""
        self.setWindowIcon(QIcon(artwork(0)))
        self.resize(1120, 760)
        self.setMinimumSize(920, 660)
        self.setAcceptDrops(tool in FILES)
        self.bg = Backdrop()
        self.setCentralWidget(self.bg)
        self.layout_main = QVBoxLayout(self.bg)
        self.layout_main.setContentsMargins(34, 22, 34, 24)
        self.layout_main.setSpacing(16)
        bar = row(self.layout_main)
        label(bar, "").setPixmap(artwork(0, 46))
        label(bar, "Tools Studio", "brand")
        bar.addStretch()
        self.language = QComboBox()
        self.language.addItems(LANGS)
        self.language.setCurrentIndex(self.lang)
        self.language.currentIndexChanged.connect(self.translate)
        bar.addWidget(self.language)
        self.theme = QComboBox()
        bar.addWidget(self.theme)
        self.options = button(bar, "", self.settings)
        self.body = QWidget()
        self.layout_main.addWidget(self.body, 1)
        self.footer = row(self.layout_main)
        self.status = label(self.footer, "", "muted")
        self.footer.addStretch()
        self.progress = QProgressBar()
        self.progress.setFixedWidth(160)
        self.progress.hide()
        self.footer.addWidget(self.progress)
        label(self.footer, "TOOLS STUDIO    /    0.1.0", "muted")
        self.translate(self.lang)
        self.theme.currentIndexChanged.connect(self.style)
        QApplication.styleHints().colorSchemeChanged.connect(self.style)
        if self.prefs.value("motion", True, type=bool):
            effect = QGraphicsOpacityEffect(self.body)
            self.body.setGraphicsEffect(effect)
            self.anim = QPropertyAnimation(effect, b"opacity", self)
            self.anim.setDuration(180)
            self.anim.setStartValue(0.15)
            self.anim.setEndValue(1.0)
            self.anim.finished.connect(lambda: self.body.setGraphicsEffect(None))
            self.anim.start()
        QTimer.singleShot(1000, self.daily)

    def t(self, key):
        return data[key][self.lang] if key in data else key

    def translate(self, index):
        saved = None
        if self.tool and hasattr(self, "fields"):
            saved = {
                k: w.isChecked() if isinstance(w, QCheckBox) else w.value()
                for k, w in self.fields.items()
            }
            regions, color = self.canvas.regions.copy(), self.color
            values = {
                k: getattr(self, k).text()
                for k in ("pages", "url", "secret")
                if hasattr(self, k)
            }
            fmt = self.formats.currentIndex() if hasattr(self, "formats") else None
            if self.tool == "imgpdf":
                self.sources = [
                    self.list.item(i).data(Qt.UserRole)
                    for i in range(self.list.count())
                ]
        self.lang = index
        self.prefs.setValue("lang", index)
        self.setLayoutDirection(Qt.RightToLeft if index == 11 else Qt.LeftToRight)
        self.setWindowTitle(self.t(self.tool or "all") + " · Tools Studio")
        self.options.setText(self.t("settings"))
        self.theme.blockSignals(True)
        self.theme.clear()
        self.theme.addItems([self.t(k) for k in ("auto", "dark", "light")])
        self.theme.setCurrentIndex(int(self.prefs.value("theme", 0)))
        self.theme.blockSignals(False)
        self.style()
        if hasattr(self, "timer"):
            self.timer.stop()
        old = self.body
        self.body = QWidget()
        self.layout_main.replaceWidget(old, self.body)
        old.deleteLater()
        self.content = QVBoxLayout(self.body)
        self.content.setContentsMargins(0, 0, 0, 0)
        self.content.setSpacing(16)
        if self.tool:
            self.editor()
            if saved is not None:
                for k, v in saved.items():
                    field = self.fields[k]
                    if isinstance(field, QCheckBox):
                        field.setChecked(v)
                    else:
                        field.setValue(v)
                self.canvas.regions = regions
                self.color = color
                if color:
                    self.color_btn.setText(self.t("color") + "   " + color)
                for k, v in values.items():
                    getattr(self, k).setText(v)
                if "pages" in values:
                    self.select_pages()
                if fmt is not None:
                    self.formats.setCurrentIndex(fmt)
        else:
            self.home()

    def style(self, *unused):
        n = self.theme.currentIndex()
        self.prefs.setValue("theme", n)
        light = n == 2 or (
            n == 0 and QApplication.styleHints().colorScheme() != Qt.ColorScheme.Dark
        )
        self.bg.light = light
        fg, dim, panel, border, hover, accent, base = (
            (
                "#13243a",
                "#425772",
                "rgba(255,255,255,166)",
                "#c4d6df",
                "#ffffff",
                "#006c64",
                "#e8f2f7",
            )
            if light
            else (
                "#f2f7ff",
                "#a7bed3",
                "rgba(36,52,76,157)",
                "#394d63",
                "#324d69",
                "#64e6d0",
                "#142239",
            )
        )
        if not self.prefs.value("glass", True, type=bool):
            panel = base
        self.setStyleSheet(f"""
        QWidget {{ color:{fg}; font: 10.5pt 'Segoe UI'; }}
        QDialog,QMessageBox,QComboBox QAbstractItemView {{background:{base};}}
        QLabel#brand {{font: 700 15pt 'Segoe UI';}}
        QLabel#title {{font: 700 25pt 'Segoe UI';letter-spacing:-1px;}}
        QLabel#muted {{color:{dim};font: 600 9pt 'Segoe UI';}}
        QLabel#tag {{color:{accent};font: 700 10pt 'Segoe UI';}}
        QPushButton,QComboBox,QLineEdit,QSpinBox,QDoubleSpinBox,QListWidget,QFrame#panel {{
            background:{panel}; border:1px solid {border};border-radius:12px;padding:9px 14px;}}
        QPushButton:hover,QPushButton:focus,QLineEdit:focus,QComboBox:hover {{background:{hover};border-color:{accent};}}
        QPushButton:disabled {{color:{dim};}}
        QPushButton#primary,QPushButton:checked {{background:#63e2c8;color:#092932;font-weight:700;border:1px solid #99f5df;}}
        QPushButton#primary:hover {{background:#95ffdc;}}
        QPushButton#tile {{border-radius:19px;text-align:left;padding:0;}}
        QLabel#card {{font:600 12pt 'Segoe UI';}}
        QScrollArea {{border:0;background:transparent;}}
        QScrollArea > QWidget > QWidget {{background:transparent;}}
        QListWidget::item:selected {{background:#28685e;color:white;border-radius:6px;}}
        QProgressBar {{border:0;background:{panel};text-align:center;}}
        QProgressBar::chunk {{background:#24877b;}}
        """)
        self.bg.update()

    def home(self):
        line = row(self.content)
        label(line, self.t("all"), "title")
        line.addStretch()
        self.search = QLineEdit()
        self.search.setPlaceholderText(self.t("search") + "    /")
        self.search.setMinimumWidth(270)
        line.addWidget(self.search)
        tabs = row(self.content)
        self.tabs = []
        for i, key in enumerate(["all"] + GROUPS):
            b = button(tabs, self.t(key), lambda i=i: self.filter(i))
            b.setCheckable(True)
            self.tabs.append(b)
        tabs.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.content.addWidget(scroll, 1)
        board = QWidget()
        scroll.setWidget(board)
        self.grid = QGridLayout(board)
        self.grid.setContentsMargins(0, 0, 6, 0)
        self.grid.setSpacing(12)
        self.grid.setAlignment(Qt.AlignTop)
        self.tiles = []
        for i, tool in enumerate(TOOLS):
            g = group(tool)
            tile = QPushButton()
            tile.setObjectName("tile")
            tile.setCursor(Qt.PointingHandCursor)
            tile.setMinimumHeight(106)
            tile.setAccessibleName(self.t(tool))
            tile.clicked.connect(lambda checked=False, t=tool: self.launch(t))
            v = QVBoxLayout(tile)
            v.setContentsMargins(15, 6, 12, 12)
            v.setSpacing(0)
            line = row(v)
            label(line, "").setPixmap(artwork(g, 48))
            line.addStretch()
            label(line, TAGS[i], "muted")
            title = label(v, self.t(tool), "card")
            title.setWordWrap(True)
            for child in tile.findChildren(QLabel):
                child.setAttribute(Qt.WA_TransparentForMouseEvents)
            self.tiles.append(tile)
        self.search.textChanged.connect(lambda: self.filter(self.selected))
        self.filter(0)

    def filter(self, index):
        self.selected = index
        for i, b in enumerate(self.tabs):
            b.setChecked(i == index)
        n = 0
        for i, tile in enumerate(self.tiles):
            self.grid.removeWidget(tile)
            key = TOOLS[i]
            show = (
                not index or group(key) == index - 1
            ) and self.search.text().casefold() in (
                self.t(key) + " " + data[key][0] + " " + TAGS[i]
            ).casefold()
            tile.setVisible(show)
            if show:
                self.grid.addWidget(tile, n // 4, n % 4)
                n += 1
        for i in range(4):
            self.grid.setColumnStretch(i, 1)
        self.status.setText(f"{n:02}   /   13")

    def launch(self, key):
        tool = Window(key, self.prefs)
        self.children_open.append(tool)
        tool.setAttribute(Qt.WA_DeleteOnClose)
        tool.destroyed.connect(
            lambda: (
                self.children_open.remove(tool) if tool in self.children_open else None
            )
        )
        tool.show()

    def editor(self):
        t = self.tool
        line = row(self.content)
        label(line, self.t(t), "title")
        line.addStretch()
        label(line, TAGS[TOOLS.index(t)], "tag")
        self.controls = QWidget()
        self.content.addWidget(self.controls, 1)
        body = QHBoxLayout(self.controls)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(20)
        panel = QFrame()
        panel.setObjectName("panel")
        body.addWidget(panel, 3)
        left = QVBoxLayout(panel)
        self.canvas = Canvas(self.t("drop") if t in FILES else self.t(t), t in REGIONS)
        left.addWidget(self.canvas, 1)
        self.info = label(left, "", "muted")
        side = QWidget()
        body.addWidget(side, 2)
        self.side = QVBoxLayout(side)
        self.side.setSpacing(12)
        self.fields = {}
        if t in FILES:
            button(self.side, self.t("open"), self.browse)
        if t in ("split", "pdfimages", "imgpdf"):
            self.list = QListWidget()
            self.list.setViewMode(QListView.IconMode)
            self.list.setResizeMode(QListView.Adjust)
            self.list.setIconSize(QSize(78, 88))
            self.list.setGridSize(QSize(108, 126))
            self.list.setSpacing(6)
            self.list.setMinimumHeight(128)
            self.side.addWidget(self.list, 1)
            if t == "imgpdf":
                self.list.setDragDropMode(QAbstractItemView.InternalMove)
                self.list.setMovement(QListView.Snap)
                self.list.setViewMode(QListView.ListMode)
                self.list.setGridSize(QSize())
                self.list.currentRowChanged.connect(self.preview_row)
            else:
                self.list.setMovement(QListView.Static)
                self.list.setSelectionMode(QAbstractItemView.MultiSelection)
                self.pages = QLineEdit()
                self.pages.setPlaceholderText(self.t("pages") + "   1, 3-5")
                self.side.addWidget(self.pages)
                self.pages.textEdited.connect(self.select_pages)
                self.list.itemSelectionChanged.connect(self.selected_pages)
                self.list.itemClicked.connect(
                    lambda item: self.preview_row(self.list.row(item))
                )
        if t in ("pdfimages", "convert"):
            self.formats = QComboBox()
            self.formats.addItems(
                ["PNG", "JPEG"] + ([] if t == "pdfimages" else ["WEBP", "BMP", "TIFF"])
            )
            self.side.addWidget(self.formats)
        if t == "pdfimages":
            self.number("dpi", "DPI", 36, 600, 150)
        if t in REGIONS:
            label(self.side, self.t("drag"), "muted")
            if t == "screen":
                self.canvas.image = QPixmap(
                    QApplication.primaryScreen()
                    .size()
                    .scaled(960, 540, Qt.KeepAspectRatio)
                )
                self.canvas.image.fill(Qt.darkGray)
                self.canvas.changed.connect(self.first_region)
                button(self.side, self.t("full"), self.full_region)
            else:
                self.color_btn = button(self.side, self.t("color"), self.choose_color)
            button(self.side, self.t("clear"), self.clear)
        if t in LIVE or t == "frames":
            if t == "frames":
                self.check("webcam", "Webcam")
                self.number("interval", "s", 0.1, 3600, 1.0)
            else:
                self.number("fps", "FPS", 1, 60, 25)
                self.check("mic", "Mic")
                self.check("system", self.t("auto") + " · Audio")
            if t != "screen":
                self.number("device", "Camera ID", 0, 20, 0)
        if t == "download":
            self.url = QLineEdit()
            self.url.setPlaceholderText("YouTube / Facebook · https://")
            self.side.addWidget(self.url)
            self.check("playlist", self.t("playlist"))
            self.check("history", self.t("history"))
            self.history = QComboBox()
            self.history.addItems(self.prefs.value("history", [], type=list))
            self.history.setPlaceholderText(self.t("history"))
            self.side.addWidget(self.history)
        if t == "password":
            self.canvas.hide()
            self.secret = QLineEdit()
            self.secret.setReadOnly(True)
            self.secret.setLayoutDirection(Qt.LeftToRight)
            self.secret.setStyleSheet("font: 16pt Consolas;")
            left.addWidget(self.secret)
            button(
                left,
                self.t("copy"),
                lambda: QApplication.clipboard().setText(self.secret.text()),
            )
            self.number("length", "Aa", 4, 256, 24)
            for key, name in zip(
                ["upper", "lower", "digits", "symbols"],
                ["A–Z", "a–z", "0–9", "# ! & %"],
            ):
                self.check(key, name, True)
        if t not in ("split", "pdfimages", "imgpdf"):
            self.side.addStretch()
        actions = row(self.content)
        self.pause_btn = button(actions, self.t("pause"), self.toggle_pause)
        self.stop_btn = button(actions, self.t("stop"), self.stop)
        self.stop_btn.hide()
        self.pause_btn.hide()
        actions.addStretch()
        self.run_button = button(actions, self.t("run"), self.execute, "primary")
        self.run_button.setMinimumWidth(184)
        if self.sources and t in FILES:
            self.load(self.sources)

    def number(self, key, text, low, high, value):
        line = row(self.side)
        label(line, text)
        line.addStretch()
        field = QDoubleSpinBox() if isinstance(low, float) else QSpinBox()
        field.setRange(low, high)
        field.setValue(value)
        line.addWidget(field)
        self.fields[key] = field

    def check(self, key, text, default=False):
        w = QCheckBox(text)
        w.setChecked(default)
        self.fields[key] = w
        self.side.addWidget(w)

    def choose_color(self):
        c = QColorDialog.getColor(parent=self)
        if c.isValid():
            self.color = c.name()
            self.color_btn.setText(self.t("color") + "   " + self.color)

    def full_region(self):
        self.canvas.regions = [(0, 0, 1, 1)]
        self.canvas.update()

    def first_region(self):
        self.canvas.regions = self.canvas.regions[-1:]
        self.canvas.update()

    def clear(self):
        self.color = ""
        if hasattr(self, "color_btn"):
            self.color_btn.setText(self.t("color"))
        self.canvas.regions.clear()
        self.canvas.update()

    def browse(self):
        t = self.tool
        filt = (
            "PDF (*.pdf)"
            if t in ("split", "compress", "pdfimages")
            else (
                "Video (*.mp4 *.mov *.avi *.webm *.mkv *.m4v)"
                if t in MEDIA
                else "Images (*.png *.jpeg *.jpg *.webp *.bmp *.tif *.tiff *.gif)"
            )
        )
        if t == "imgpdf":
            files = QFileDialog.getOpenFileNames(self, self.t("open"), "", filt)[0]
        else:
            files = [QFileDialog.getOpenFileName(self, self.t("open"), "", filt)[0]]
        if files and files[0]:
            self.load(files)

    def dragEnterEvent(self, e):
        if (
            e.mimeData().hasUrls()
            and all(u.isLocalFile() for u in e.mimeData().urls())
            and not self.busy()
        ):
            e.acceptProposedAction()

    def dropEvent(self, e):
        if self.tool in FILES and not self.busy():
            self.load([u.toLocalFile() for u in e.mimeData().urls()])

    def load(self, files):
        t = self.tool
        self.sources = list(files if t == "imgpdf" else files[:1])
        self.clear()
        self.info.setText(Path(files[0]).name[:60])
        self.canvas.image = QPixmap()
        self.canvas.update()
        if hasattr(self, "list"):
            self.list.clear()
        try:
            if t in ("split", "pdfimages", "compress"):
                import pymupdf
                from .documents import PDF_LOCK

                with PDF_LOCK, pymupdf.open(files[0]) as doc:
                    if doc.needs_pass or not len(doc):
                        raise ValueError("PDF · Password required")
                    if t != "compress":
                        self.pages.clear()
                        for i in range(len(doc)):
                            self.list.addItem(str(i + 1))
                        self.thumb = 0
                        if hasattr(self, "timer"):
                            self.timer.stop()
                        self.timer = QTimer(self)
                        self.timer.timeout.connect(self.thumbnails)
                        self.timer.start(15)
                    self.info.setText(
                        self.info.text() + f"    /    {len(doc)} " + self.t("pages")
                    )
            elif t == "imgpdf":
                for path in files:
                    item = QListWidgetItem(Path(path).name)
                    item.setData(Qt.UserRole, path)
                    self.list.addItem(item)
            self.preview_row(0)
        except Exception as e:
            self.sources = []
            self.problem(str(e))

    def thumbnails(self):
        if not self.sources or self.thumb >= self.list.count():
            self.timer.stop()
            return
        try:
            import pymupdf
            from .documents import PDF_LOCK

            with PDF_LOCK, pymupdf.open(self.sources[0]) as doc:
                for i in range(self.thumb, min(self.thumb + 4, len(doc))):
                    self.list.item(i).setIcon(QIcon(self.page(doc[i], 90)))
                    self.list.doItemsLayout()
                    self.thumb += 1
        except Exception as e:
            self.timer.stop()
            self.problem(str(e))

    @staticmethod
    def page(page, size):
        import pymupdf

        scale = size / max(page.rect.width, page.rect.height)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
        return QPixmap.fromImage(
            QImage(
                pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888
            ).copy()
        )

    def preview_row(self, i):
        if i < 0 or not self.sources:
            return
        try:
            if self.tool in ("split", "compress", "pdfimages"):
                import pymupdf
                from .documents import PDF_LOCK

                with PDF_LOCK, pymupdf.open(self.sources[0]) as doc:
                    pix = self.page(doc[i], 1080)
            elif self.tool in MEDIA:
                import cv2

                cap = cv2.VideoCapture(self.sources[0])
                try:
                    ok, frame = cap.read()
                    if not ok:
                        raise ValueError("Video")
                    h, w = frame.shape[:2]
                    pix = QPixmap.fromImage(
                        QImage(
                            frame.data, w, h, frame.strides[0], QImage.Format_BGR888
                        ).copy()
                    )
                finally:
                    cap.release()
            else:
                from PIL import Image, ImageOps
                from PIL.ImageQt import ImageQt

                path = (
                    self.list.item(i).data(Qt.UserRole)
                    if self.tool == "imgpdf"
                    else self.sources[0]
                )
                with Image.open(path) as src:
                    img = ImageOps.exif_transpose(src)
                    img.thumbnail((1500, 1200))
                    pix = QPixmap.fromImage(ImageQt(img.convert("RGBA")).copy())
            self.canvas.image = pix
            self.canvas.update()
        except Exception as e:
            self.problem(str(e))

    def selected_pages(self):
        self.pages.setText(
            ", ".join(
                str(self.list.row(item) + 1) for item in self.list.selectedItems()
            )
        )

    def select_pages(self):
        from .documents import page_numbers

        try:
            pages = (
                set(page_numbers(self.pages.text(), self.list.count()))
                if self.pages.text().strip()
                else set()
            )
        except ValueError:
            return
        self.list.blockSignals(True)
        for i in range(self.list.count()):
            self.list.item(i).setSelected(i + 1 in pages)
        self.list.blockSignals(False)

    def execute(self):
        if self.busy():
            return
        t = self.tool
        opts = {
            k: (w.isChecked() if isinstance(w, QCheckBox) else w.value())
            for k, w in self.fields.items()
        }
        if t == "password":
            from .documents import password

            try:
                self.secret.setText(password(**opts))
            except ValueError as e:
                self.problem(str(e))
            return
        sources = self.sources.copy()
        if t == "download":
            sources = [self.url.text().strip()]
        if opts.get("webcam"):
            sources = []
        if t in FILES and not sources and not opts.get("webcam"):
            self.browse()
            return
        if t == "imgpdf":
            sources = [
                self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())
            ]
        if t in REGIONS:
            opts.update(regions=self.canvas.regions.copy(), color=self.color)
            if not opts["regions"]:
                self.problem(self.t("drag"))
                return
        if hasattr(self, "pages"):
            opts["pages"] = self.pages.text()
        if hasattr(self, "formats"):
            opts["format"] = self.formats.currentText()
        if t == "cutout":
            model = (
                Path(os.environ.get("LOCALAPPDATA", Path.home()))
                / "ToolsStudio"
                / "models"
                / "u2netp.onnx"
            )
            opts["model"] = str(model)
            if not model.exists():
                if (
                    QMessageBox.question(
                        self,
                        "U²-Net",
                        self.t("model") + "\nGitHub · danielgatis/rembg · 4.6 MB",
                    )
                    != QMessageBox.Yes
                ):
                    return
                opts["download"] = True
        if t in BATCH:
            dest = QFileDialog.getExistingDirectory(self, self.t("save"))
        else:
            ext = (
                "mp4"
                if t in MEDIA
                else "pdf"
                if t in ("split", "imgpdf", "compress")
                else opts.get("format", "PNG").lower()
            )
            dest = QFileDialog.getSaveFileName(
                self, self.t("save"), t + "." + ext, ext.upper() + " (*." + ext + ")"
            )[0]
            if dest and Path(dest).suffix.lower() != "." + ext:
                self.problem("." + ext)
                return
            opts["overwrite"] = bool(dest and Path(dest).is_file())
        if not dest:
            return
        self.live = t in LIVE or opts.get("webcam", False)
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        opts.update(stop=self.stop_event, pause=self.pause_event)
        self.stop_btn.setText(self.t("stop" if self.live else "cancel"))
        self.pause_btn.setText(self.t("pause"))
        self.pause_btn.setVisible(self.live)
        self.stop_btn.show()
        self.started = time.monotonic()
        if self.live:
            self.clock = QTimer(self)
            self.clock.timeout.connect(self.tick)
            self.clock.start(250)

        def work(progress):
            if t in MEDIA:
                from .media import run
            else:
                from .documents import run
            run(t, sources, dest, opts, progress)
            return dest

        def complete(path):
            self.status.setText(self.t("done") + "   /   " + Path(path).name[:48])
            if t == "compress":
                self.info.setText(
                    f"{Path(sources[0]).stat().st_size:,} B   →   {Path(path).stat().st_size:,} B"
                )
            if t == "download" and opts["history"]:
                from urllib.parse import urlsplit

                url = urlsplit(sources[0])
                value = url.hostname + " · " + date.today().isoformat()
                self.history.insertItem(0, value)
                self.prefs.setValue(
                    "history",
                    [
                        self.history.itemText(i)
                        for i in range(min(20, self.history.count()))
                    ],
                )
            if t in ("convert", "blur", "cutout"):
                self.canvas.image = QPixmap(path)
                self.clear()
                self.sources = [path]
                self.info.setText(Path(path).name)

        self.start_job(work, complete)

    def tick(self):
        seconds = int(time.monotonic() - self.started)
        self.status.setText(f"REC    {seconds // 60:02}:{seconds % 60:02}")

    def toggle_pause(self):
        if self.pause_event.is_set():
            self.pause_event.clear()
            self.started += time.monotonic() - self.paused_at
            self.clock.start()
            self.pause_btn.setText(self.t("pause"))
        else:
            self.pause_event.set()
            self.paused_at = time.monotonic()
            self.clock.stop()
            self.pause_btn.setText(self.t("resume"))

    def stop(self):
        if self.live:
            self.stop_event.set()
            self.pause_event.clear()
        elif self.job:
            self.job.requestInterruption()
        self.pause_btn.hide()
        self.stop_btn.hide()

    def busy(self):
        return self.job is not None

    def start_job(self, work, callback, quiet=False):
        if self.busy():
            return
        self.status.setText("…")
        self.progress.setRange(0, 0)
        self.progress.show()
        self.language.setDisabled(True)
        self.options.setDisabled(True)
        if self.tool:
            self.controls.setDisabled(True)
            self.run_button.setDisabled(True)
        self.callback = callback
        self.quiet = quiet
        self.job = Job(work, self)
        self.job.progress.connect(self.advance)
        self.job.result.connect(self.success)
        self.job.error.connect(self.failure)
        self.job.finished.connect(self.finish)
        self.job.start()

    def advance(self, value):
        if 0 < value <= 100:
            self.progress.setRange(0, 100)
            self.progress.setValue(value)

    def success(self, result):
        self.outcome = (True, result)

    def failure(self, text):
        self.outcome = (False, text)

    def finish(self):
        self.job.deleteLater()
        self.job = None
        self.progress.hide()
        self.language.setEnabled(True)
        self.options.setEnabled(True)
        if self.tool:
            self.controls.setEnabled(True)
            self.run_button.setEnabled(True)
            self.pause_btn.hide()
            self.stop_btn.hide()
            if hasattr(self, "clock"):
                self.clock.stop()
        self.status.clear()
        ok, value = getattr(self, "outcome", (False, ""))
        self.outcome = (False, "")
        if ok:
            self.callback(value)
        elif value and not self.quiet:
            self.problem(value)

    def problem(self, text):
        box = QMessageBox(self)
        box.setWindowTitle("Tools Studio")
        box.setTextFormat(Qt.PlainText)
        box.setText(self.t("error"))
        box.setInformativeText(text)
        box.exec()

    def closeEvent(self, e):
        if self.busy():
            e.ignore()
            self.status.setText(self.t("stop"))
        else:
            e.accept()

    def settings(self):
        d = QDialog(self)
        d.setWindowTitle(self.t("settings"))
        layout = QVBoxLayout(d)
        label(layout, "Tools Studio   /   0.1.0", "brand")
        for k, name in [
            ("motion", "motion"),
            ("glass", "Liquid Glass"),
            ("auto", "daily"),
        ]:
            box = QCheckBox(self.t(name))
            box.setChecked(self.prefs.value(k, True, type=bool))
            box.toggled.connect(lambda val, key=k: self.preference(key, val))
            layout.addWidget(box)
        button(layout, self.t("updates"), d.accept)
        if d.exec():
            self.update_check(False)

    def preference(self, key, val):
        self.prefs.setValue(key, val)
        self.style()

    def daily(self):
        if (
            not self.isVisible()
            or self.busy()
            or not self.prefs.value("auto", True, type=bool)
        ):
            return
        from .updates import ROOT

        today = date.today().isoformat()
        if ROOT.is_file() and self.prefs.value("checked") != today:
            self.prefs.setValue("checked", today)
            self.update_check(True)

    def update_check(self, quiet):
        from . import updates

        def ready(release):
            if release is None:
                if not quiet:
                    self.status.setText(self.t("latest"))
                return
            msg = QMessageBox(self)
            msg.setTextFormat(Qt.PlainText)
            msg.setText(
                self.t("install")
                + f"  {release.version}  ({release.size / 1e6:.1f} MB)"
            )
            msg.setInformativeText(release.notes[:700])
            msg.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            if msg.exec() == QMessageBox.Yes:
                self.start_job(
                    lambda p: updates.install(release),
                    lambda _: self.status.setText(self.t("done")),
                )

        self.start_job(lambda p: updates.check(), ready, quiet)
