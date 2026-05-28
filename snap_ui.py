import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QLabel, QWidget,
    QStackedWidget, QToolButton, QScrollArea, QGraphicsOpacityEffect,
    QSizePolicy, QGraphicsProxyWidget # Needed for potential scaling/rotation
)
from PyQt6.QtCore import (
    Qt, QSize, QPropertyAnimation, QEasingCurve, pyqtSignal, QPoint,
    QParallelAnimationGroup, QSequentialAnimationGroup, QRect, QVariantAnimation
)
from PyQt6.QtGui import QFont, QIcon, QColor, QPalette

# --- Color Palette (same as before) ---
COLOR_BACKGROUND = "#F0F2F5"
COLOR_SURFACE = "#FFFFFF"
COLOR_PRIMARY_TEXT = "#333333"
COLOR_SECONDARY_TEXT = "#555555"
COLOR_ACCENT_HOVER = "#E6F0FF"
COLOR_ACCENT_PRESSED = "#CCE0FF"
COLOR_ACCENT_ACTIVE = "#007BFF"
COLOR_BORDER = "#E0E0E0"


# ... (previous imports and COLOR_ palette remain the same)

class AnimatedButton(QToolButton):
    """ Custom QToolButton with hover and press animations """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setAutoFillBackground(True)

        self._hover_anim = QPropertyAnimation(self, b"geometry")
        self._hover_anim.setDuration(150)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutQuad)

        self._press_anim = QPropertyAnimation(self, b"geometry")
        self._press_anim.setDuration(100)
        self._press_anim.setEasingCurve(QEasingCurve.Type.InOutQuad)

        self._original_geometry = QRect()
        self._hover_offset = 2 # Pixels to shift/grow on hover
        self._press_scale = 0.97 # Scale factor on press

    def enterEvent(self, event):
        if not self._original_geometry.isValid() or self._original_geometry.size() != self.size():
             self._original_geometry = self.geometry()

        self._hover_anim.stop()
        self._press_anim.stop()
        self._hover_anim.setStartValue(self.geometry())

        current_geo = self.geometry()
        target_geo = QRect(
            current_geo.x() - self._hover_offset // 2,
            current_geo.y() - self._hover_offset // 2,
            current_geo.width() + self._hover_offset,
            current_geo.height() + self._hover_offset
        )
        self._hover_anim.setEndValue(target_geo)
        self._hover_anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        if self._original_geometry.isValid() and self._press_anim.state() != QPropertyAnimation.State.Running:
             self._hover_anim.stop()
             self._press_anim.stop()
             self._hover_anim.setStartValue(self.geometry())
             self._hover_anim.setEndValue(self._original_geometry)
             self._hover_anim.start()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if not self._original_geometry.isValid() or self._original_geometry.size() != self.size():
              self._original_geometry = self.geometry()

        self._press_anim.stop()
        self._hover_anim.stop()

        current_geo = self.geometry()
        target_width = int(self._original_geometry.width() * self._press_scale)
        target_height = int(self._original_geometry.height() * self._press_scale)

        target_x = current_geo.x() + (current_geo.width() - target_width) // 2
        target_y = current_geo.y() + (current_geo.height() - target_height) // 2

        target_geo = QRect(
            target_x,
            target_y,
            target_width,
            target_height
        )

        self._press_anim.setStartValue(current_geo)
        self._press_anim.setEndValue(target_geo)
        self._press_anim.start()
        super().mousePressEvent(event)

    # --- Corrected mouseReleaseEvent ---
    def mouseReleaseEvent(self, event):
        # Animate back to hover state if mouse is still over, else to original
        self._press_anim.stop()

        start_geo = self.geometry()
        end_geo = self._original_geometry

        # Corrected line: Use globalPosition() and then toPoint()
        if self.rect().contains(self.mapFromGlobal(event.globalPosition().toPoint())):
            # End in the hover state
            end_geo = QRect(
                self._original_geometry.x() - self._hover_offset // 2,
                self._original_geometry.y() - self._hover_offset // 2,
                self._original_geometry.width() + self._hover_offset,
                self._original_geometry.height() + self._hover_offset
            )
            end_geo.setX(max(0, end_geo.x()))

            self._hover_anim.setStartValue(start_geo)
            self._hover_anim.setEndValue(end_geo)
            self._hover_anim.start()

        else:
            # End in the original state (mouse released outside)
            self._hover_anim.setStartValue(start_geo)
            self._hover_anim.setEndValue(self._original_geometry)
            self._hover_anim.start()

        super().mouseReleaseEvent(event)

    def resizeEvent(self, event):
        if self._hover_anim.state() != QPropertyAnimation.State.Running and \
           self._press_anim.state() != QPropertyAnimation.State.Running:
             self._original_geometry = self.geometry()
        super().resizeEvent(event)

    def setChecked(self, checked):
        super().setChecked(checked)
        # Stylesheet handles visual change based on :checked state.

# ... (the rest of the SnapSnipUI class remains the same)

class SnapSnipUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🚀 Snap Snip Search - Dynamic UI 🚀")
        self.setGeometry(100, 100, 1200, 760)
        self.setStyleSheet(f"background-color: {COLOR_BACKGROUND};")

        self.current_active_button = None
        self.toolbar_buttons = {}
        self.current_transition_animation = None

        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.toolbar = self.create_toolbar()
        main_layout.addWidget(self.toolbar)

        self.stack = QStackedWidget()
        self.stack.setContentsMargins(0,0,0,0)
        self.views = self.create_views()

        for view_name, view_widget in self.views.items():
            view_widget.setObjectName(f"view_{view_name.replace(' ', '_')}")
            self.stack.addWidget(view_widget)

        main_layout.addWidget(self.stack, 1)
        self.setCentralWidget(main_widget)

        if self.toolbar_buttons:
            first_button_name = list(self.toolbar_buttons.keys())[0]
            first_button = self.toolbar_buttons[first_button_name]
            self.switch_view_instantly(first_button_name, first_button)

    def create_view_widget(self, title, emoji):
        view_container = QWidget()
        view_layout = QVBoxLayout(view_container)
        view_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        view_layout.setContentsMargins(40, 40, 40, 40)
        view_container.setStyleSheet(f"""
            QWidget {{
                background-color: {COLOR_SURFACE};
                border-radius: 10px;
            }}
        """)

        title_label = QLabel(f"<h1 style='color:{COLOR_PRIMARY_TEXT}; margin-bottom: 5px;'>{emoji} {title}</h1>")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        title_label.setWordWrap(True)
        title_label.setObjectName("viewTitleLabel")
        title_op_effect = QGraphicsOpacityEffect(title_label)
        title_label.setGraphicsEffect(title_op_effect)
        title_op_effect.setOpacity(1.0)

        content_label = QLabel(f"<p style='color:{COLOR_SECONDARY_TEXT}; font-size: 16px; font-weight: normal;'>"
                               f"Content for {title} will appear here. This area would contain the actual controls and information for this module.</p>")
        content_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        content_label.setWordWrap(True)
        content_label.setFont(QFont("Segoe UI", 11))
        content_label.setObjectName("viewContentLabel")
        content_op_effect = QGraphicsOpacityEffect(content_label)
        content_label.setGraphicsEffect(content_op_effect)
        content_op_effect.setOpacity(1.0)

        view_layout.addWidget(title_label)
        view_layout.addWidget(content_label)
        view_layout.addStretch(1)

        container_opacity_effect = QGraphicsOpacityEffect(view_container)
        view_container.setGraphicsEffect(container_opacity_effect)

        return view_container

    def create_views(self):
        view_data = [
            ("Snip and Analyze", "✂️"), ("Chat with AI", "💬"),
            ("Generate Image from Text", "🖼️"), ("Speak Instead of Typing", "🎙️"),
            ("Caption Snipped Image", "📝"),
            ("Run Object Detection on Snip", "🎯"),
            ("Extract Text from Snip (OCR)", "🔤"),
            ("Smart Suggestions from Snip", "💡"),
            ("Detect Inappropriate Content", "🚫"),
            ("Speak a Given Text with AI Voice", "🔊"),
            ("Voice Command to Ask AI", "🎤"),
            ("Visual Search with Snip (Google Lens)", "🔎")
        ]
        views = {}
        for title, emoji in view_data:
            views[title] = self.create_view_widget(title, emoji)

        views["Settings"] = self.create_view_widget("Settings", "⚙️")

        return views

    def create_toolbar(self):
        toolbar_container = QWidget()
        toolbar_container.setStyleSheet(f"""
            QWidget {{
                background-color: {COLOR_SURFACE};
                border-right: 1px solid {COLOR_BORDER};
            }}
        """)

        layout = QVBoxLayout(toolbar_container)
        layout.setContentsMargins(10, 15, 10, 15)
        layout.setSpacing(6)

        app_title_label = QLabel("Snap Snip AI")
        app_title_label.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        app_title_label.setStyleSheet(f"color: {COLOR_PRIMARY_TEXT}; padding: 10px 5px 15px 5px;")
        app_title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(app_title_label)

        modules = [
            ("Snip and Analyze", "✂️"), ("Chat with AI", "💬"),
            ("Generate Image from Text", "🖼️"), ("Speak Instead of Typing", "🎙️"),
            ("Caption Snipped Image", "📝"),
            ("Run Object Detection on Snip", "🎯"),
            ("Extract Text from Snip (OCR)", "🔤"),
            ("Smart Suggestions from Snip", "💡"),
            ("Detect Inappropriate Content", "🚫"),
            ("Speak a Given Text with AI Voice", "🔊"),
            ("Voice Command to Ask AI", "🎤"),
            ("Visual Search with Snip (Google Lens)", "🔎")
        ]

        for name, emoji in modules:
            btn = AnimatedButton()
            btn.setText(f"{emoji}  {name}")
            btn.setMinimumHeight(42)
            btn.setFont(QFont("Segoe UI", 11, QFont.Weight.Medium))
            btn.setIconSize(QSize(20, 20))
            btn.setCheckable(True)
            btn.setStyleSheet(f"""
                AnimatedButton {{
                    text-align: left;
                    padding: 10px 15px;
                    border-radius: 8px;
                    color: {COLOR_SECONDARY_TEXT};
                    border: none;
                    background-color: transparent;
                }}
                AnimatedButton:hover {{
                    color: {COLOR_PRIMARY_TEXT};
                }}
                AnimatedButton:checked {{
                    color: {COLOR_ACCENT_ACTIVE};
                    border-left: 3px solid {COLOR_ACCENT_ACTIVE};
                    font-weight: bold;
                    padding-left: 12px;
                }}
                 AnimatedButton:!checked {{
                    padding-left: 15px;
                    font-weight: medium;
                 }}
            """)
            btn.clicked.connect(lambda checked=False, n=name, b=btn: self.handle_button_click(n, b))
            layout.addWidget(btn)
            self.toolbar_buttons[name] = btn

        layout.addStretch(1)

        settings_btn = AnimatedButton()
        settings_btn.setText("⚙️  Settings")
        settings_btn.setMinimumHeight(42)
        settings_btn.setCheckable(True)
        settings_btn.setFont(QFont("Segoe UI", 11, QFont.Weight.Medium))
        settings_btn.setStyleSheet(f"""
             AnimatedButton {{ text-align: left; padding: 10px 15px; border-radius: 8px; color: {COLOR_SECONDARY_TEXT}; border: none; background-color: transparent;}}
             AnimatedButton:hover {{ color: {COLOR_PRIMARY_TEXT}; }}
             AnimatedButton:checked {{ color: {COLOR_ACCENT_ACTIVE}; border-left: 3px solid {COLOR_ACCENT_ACTIVE}; font-weight: bold; padding-left: 12px; }}
             AnimatedButton:!checked {{ padding-left: 15px; font-weight: medium; }}
        """)
        settings_btn.clicked.connect(lambda checked=False, n="Settings", b=settings_btn: self.handle_button_click(n,b))
        layout.addWidget(settings_btn)
        self.toolbar_buttons["Settings"] = settings_btn

        exit_btn = AnimatedButton()
        exit_btn.setText("🚪  Exit")
        exit_btn.setMinimumHeight(42)
        exit_btn.setFont(QFont("Segoe UI", 11, QFont.Weight.Medium))
        exit_btn.setStyleSheet(f"""
            AnimatedButton {{ text-align: left; padding: 10px 15px; border-radius: 8px; color: {COLOR_SECONDARY_TEXT}; border: none; background-color: transparent;}}
            AnimatedButton:hover {{ background-color: #FFE0E0; color: #D32F2F; }}
        """)
        exit_btn.clicked.connect(self.close)
        layout.addWidget(exit_btn)

        toolbar_container.setLayout(layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(toolbar_container)
        scroll.setMinimumWidth(280)
        scroll.setStyleSheet("border: none; background-color: transparent;")

        return scroll

    def handle_button_click(self, view_name, clicked_button):
        if self.current_transition_animation and self.current_transition_animation.state() == QPropertyAnimation.State.Running:
            self.current_transition_animation.stop()
            self.current_transition_animation = None

        if self.current_active_button == clicked_button:
             clicked_button.setChecked(True)
             return

        if self.current_active_button:
            self.current_active_button.setChecked(False)

        clicked_button.setChecked(True)
        self.current_active_button = clicked_button

        self.animate_view_switch(view_name)

    def switch_view_instantly(self, view_name, button_to_activate):
        if view_name in self.views:
             if self.current_active_button:
                 self.current_active_button.setChecked(False)

             button_to_activate.setChecked(True)
             self.current_active_button = button_to_activate

             target_index = list(self.views.keys()).index(view_name)
             self.stack.setCurrentIndex(target_index)

             widget = self.stack.widget(target_index)
             if widget:
                 if widget.graphicsEffect():
                      widget.graphicsEffect().setOpacity(1.0)
                 title = widget.findChild(QLabel, "viewTitleLabel")
                 content = widget.findChild(QLabel, "viewContentLabel")
                 if title and title.graphicsEffect(): title.graphicsEffect().setOpacity(1.0)
                 if content and content.graphicsEffect(): content.graphicsEffect().setOpacity(1.0)

    def animate_view_switch(self, view_name):
        if view_name not in self.views:
            print(f"Error: View '{view_name}' not found.")
            return

        target_index = list(self.views.keys()).index(view_name)
        current_index = self.stack.currentIndex()

        if target_index == current_index:
             return

        current_widget = self.stack.widget(current_index)
        next_widget = self.stack.widget(target_index)

        if not current_widget or not next_widget:
            self.stack.setCurrentIndex(target_index)
            return

        duration = 450 # ms
        slide_distance = 30 # pixels

        current_opacity_effect = current_widget.graphicsEffect()
        next_opacity_effect = next_widget.graphicsEffect()

        if not current_opacity_effect or not isinstance(current_opacity_effect, QGraphicsOpacityEffect):
             current_opacity_effect = QGraphicsOpacityEffect(current_widget)
             current_widget.setGraphicsEffect(current_opacity_effect)

        if not next_opacity_effect or not isinstance(next_opacity_effect, QGraphicsOpacityEffect):
             next_opacity_effect = QGraphicsOpacityEffect(next_widget)
             next_widget.setGraphicsEffect(next_opacity_effect)

        # Set the target index *before* starting the animation
        self.stack.setCurrentIndex(target_index)

        # Set initial state for next widget animation
        next_opacity_effect.setOpacity(0.0)
        # Position the next widget visually below its final position
        stack_rect = self.stack.currentWidget().geometry()
        next_widget.setGeometry(stack_rect.x(), stack_rect.y() + slide_distance, stack_rect.width(), stack_rect.height())


        # Outgoing widget animation (fade out) - animate the opacity effect
        anim_out_opacity = QPropertyAnimation(current_opacity_effect, b"opacity")
        anim_out_opacity.setDuration(int(duration * 0.6))
        anim_out_opacity.setStartValue(current_opacity_effect.opacity())
        anim_out_opacity.setEndValue(0.0)
        anim_out_opacity.setEasingCurve(QEasingCurve.Type.InQuad)

        # Incoming widget animation (slide up and fade in) - animate the opacity effect and geometry
        anim_in_opacity = QPropertyAnimation(next_opacity_effect, b"opacity")
        anim_in_opacity.setDuration(duration)
        anim_in_opacity.setStartValue(0.0)
        anim_in_opacity.setEndValue(1.0)
        anim_in_opacity.setEasingCurve(QEasingCurve.Type.OutQuad)

        anim_in_geometry = QPropertyAnimation(next_widget, b"geometry")
        anim_in_geometry.setDuration(duration)
        anim_in_geometry.setStartValue(next_widget.geometry())
        anim_in_geometry.setEndValue(stack_rect)
        anim_in_geometry.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.current_transition_animation = QParallelAnimationGroup(self)
        self.current_transition_animation.addAnimation(anim_out_opacity)
        self.current_transition_animation.addAnimation(anim_in_opacity)
        self.current_transition_animation.addAnimation(anim_in_geometry)

        def animation_finished():
            if current_widget:
                 if current_widget.graphicsEffect():
                     current_widget.graphicsEffect().setOpacity(1.0)

            if next_widget:
                 if next_widget.graphicsEffect():
                      next_widget.graphicsEffect().setOpacity(1.0)

            self.current_transition_animation = None

        self.current_transition_animation.finished.connect(animation_finished)

        self.current_transition_animation.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("SnapSnipAI")
    app.setOrganizationName("YourOrg")

    ui = SnapSnipUI()
    ui.show()
    sys.exit(app.exec())