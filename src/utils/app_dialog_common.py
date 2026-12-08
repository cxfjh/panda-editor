from src.utils import theme


# 各类提示图标使用的字符与颜色键
_ICON_GLYPH = { "info": ("ℹ️", "accent"), "warning": ("⚠️", "brace_bad"), "error": ("❌", "brace_bad"), "question": ("❓", "accent") }


def _dialog_style(dark_mode: bool) -> str:
    """
    生成弹窗整体样式

    Args:
        dark_mode: True 为暗夜模式, False 为浅色模式

    Returns:
        可直接设置到弹窗的样式表
    """
    c = theme.colors(dark_mode)
    return f"""
            QDialog {{
                background-color: {c["panel_bg"]};
                border: 1px solid {c["border_strong"]};
            }}
            QWidget#DialogTitleBar {{
                background-color: {c["menu_bg"]};
                border-bottom: 1px solid {c["border"]};
            }}
            QLabel#DialogTitleLabel {{
                color: {c["fg_strong"]};
                font-size: 14px;
            }}
            QPushButton#DialogCloseButton {{
                background-color: transparent;
                color: {c["fg"]};
                border: none;
                border-radius: 5px;
                font-size: 14px;
            }}
            QPushButton#DialogCloseButton:hover {{
                background-color: {c["danger_hover"]};
                color: #FFFFFF;
            }}
            QLabel#DialogText {{
                color: {c["fg"]};
                font-size: 13px;
            }}
            QLineEdit {{
                background-color: {c["input_bg"]};
                color: {c["fg"]};
                border: 1px solid {c["border"]};
                border-radius: 4px;
                padding: 6px 8px;
                font-size: 13px;
            }}
            QLineEdit:focus {{
                border-color: {c["accent"]};
            }}
            QListWidget {{
                background-color: {c["input_bg"]};
                color: {c["fg"]};
                border: 1px solid {c["border"]};
                border-radius: 4px;
                padding: 4px;
                font-size: 13px;
                outline: none;
            }}
            QListWidget::item {{
                padding: 7px 8px;
                border-radius: 4px;
            }}
            QListWidget::item:selected {{
                background-color: {c["accent"]};
                color: #FFFFFF;
            }}
            QPushButton {{
                background-color: {c["menu_bg"]};
                color: {c["fg"]};
                border: 1px solid {c["border"]};
                border-radius: 6px;
                padding: 6px 18px;
                font-size: 13px;
                min-width: 68px;
            }}
            QPushButton:hover {{
                background-color: {c["hover"]};
                border-color: {c["border_strong"]};
                color: {c["fg_strong"]};
            }}
            QPushButton:default {{
                background-color: {c["accent"]};
                color: #FFFFFF;
                border: none;
            }}
            QPushButton:default:hover {{
                background-color: #6BAEEF;
            }}
        """
