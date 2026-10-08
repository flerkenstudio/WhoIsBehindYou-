"""PySide6 tray app: start/stop monitoring, settings, evidence gallery.
Run:  python gui/dashboard.py
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.util import setup_runtime  # noqa: E402

setup_runtime()

from PySide6.QtCore import Qt, QThread, QTimer, QUrl, Signal               # noqa: E402
from PySide6.QtGui import (QAction, QColor, QDesktopServices, QIcon,       # noqa: E402
                           QPainter, QPixmap)
from PySide6.QtWidgets import (                                             # noqa: E402
    QApplication, QCheckBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
    QFormLayout, QHBoxLayout, QLabel, QListWidget, QMainWindow, QMenu,
    QMessageBox, QPushButton, QSpinBox, QSystemTrayIcon, QVBoxLayout, QWidget)

from core.config import load_config, resolve_evidence_dir, save_config  # noqa: E402

RISK_LABELS = ["NORMAL", "AWARENESS", "WARNING", "HIGH"]
RISK_STYLE = ["#2e7d32", "#f9a825", "#ef6c00", "#c62828"]


def make_icon():
    pm = QPixmap(32, 32)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#1976d2"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(2, 2, 28, 28)
    p.setBrush(QColor("white"))
    p.drawEllipse(10, 10, 12, 12)
    p.setBrush(QColor("#0d47a1"))
    p.drawEllipse(13, 13, 6, 6)
    p.end()
    return QIcon(pm)


class MonitorThread(QThread):
    risk_changed = Signal(int)
    alert = Signal(int, str, str)
    failed = Signal(str)

    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self._halt = False

    def stop(self):
        self._halt = True

    def run(self):
        from core.monitor import Monitor
        try:
            monitor = Monitor(self.cfg, notify_desktop=False,
                              on_event=lambda r, m, p: self.alert.emit(r, m, p))
            monitor.start()
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")
            return
        last = -1
        try:
            while not self._halt:
                frame = monitor.step()
                if frame is None:
                    self.msleep(500)
                    continue
                if monitor.risk != last:
                    last = monitor.risk
                    self.risk_changed.emit(last)
                self.msleep(int(monitor.delay * 1000))
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")
        finally:
            monitor.close()
            self.risk_changed.emit(0)


class SettingsDialog(QDialog):
    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings - WhoIsBehindYou?")
        self.cfg = dict(cfg)
        form = QFormLayout(self)

        self.person_conf = QDoubleSpinBox()
        self.person_conf.setRange(0.1, 0.95)
        self.person_conf.setSingleStep(0.05)
        self.person_conf.setValue(float(cfg["person_confidence"]))
        form.addRow("Person confidence:", self.person_conf)

        self.motion_sens = QSpinBox()
        self.motion_sens.setRange(200, 5000)
        self.motion_sens.setValue(int(cfg["motion_sensitivity"]))
        form.addRow("Motion threshold (lower = more sensitive):", self.motion_sens)

        self.mic_db = QSpinBox()
        self.mic_db.setRange(-60, -5)
        self.mic_db.setValue(int(cfg["mic_threshold_db"]))
        form.addRow("Mic threshold (dBFS):", self.mic_db)

        self.watch = QSpinBox()
        self.watch.setRange(1, 60)
        self.watch.setValue(int(cfg["watching_seconds"]))
        form.addRow("Watching alert after (seconds):", self.watch)

        self.clip_secs = QSpinBox()
        self.clip_secs.setRange(3, 30)
        self.clip_secs.setValue(int(cfg["clip_seconds"]))
        form.addRow("Clip length (seconds):", self.clip_secs)

        self.cooldown = QSpinBox()
        self.cooldown.setRange(10, 600)
        self.cooldown.setValue(int(cfg["cooldown_seconds"]))
        form.addRow("Alert cooldown (seconds):", self.cooldown)

        self.retention = QSpinBox()
        self.retention.setRange(1, 90)
        self.retention.setValue(int(cfg["retention_days"]))
        form.addRow("Evidence retention (days):", self.retention)

        self.exclude_owner = QCheckBox("Ignore me (owner exclusion)")
        self.exclude_owner.setChecked(bool(cfg.get("exclude_owner", True)))
        form.addRow(self.exclude_owner)

        self.audio_enabled = QCheckBox("Use microphone")
        self.audio_enabled.setChecked(bool(cfg.get("audio_enabled", True)))
        form.addRow(self.audio_enabled)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def apply(self):
        self.cfg["person_confidence"] = round(self.person_conf.value(), 2)
        self.cfg["motion_sensitivity"] = self.motion_sens.value()
        self.cfg["mic_threshold_db"] = self.mic_db.value()
        self.cfg["watching_seconds"] = self.watch.value()
        self.cfg["clip_seconds"] = self.clip_secs.value()
        self.cfg["cooldown_seconds"] = self.cooldown.value()
        self.cfg["retention_days"] = self.retention.value()
        self.cfg["exclude_owner"] = self.exclude_owner.isChecked()
        self.cfg["audio_enabled"] = self.audio_enabled.isChecked()
        return self.cfg


class EvidenceGallery(QDialog):
    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Evidence Gallery")
        self.resize(660, 560)
        self.dir = resolve_evidence_dir(cfg)

        layout = QVBoxLayout(self)
        self.preview = QLabel("Click an item to preview. Double-click to open.")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumHeight(320)
        self.listw = QListWidget()
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh)
        open_dir = QPushButton("Open folder")
        open_dir.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.dir))))
        row = QHBoxLayout()
        row.addWidget(refresh)
        row.addWidget(open_dir)

        layout.addWidget(self.preview)
        layout.addWidget(self.listw)
        layout.addLayout(row)

        self.listw.itemClicked.connect(self.show_item)
        self.listw.itemDoubleClicked.connect(self.open_item)
        self.refresh()

    def refresh(self):
        self.listw.clear()
        if self.dir.is_dir():
            for f in sorted(os.listdir(self.dir), reverse=True):
                if f.lower().endswith((".jpg", ".mp4")):
                    self.listw.addItem(f)

    def show_item(self, item):
        path = self.dir / item.text()
        if path.suffix.lower() == ".jpg":
            pm = QPixmap(str(path))
            self.preview.setPixmap(pm.scaledToWidth(
                600, Qt.TransformationMode.SmoothTransformation))
        else:
            self.preview.setText(f"Video clip:\n{path}\n(double-click to play)")

    def open_item(self, item):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.dir / item.text())))


class MainWindow(QMainWindow):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setWindowTitle("WhoIsBehindYou?")
        self.setWindowIcon(make_icon())
        self.resize(420, 240)
        self.cfg = load_config()
        self.thread = None
        self._quitting = False
        self._tray_hint_shown = False

        central = QWidget()
        layout = QVBoxLayout(central)

        self.status_label = QLabel("Monitoring stopped")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("font-size: 20px; font-weight: bold; padding: 12px;")
        layout.addWidget(self.status_label)

        self.last_alert = QLabel("")
        self.last_alert.setWordWrap(True)
        self.last_alert.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.last_alert)

        self.toggle_btn = QPushButton("Start monitoring")
        self.toggle_btn.clicked.connect(self.toggle)
        layout.addWidget(self.toggle_btn)

        row = QHBoxLayout()
        settings_btn = QPushButton("Settings")
        settings_btn.clicked.connect(self.open_settings)
        gallery_btn = QPushButton("Evidence")
        gallery_btn.clicked.connect(self.open_gallery)
        row.addWidget(settings_btn)
        row.addWidget(gallery_btn)
        layout.addLayout(row)
        self.setCentralWidget(central)

        self.tray = QSystemTrayIcon(make_icon(), self)
        menu = QMenu()
        act_open = QAction("Open dashboard", self)
        act_open.triggered.connect(self.show_window)
        act_toggle = QAction("Start / stop monitoring", self)
        act_toggle.triggered.connect(self.toggle)
        act_quit = QAction("Quit", self)
        act_quit.triggered.connect(self.quit_app)
        for a in (act_open, act_toggle, act_quit):
            menu.addAction(a)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip("WhoIsBehindYou?")
        self.tray.activated.connect(self._tray_clicked)
        self.tray.show()
        self._menu = menu    # keep reference

    # ---- helpers ----
    def show_window(self):
        self.show()
        self.raise_()
        self.activateWindow()

    def _tray_clicked(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.DoubleClick,
                      QSystemTrayIcon.ActivationReason.Trigger):
            self.show_window()

    def set_risk(self, risk):
        self.status_label.setText(RISK_LABELS[risk])
        self.status_label.setStyleSheet(
            f"font-size: 20px; font-weight: bold; padding: 12px; color: {RISK_STYLE[risk]};")

    # ---- monitoring ----
    def toggle(self):
        if self.thread is None:
            self.cfg = load_config()
            self.thread = MonitorThread(self.cfg)
            self.thread.risk_changed.connect(self.set_risk)
            self.thread.alert.connect(self.on_alert)
            self.thread.failed.connect(self.on_failed)
            self.thread.finished.connect(self.on_finished)
            self.thread.start()
            self.toggle_btn.setText("Stop monitoring")
            self.status_label.setText("Starting...")
            self.tray.showMessage("WhoIsBehindYou?", "Monitoring started",
                                  QSystemTrayIcon.MessageIcon.Information, 2000)
        else:
            self.stop_monitoring()

    def stop_monitoring(self):
        if self.thread is not None:
            self.thread.stop()
            self.toggle_btn.setEnabled(False)
            self.status_label.setText("Stopping...")

    def on_finished(self):
        self.thread = None
        self.toggle_btn.setEnabled(True)
        self.toggle_btn.setText("Start monitoring")
        if not self._quitting:
            self.status_label.setText("Monitoring stopped")
            self.status_label.setStyleSheet(
                "font-size: 20px; font-weight: bold; padding: 12px;")

    def on_alert(self, risk, message, snapshot_path):
        self.last_alert.setText(f"Last alert: {message}")
        self.tray.showMessage("WhoIsBehindYou?", message,
                              QSystemTrayIcon.MessageIcon.Warning, 5000)

    def on_failed(self, text):
        QMessageBox.critical(self, "Monitoring error", text)

    # ---- dialogs ----
    def open_settings(self):
        dlg = SettingsDialog(load_config(), self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            save_config(dlg.apply())
            QMessageBox.information(self, "Settings saved",
                                    "Stop and start monitoring to apply changes.")

    def open_gallery(self):
        EvidenceGallery(load_config(), self).exec()

    # ---- lifecycle ----
    def quit_app(self):
        self._quitting = True
        if self.thread is not None:
            self.thread.stop()
            self.thread.wait(8000)
        self.tray.hide()
        self.app.quit()

    def closeEvent(self, event):
        if self._quitting or not QSystemTrayIcon.isSystemTrayAvailable():
            event.accept()
            self.quit_app()
            return
        event.ignore()
        self.hide()
        if not self._tray_hint_shown:
            self._tray_hint_shown = True
            self.tray.showMessage("WhoIsBehindYou?", "Still running in the system tray.",
                                  QSystemTrayIcon.MessageIcon.Information, 2000)


def run_gui():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    win = MainWindow(app)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_gui()
