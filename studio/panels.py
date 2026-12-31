"""Local batch, inspection, and desktop tools for the shared window."""

from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QRectF, QIODevice, QSaveFile
from PySide6.QtGui import QPainter, QColor, QFont, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QLineEdit,
    QComboBox,
    QSpinBox,
    QListWidget,
    QListWidgetItem,
    QAbstractItemView,
    QFileDialog,
    QPlainTextEdit,
    QColorDialog,
    QMessageBox,
)
from .art import Canvas
from .catalog import TAGS, TOOLS
from .ui import row, label, button

DESKTOP = {"capture", "picker", "clipboard"}
MULTI = {"merge", "rename", "imgcompress", "clean", "ocr"}
IMAGES = "Images (*.png *.jpg *.jpeg *.webp *.tif *.tiff *.bmp)"
FILTERS = {
    "merge": "PDF (*.pdf)",
    "docconvert": "Text (*.md *.docx *.txt *.html *.htm)",
    "videocompress": "Video (*.mp4 *.avi *.mov *.mkv *.webm)",
    "rename": "*",
    "ocr": "PDF / Images (*.pdf *.png *.jpeg *.jpg *.bmp *.tiff *.webp)",
}


def mark_image(original, marks):
    out = original.copy()
    out.setDevicePixelRatio(1)
    p = QPainter(out)
    p.setRenderHint(QPainter.Antialiasing)
    r = max(14, out.width() // 65)
    font = QFont("Segoe UI")
    font.setPixelSize(int(r * 1.12))
    font.setBold(True)
    p.setFont(font)
    for n, (x, y, text) in enumerate(marks, 1):
        box = QRectF(x * out.width() - r, y * out.height() - r, r * 2, r * 2)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#086c60"))
        p.drawEllipse(box)
        if text:
            width = p.fontMetrics().horizontalAdvance(text) + r
            right = box.right() + 4
            left = right if right + width <= out.width() else box.left() - width - 4
            tag = QRectF(left, box.top(), width, 2 * r)
            p.setBrush(QColor("#102737"))
            p.drawRoundedRect(tag, 6, 6)
            p.setPen(Qt.white)
            p.drawText(tag, Qt.AlignCenter, text)
        p.setPen(Qt.white)
        p.drawText(box, Qt.AlignCenter, str(n))
    p.end()
    return out


class Annotator(Canvas):
    def mousePressEvent(self, event):
        r = self.rect_image
        if self.image.isNull() or not r.contains(event.position()):
            return
        point = event.position() - r.topLeft()
        self.mark(point.x() / r.width(), point.y() / r.height())


def build(w, previous=None):
    head = row(w.content)
    label(head, w.t(w.tool), "title")
    head.addStretch()
    label(head, TAGS[TOOLS.index(w.tool)], "tag")
    panel = previous or Panel(w)
    w.panel = panel
    w.controls = panel
    w.content.addWidget(panel, 1)
    panel.show()
    actions = row(w.content)
    w.live = False
    w.stop_btn = button(actions, w.t("cancel"), w.stop)
    w.pause_btn = button(actions, "", lambda: None)
    w.stop_btn.hide()
    w.pause_btn.hide()
    actions.addStretch()
    w.run_button = button(actions, w.t("run"), panel.execute, "primary")
    w.run_button.setMinimumWidth(180)
    panel.translate()


class Panel(QWidget):
    def __init__(self, window):
        super().__init__()
        self.w = window
        self.key = t = window.tool
        self.labels = []
        self.marks = []
        self.original = QPixmap()
        body = QHBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(22)
        panel = QFrame()
        panel.setObjectName("panel")
        body.addWidget(panel, 3)
        left = QVBoxLayout(panel)
        right = QVBoxLayout()
        body.addLayout(right, 2)
        right.setSpacing(12)
        self.preview = Annotator("", False)
        left.addWidget(self.preview, 1)
        self.preview.setVisible(
            t in ("qr", "capture", "picker", "merge", "clean", "imgcompress")
        )
        self.result = QPlainTextEdit()
        self.result.setReadOnly(True)
        self.result.setVisible(
            t in {"duplicates", "rename", "ocr", "docconvert", "videocompress"}
        )
        left.addWidget(self.result, 1)
        self.info = label(left, "", "muted")
        self.info.setWordWrap(True)
        self.items = QListWidget()
        self.items.setMinimumHeight(110)
        self.items.setTextElideMode(Qt.ElideMiddle)
        self.items.setDragDropMode(QAbstractItemView.InternalMove)
        if t not in DESKTOP:
            self.action(right, "folder" if t == "duplicates" else "open", self.browse)
            right.addWidget(self.items, 1)
            self.items.currentRowChanged.connect(self.inspect)
            if t in MULTI:
                self.action(right, "reset", self.reset)
        if t == "merge":
            self.preview.hint = "01   +   02    →    PDF"
        if t == "imgcompress":
            self.number(right, "quality", 85, 1, 100)
        if t == "videocompress":
            self.number(right, "MB", 25, 1, 100000)
        if t in ("ocr", "docconvert"):
            self.mode = QComboBox()
            self.mode.addItems(
                ["vie+eng", "vie", "eng"] if t == "ocr" else ["TXT", "DOCX"]
            )
            right.addWidget(self.mode)
        if t == "rename":
            self.pattern = QLineEdit("Photo_{n:03d}")
            right.addWidget(self.pattern)
            self.pattern.textChanged.connect(self.inspect)
            self.items.model().rowsMoved.connect(self.inspect)
        if t == "qr":
            self.mode = QComboBox()
            self.mode.addItems(["", "Wi-Fi", ""])
            right.insertWidget(0, self.mode)
            self.text = QLineEdit()
            self.ssid = QLineEdit()
            self.ssid.setPlaceholderText("SSID")
            self.secret = QLineEdit()
            self.secret.setEchoMode(QLineEdit.Password)
            for field in [self.text, self.ssid, self.secret]:
                right.addWidget(field)
            self.mode.currentIndexChanged.connect(self.qr_mode)
            self.qr_mode()
        if t == "clipboard":
            self.preview.hide()
            left.insertWidget(0, self.items, 1)
            self.action(right, "copy", self.copy_item)
            self.action(right, "reset", self.reset)
            self.items.itemDoubleClicked.connect(self.copy_item)
            self.info.setText("RAM   /   20")
        if t == "picker":
            self.swatch = QLineEdit()
            self.swatch.setReadOnly(True)
            right.addWidget(self.swatch)
            self.action(
                right,
                "copy",
                lambda: QApplication.clipboard().setText(self.swatch.text()),
            )
            self.action(right, "open", self.image_picker)
            self.preview.mark = self.sample
        if t == "capture":
            self.preview.mark = self.mark
            self.text = QLineEdit()
            self.text.setMaxLength(60)
            right.addWidget(self.text)
            self.action(right, "undo", self.undo)
            self.action(right, "save", self.save_capture)
        right.addStretch()

    def number(self, layout, key, value, minimum, maximum):
        line = row(layout)
        self.labels.append((label(line, ""), key))
        self.num = QSpinBox()
        self.num.setRange(minimum, maximum)
        self.num.setValue(value)
        line.addWidget(self.num)

    def action(self, layout, key, callback):
        b = button(layout, "", callback)
        self.labels.append((b, key))
        return b

    def translate(self):
        t = self.w.t
        for widget, key in self.labels:
            widget.setText(t(key))
        if self.key == "qr":
            self.mode.setItemText(0, t("text"))
            self.mode.setItemText(2, t("read"))
            self.text.setPlaceholderText(t("text") + " / URL")
            self.secret.setPlaceholderText("WPA / WPA2")
        if self.key == "capture":
            self.text.setPlaceholderText(t("mark"))
        if self.key != "merge":
            self.preview.hint = t(self.key)
        self.result.setPlaceholderText(
            t("review") if self.key == "rename" else t(self.key)
        )
        key = {
            "clipboard": "add",
            "capture": "capture",
            "rename": "review",
            "picker": "picker",
        }.get(self.key, "run")
        self.w.run_button.setText(t(key))

    def qr_mode(self):
        mode = self.mode.currentIndex()
        self.text.setVisible(mode == 0)
        self.ssid.setVisible(mode == 1)
        self.secret.setVisible(mode == 1)
        self.labels[0][0].setVisible(mode == 2)
        self.items.setVisible(mode == 2)
        self.result.setVisible(mode == 2)
        self.preview.setVisible(mode != 2)
        self.info.clear()
        self.result.clear()
        self.preview.image = QPixmap()
        self.preview.update()

    def reset(self):
        self.items.clear()
        self.result.clear()
        self.preview.image = QPixmap()
        self.preview.update()
        self.info.clear()
        self.w.status.clear()

    def paths(self):
        return [self.items.item(i).data(Qt.UserRole) for i in range(self.items.count())]

    def browse(self):
        t = self.key
        if t == "duplicates":
            files = [QFileDialog.getExistingDirectory(self, self.w.t("folder"))]
        else:
            files = QFileDialog.getOpenFileNames(
                self, self.w.t("open"), "", FILTERS.get(t, IMAGES)
            )[0]
        if files and files[0]:
            self.load(files)

    def load(self, files):
        if not files or self.key in DESKTOP:
            return
        if self.key == "qr":
            self.mode.setCurrentIndex(2)
        if self.key not in MULTI:
            self.reset()
            files = files[:1]
        for path in files:
            f = Path(path)
            if f.is_dir() != (self.key == "duplicates") or not f.exists():
                continue
            item = QListWidgetItem(f.name or str(f))
            item.setData(Qt.UserRole, str(f))
            item.setToolTip(str(f))
            self.items.addItem(item)
        if self.items.count():
            self.items.setCurrentRow(0)
            self.inspect()

    def inspect(self, *args):
        paths = self.paths()
        if not paths or self.items.currentRow() < 0:
            return
        path = paths[self.items.currentRow()]
        self.info.setText(f"{len(paths):02}   /   " + Path(path).name)
        try:
            if self.key == "merge":
                from .pdf import open_pdf

                with open_pdf(path) as doc:
                    self.preview.image = self.w.page(doc[0], 1000)
                    self.info.setText(
                        f"{Path(path).name}    /    {len(doc)} " + self.w.t("pages")
                    )
            elif self.key in ("clean", "imgcompress"):
                from PIL import Image, ImageOps
                from PIL.ImageQt import ImageQt

                with Image.open(path) as img:
                    img.thumbnail((1260, 1080))
                    self.preview.image = QPixmap.fromImage(
                        ImageQt(ImageOps.exif_transpose(img).convert("RGBA")).copy()
                    )
                    if self.key == "clean":
                        self.info.setText(
                            f"EXIF   {len(img.getexif())}   →   0      /      PNG"
                        )
            elif self.key == "rename":
                from .extras import rename_plan

                self.result.setPlainText(
                    "\n".join(
                        f"{a.name}   →   {b.name}"
                        for a, b in rename_plan(paths, self.pattern.text())
                    )
                )
            else:
                self.result.setPlainText("\n".join(Path(p).name for p in paths))
            self.preview.update()
        except Exception as exc:
            self.info.setText(str(exc)[:180])
            self.result.clear()

    def copy_item(self, *args):
        if self.items.currentItem():
            QApplication.clipboard().setText(self.items.currentItem().text())

    def pick(self, color):
        if not color.isValid():
            return
        self.swatch.setText(color.name().upper())
        self.info.setText(
            "RGB   /   %s   %s   %s" % (color.red(), color.green(), color.blue())
        )
        if self.original.isNull():
            self.preview.image = QPixmap(640, 420)
            self.preview.image.fill(color)
            self.preview.update()

    def image_picker(self):
        path = QFileDialog.getOpenFileName(self, self.w.t("open"), "", IMAGES)[0]
        if path:
            self.original = QPixmap(path)
            self.preview.image = self.original.copy()
            self.preview.update()

    def sample(self, x, y):
        if not self.original.isNull():
            self.pick(
                self.original.toImage().pixelColor(
                    min(int(x * self.original.width()), self.original.width() - 1),
                    min(int(y * self.original.height()), self.original.height() - 1),
                )
            )

    def mark(self, x, y):
        self.marks.append((x, y, self.text.text()))
        self.preview.image = mark_image(self.original, self.marks)
        self.preview.update()

    def undo(self):
        if self.marks:
            self.marks.pop()
            self.preview.image = mark_image(self.original, self.marks)
            self.preview.update()

    def snapshot(self):
        try:
            self.original = QApplication.primaryScreen().grabWindow(0)
            self.marks = []
            self.preview.image = self.original.copy()
            self.preview.update()
            self.info.setText(self.w.t("mark"))
        finally:
            self.w.show()

    def save_capture(self):
        if self.original.isNull():
            return
        dest = QFileDialog.getSaveFileName(
            self, self.w.t("save"), "capture.png", "PNG (*.png)"
        )[0]
        if not dest:
            return
        file = QSaveFile(dest)
        if (
            not file.open(QIODevice.WriteOnly)
            or not self.preview.image.save(file, "PNG")
            or not file.commit()
        ):
            self.w.problem(file.errorString())
        else:
            self.w.status.setText(self.w.t("done"))

    def execute(self):
        try:
            self.process()
        except Exception as exc:
            self.w.problem(str(exc))

    def process(self):
        t = self.key
        w = self.w
        if t == "clipboard":
            text = QApplication.clipboard().text()
            if text and len(text) <= 65536:
                self.items.insertItem(0, text)
                self.items.setCurrentRow(0)
                if self.items.count() > 20:
                    self.items.takeItem(20)
            else:
                self.info.setText(w.t("text") + " · 1–65536")
            return
        if t == "picker":
            color = QColorDialog.getColor(parent=self)
            if color.isValid():
                self.original = QPixmap()
                self.pick(color)
            return
        if t == "capture":
            if (
                QMessageBox.question(
                    self,
                    w.t("full"),
                    w.t("consent"),
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                == QMessageBox.Yes
            ):
                w.hide()
                QTimer.singleShot(380, self.snapshot)
            return
        paths = self.paths()
        opts = {}
        dest = ""
        if t == "qr" and self.mode.currentIndex() != 2:
            paths = []
            if self.mode.currentIndex() == 1:
                if not self.ssid.text():
                    raise ValueError("SSID")
                opts.update(ssid=self.ssid.text(), password=self.secret.text())
            else:
                opts["text"] = self.text.text()
        elif not paths:
            self.browse()
            return
        if t == "merge" and len(paths) < 2:
            raise ValueError("2+ PDF")
        if t == "rename":
            from .extras import rename_plan

            opts["pattern"] = self.pattern.text()
            plan = rename_plan(paths, opts["pattern"])
            question = QMessageBox(self)
            question.setTextFormat(Qt.PlainText)
            question.setText(w.t("review") + f"  ({len(plan)})")
            question.setInformativeText(
                "\n".join(f"{a.name} → {b.name}" for a, b in plan[:5])
            )
            question.setDetailedText("\n".join(f"{a} → {b}" for a, b in plan))
            question.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
            question.setDefaultButton(QMessageBox.Cancel)
            if question.exec() != QMessageBox.Ok:
                return
            opts["confirmed"] = True
        elif t in ("clean", "imgcompress"):
            if t == "imgcompress":
                opts["quality"] = self.num.value()
            dest = QFileDialog.getExistingDirectory(self, w.t("folder"))
            if not dest:
                return
        elif t != "duplicates" and not (t == "qr" and paths):
            if t == "ocr":
                opts["lang"] = self.mode.currentText()
            if t == "videocompress":
                opts["mb"] = self.num.value()
            ext = {
                "merge": "pdf",
                "qr": "png",
                "ocr": "txt",
                "videocompress": "mp4",
            }.get(t)
            if t == "docconvert":
                ext = self.mode.currentText().lower()
            dest = QFileDialog.getSaveFileName(
                self, w.t("save"), t + "." + ext, ext.upper() + " (*." + ext + ")"
            )[0]
            if not dest:
                return
            if Path(dest).suffix.lower() != "." + ext:
                raise ValueError("." + ext)
            if Path(dest).exists():
                raise FileExistsError(dest)

        def work(progress):
            if t == "merge":
                from .documents import run
            elif t == "videocompress":
                from .media import run
            else:
                from .extras import run
            return run(t, paths, dest, opts, progress)

        def complete(result):
            if t == "qr" and not paths:
                self.preview.image = QPixmap(dest)
                self.preview.update()
                self.secret.clear()
            elif t == "duplicates" or (t == "qr" and paths):
                self.result.setPlainText(result or w.t("empty"))
            elif t == "rename":
                self.reset()
                self.result.setPlainText(result)
            elif t == "ocr":
                with open(dest, encoding="utf-8-sig") as stream:
                    self.result.setPlainText(stream.read(10000))
            elif t == "videocompress":
                self.result.setPlainText(
                    f"{Path(paths[0]).stat().st_size:,} B   →   {Path(dest).stat().st_size:,} B"
                )
            self.info.setText(Path(dest).name if dest else "")
            w.status.setText(w.t("done"))

        if t != "rename":
            w.stop_btn.show()
        w.start_job(work, complete)
