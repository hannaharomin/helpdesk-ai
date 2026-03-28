from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QLabel, QScrollArea,
    QFrame, QSizePolicy, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QPropertyAnimation, QEasingCurve, QSize
from PySide6.QtGui import QFont, QColor, QPalette, QIcon, QPixmap, QPainter, QBrush
import chatbot


# ─── Worker Thread ────────────────────────────────────────────────────────────

class ChatWorker(QThread):
    token_received = Signal(str)
    finished = Signal(str)

    def __init__(self, message):
        super().__init__()
        self.message = message
        self._full_response = ""

    def run(self):
        def on_chunk(token):
            self._full_response += token
            self.token_received.emit(token)

        response = chatbot.chat(self.message, on_chunk=on_chunk)

        # If streaming didn't work and response came back whole
        if response and not self._full_response:
            self.token_received.emit(response)
            self._full_response = response

        self.finished.emit(self._full_response)


# ─── Message Bubble ───────────────────────────────────────────────────────────

class MessageBubble(QFrame):
    def __init__(self, text: str, is_user: bool, parent=None):
        super().__init__(parent)
        self.is_user = is_user
        self._setup_ui(text)

    def _setup_ui(self, text: str):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 6, 16, 6)
        layout.setSpacing(10)

        # Avatar
        avatar = QLabel()
        avatar.setFixedSize(34, 34)
        avatar.setAlignment(Qt.AlignCenter)
        avatar.setFont(QFont("Segoe UI Emoji", 14))

        # Message label
        msg = QLabel(self._to_html(text))
        msg.setWordWrap(True)
        msg.setTextInteractionFlags(Qt.TextSelectableByMouse)
        msg.setTextFormat(Qt.RichText)
        msg.setFont(QFont(".SF NS Text", 13))
        msg.setMaximumWidth(520)
        msg.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)

        if self.is_user:
            avatar.setText("🧑")
            avatar.setStyleSheet("""
                background: #E8F0FE;
                border-radius: 17px;
                color: #1a73e8;
                font-size: 16px;
            """)
            msg.setStyleSheet("""
                background: #1a73e8;
                color: white;
                border-radius: 18px;
                padding: 10px 16px;
                font-size: 13pt;
                line-height: 1.5;
            """)
            layout.addStretch()
            layout.addWidget(msg)
            layout.addWidget(avatar)
        else:
            avatar.setText("🤖")
            avatar.setStyleSheet("""
                background: #F0FBF4;
                border-radius: 17px;
                font-size: 16px;
            """)
            msg.setStyleSheet("""
                background: #F8F9FA;
                color: #202124;
                border-radius: 18px;
                padding: 10px 16px;
                font-size: 13pt;
                line-height: 1.5;
                border: 1px solid #E8EAED;
            """)
            layout.addWidget(avatar)
            layout.addWidget(msg)
            layout.addStretch()

        self.msg_label = msg
        self._raw_text = text

    @staticmethod
    def _to_html(text: str) -> str:
        """Convert basic markdown to HTML for QLabel rendering."""
        import re
        # Escape HTML special chars first
        text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        # Bold: **text** → <b>text</b>
        text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
        # Newlines → <br>
        text = text.replace("\n", "<br>")
        return text

    def append_text(self, token: str):
        self._raw_text += token
        self.msg_label.setText(self._to_html(self._raw_text))


# ─── Typing Indicator ─────────────────────────────────────────────────────────

class TypingIndicator(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._dots = 0
        self.setFont(QFont(".SF NS Text", 13))
        self.setStyleSheet("""
            background: #F8F9FA;
            color: #5F6368;
            border-radius: 18px;
            padding: 10px 18px;
            border: 1px solid #E8EAED;
            margin-left: 60px;
            margin-right: 16px;
        """)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(400)
        self._animate()

    def _animate(self):
        self._dots = (self._dots + 1) % 4
        self.setText("HelpDesk AI is typing" + "." * self._dots)


# ─── Main Window ──────────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("HelpDesk AI — IT Support Assistant")
        self.setMinimumSize(780, 620)
        self.resize(860, 700)
        self._worker = None
        self._bot_bubble = None
        self._typing_indicator = None
        self._setup_ui()
        self._check_ollama()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header ──
        header = QWidget()
        header.setFixedHeight(72)
        header.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #1a73e8, stop:1 #0d47a1);
        """)
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(24, 0, 24, 0)

        icon_lbl = QLabel("🖥️")
        icon_lbl.setFont(QFont("Segoe UI Emoji", 22))
        icon_lbl.setStyleSheet("color: white;")

        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        title = QLabel("HelpDesk AI")
        title.setFont(QFont(".SF NS Text", 16, QFont.Bold))
        title.setStyleSheet("color: white;")
        subtitle = QLabel("Your 24/7 IT Support Assistant")
        subtitle.setFont(QFont(".SF NS Text", 9))
        subtitle.setStyleSheet("color: rgba(255,255,255,0.75);")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)

        self.status_dot = QLabel("● Online")
        self.status_dot.setFont(QFont(".SF NS Text", 9))
        self.status_dot.setStyleSheet("color: #69f0ae;")

        reset_btn = QPushButton("New Chat")
        reset_btn.setFont(QFont(".SF NS Text", 9))
        reset_btn.setCursor(Qt.PointingHandCursor)
        reset_btn.clicked.connect(self._reset_chat)
        reset_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.15);
                color: white;
                border: 1px solid rgba(255,255,255,0.35);
                border-radius: 14px;
                padding: 6px 16px;
            }
            QPushButton:hover {
                background: rgba(255,255,255,0.25);
            }
        """)

        h_layout.addWidget(icon_lbl)
        h_layout.addSpacing(12)
        h_layout.addLayout(title_col)
        h_layout.addStretch()
        h_layout.addWidget(self.status_dot)
        h_layout.addSpacing(16)
        h_layout.addWidget(reset_btn)
        root.addWidget(header)

        # ── Chat area ──
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("""
            QScrollArea { border: none; background: #FFFFFF; }
            QScrollBar:vertical {
                width: 6px; background: transparent;
            }
            QScrollBar::handle:vertical {
                background: #DADCE0; border-radius: 3px; min-height: 30px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
        """)

        self.chat_container = QWidget()
        self.chat_container.setStyleSheet("background: #FFFFFF;")
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setContentsMargins(0, 16, 0, 16)
        self.chat_layout.setSpacing(4)
        self.chat_layout.addStretch()

        self.scroll_area.setWidget(self.chat_container)
        root.addWidget(self.scroll_area, 1)

        # ── Divider ──
        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setStyleSheet("color: #E8EAED;")
        root.addWidget(divider)

        # ── Input area ──
        input_bar = QWidget()
        input_bar.setStyleSheet("background: #FFFFFF;")
        input_bar.setFixedHeight(72)
        i_layout = QHBoxLayout(input_bar)
        i_layout.setContentsMargins(20, 12, 20, 12)
        i_layout.setSpacing(10)

        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Describe your IT issue...")
        self.input_field.setFont(QFont(".SF NS Text", 13))
        self.input_field.returnPressed.connect(self._send_message)
        self.input_field.setStyleSheet("""
            QLineEdit {
                border: 1.5px solid #DADCE0;
                border-radius: 22px;
                padding: 10px 20px;
                background: #F8F9FA;
                color: #202124;
                font-size: 13pt;
            }
            QLineEdit:focus {
                border-color: #1a73e8;
                background: white;
            }
        """)

        send_btn = QPushButton("Send ➤")
        send_btn.setFixedHeight(44)
        send_btn.setFont(QFont(".SF NS Text", 10, QFont.Bold))
        send_btn.setCursor(Qt.PointingHandCursor)
        send_btn.clicked.connect(self._send_message)
        send_btn.setStyleSheet("""
            QPushButton {
                background: #1a73e8;
                color: white;
                border-radius: 22px;
                padding: 0 24px;
                font-size: 10pt;
            }
            QPushButton:hover { background: #1557b0; }
            QPushButton:pressed { background: #0d47a1; }
        """)

        i_layout.addWidget(self.input_field)
        i_layout.addWidget(send_btn)
        root.addWidget(input_bar)

        # ── Footer ──
        footer = QLabel("HelpDesk AI • Powered by Ollama (llama3.2) • Running locally & privately")
        footer.setAlignment(Qt.AlignCenter)
        footer.setFont(QFont(".SF NS Text", 8))
        footer.setStyleSheet("color: #9AA0A6; background: #FAFAFA; padding: 4px;")
        footer.setFixedHeight(22)
        root.addWidget(footer)

        # Welcome message
        self._add_bot_message(
            "👋 Hello! I'm **HelpDesk AI**, your IT support assistant.\n\n"
            "I can help you with:\n"
            "• 🔑 Password resets & account access\n"
            "• 💻 Hardware troubleshooting\n"
            "• 🛠️ Software & app issues\n"
            "• 🌐 Network & connectivity problems\n"
            "• 📧 Email issues & file storage\n\n"
            "What's going on today?"
        )

    def _check_ollama(self):
        if not chatbot.check_ollama_status():
            self.status_dot.setText("● Offline")
            self.status_dot.setStyleSheet("color: #FF5252;")
            self._add_bot_message(
                "⚠️ **Heads up:** I can't detect Ollama running right now.\n\n"
                "To start it, open Terminal and run:\n"
                "  `ollama serve`\n\n"
                "Then restart me and I'll be fully powered up! 🚀"
            )
        else:
            self.status_dot.setText("● Online")
            self.status_dot.setStyleSheet("color: #69f0ae;")

    def _add_user_message(self, text: str):
        bubble = MessageBubble(text, is_user=True)
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, bubble)
        self._scroll_to_bottom()

    def _add_bot_message(self, text: str) -> MessageBubble:
        bubble = MessageBubble(text, is_user=False)
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, bubble)
        self._scroll_to_bottom()
        return bubble

    def _add_typing_indicator(self):
        self._typing_indicator = TypingIndicator()
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, self._typing_indicator)
        self._scroll_to_bottom()

    def _remove_typing_indicator(self):
        if self._typing_indicator:
            self.chat_layout.removeWidget(self._typing_indicator)
            self._typing_indicator.deleteLater()
            self._typing_indicator = None

    def _send_message(self):
        text = self.input_field.text().strip()
        if not text or self._worker is not None:
            return

        self.input_field.clear()
        self._add_user_message(text)
        self._add_typing_indicator()

        # Create empty bot bubble for streaming
        self._bot_bubble = None

        self._worker = ChatWorker(text)
        self._worker.token_received.connect(self._on_token)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _on_token(self, token: str):
        self._remove_typing_indicator()
        if self._bot_bubble is None:
            self._bot_bubble = self._add_bot_message("")
        self._bot_bubble.append_text(token)
        self._scroll_to_bottom()

    def _on_finished(self, _):
        self._worker = None
        self._bot_bubble = None
        self._scroll_to_bottom()

    def _scroll_to_bottom(self):
        QTimer.singleShot(50, lambda: self.scroll_area.verticalScrollBar().setValue(
            self.scroll_area.verticalScrollBar().maximum()
        ))

    def _reset_chat(self):
        chatbot.reset_conversation()
        # Remove all widgets except stretch
        while self.chat_layout.count() > 1:
            item = self.chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._add_bot_message(
            "🔄 Chat reset! How can I help you with your IT issue today?"
        )
