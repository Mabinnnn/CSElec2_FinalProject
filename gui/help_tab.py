"""Help tab: the in-app manual."""
from PyQt6.QtWidgets import QTextBrowser, QVBoxLayout, QWidget

from .manual import MANUAL_HTML


class HelpTab(QWidget):
    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(True)
        self.browser.setHtml(MANUAL_HTML)
        lay.addWidget(self.browser)
