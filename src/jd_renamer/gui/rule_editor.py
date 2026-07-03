"""Regel-Editor mit Hinzufügen, Entfernen und Umordnen."""

from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from jd_renamer.models.rule import (
    CaseMode,
    CaseRule,
    CharReplaceRule,
    CleanupMode,
    CleanupRule,
    DateRule,
    DateSource,
    MetadataRule,
    MetadataSource,
    NumberPosition,
    NumberingRule,
    PrefixRule,
    RemoveRule,
    Rule,
    SearchReplaceRule,
    SuffixRule,
    VariablesRule,
)

RULE_TYPES = {
    "Suchen/Ersetzen": "search_replace",
    "Groß/Kleinschreibung": "case",
    "Entfernen": "remove",
    "Zeichen ersetzen": "char_replace",
    "Präfix": "prefix",
    "Suffix": "suffix",
    "Nummerierung": "numbering",
    "Datum": "date",
    "Metadaten": "metadata",
    "Zeichenbereinigung": "cleanup",
    "Variablen": "variables",
}


class RuleEditor(QWidget):
    rules_changed = Signal(list)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._rules: list[Rule] = []
        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(150)
        self._debounce.timeout.connect(self._emit_rules)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Regeln"))

        btn_row = QHBoxLayout()
        self._type_combo = QComboBox()
        self._type_combo.addItems(RULE_TYPES.keys())
        add_btn = QPushButton("Hinzufügen")
        add_btn.clicked.connect(self._add_rule)
        rem_btn = QPushButton("Entfernen")
        rem_btn.clicked.connect(self._remove_rule)
        up_btn = QPushButton("↑")
        up_btn.setFixedWidth(32)
        up_btn.clicked.connect(lambda: self._move_rule(-1))
        down_btn = QPushButton("↓")
        down_btn.setFixedWidth(32)
        down_btn.clicked.connect(lambda: self._move_rule(1))
        btn_row.addWidget(self._type_combo)
        btn_row.addWidget(add_btn)
        btn_row.addWidget(rem_btn)
        btn_row.addWidget(up_btn)
        btn_row.addWidget(down_btn)
        layout.addLayout(btn_row)

        self._list = QListWidget()
        self._list.currentRowChanged.connect(self._show_rule_details)
        layout.addWidget(self._list, stretch=1)

        self._detail_group = QGroupBox("Regeldetails")
        self._detail_layout = QFormLayout(self._detail_group)
        layout.addWidget(self._detail_group)

    def _create_default_rule(self, rule_type: str) -> Rule:
        if rule_type == "search_replace":
            return SearchReplaceRule()
        if rule_type == "case":
            return CaseRule(mode=CaseMode.LOWER)
        if rule_type == "remove":
            return RemoveRule()
        if rule_type == "char_replace":
            return CharReplaceRule()
        if rule_type == "prefix":
            return PrefixRule(text="")
        if rule_type == "suffix":
            return SuffixRule(text="")
        if rule_type == "numbering":
            return NumberingRule()
        if rule_type == "date":
            return DateRule()
        if rule_type == "metadata":
            return MetadataRule()
        if rule_type == "cleanup":
            return CleanupRule()
        return VariablesRule()

    def _add_rule(self) -> None:
        label = self._type_combo.currentText()
        rule_type = RULE_TYPES[label]
        rule = self._create_default_rule(rule_type)
        self._rules.append(rule)
        self._list.addItem(label)
        self._list.setCurrentRow(len(self._rules) - 1)
        self._schedule_emit()

    def _remove_rule(self) -> None:
        row = self._list.currentRow()
        if row >= 0:
            self._rules.pop(row)
            self._list.takeItem(row)
            self._clear_details()
            self._schedule_emit()

    def _move_rule(self, delta: int) -> None:
        row = self._list.currentRow()
        new_row = row + delta
        if 0 <= row < len(self._rules) and 0 <= new_row < len(self._rules):
            self._rules[row], self._rules[new_row] = self._rules[new_row], self._rules[row]
            item = self._list.takeItem(row)
            self._list.insertItem(new_row, item)
            self._list.setCurrentRow(new_row)
            self._schedule_emit()

    def _clear_details(self) -> None:
        while self._detail_layout.rowCount():
            self._detail_layout.removeRow(0)

    def _show_rule_details(self, row: int) -> None:
        self._clear_details()
        if row < 0 or row >= len(self._rules):
            return
        rule = self._rules[row]
        self._build_detail_fields(rule, row)

    def _build_detail_fields(self, rule: Rule, row: int) -> None:
        def schedule():
            self._schedule_emit()

        if isinstance(rule, SearchReplaceRule):
            search = QLineEdit(rule.search)
            replace = QLineEdit(rule.replace)
            search.textChanged.connect(lambda t: (setattr(rule, "search", t), schedule()))
            replace.textChanged.connect(lambda t: (setattr(rule, "replace", t), schedule()))
            self._detail_layout.addRow("Suchen:", search)
            self._detail_layout.addRow("Ersetzen:", replace)
        elif isinstance(rule, CaseRule):
            combo = QComboBox()
            combo.addItems(["upper", "lower", "title", "capitalize"])
            combo.setCurrentText(rule.mode.value)
            combo.currentTextChanged.connect(
                lambda t: (setattr(rule, "mode", CaseMode(t)), schedule())
            )
            self._detail_layout.addRow("Modus:", combo)
        elif isinstance(rule, PrefixRule):
            edit = QLineEdit(rule.text)
            edit.textChanged.connect(lambda t: (setattr(rule, "text", t), schedule()))
            self._detail_layout.addRow("Präfix:", edit)
        elif isinstance(rule, SuffixRule):
            edit = QLineEdit(rule.text)
            edit.textChanged.connect(lambda t: (setattr(rule, "text", t), schedule()))
            self._detail_layout.addRow("Suffix:", edit)
        elif isinstance(rule, NumberingRule):
            start = QSpinBox()
            start.setRange(0, 999999)
            start.setValue(rule.start)
            start.valueChanged.connect(lambda v: (setattr(rule, "start", v), schedule()))
            padding = QSpinBox()
            padding.setRange(1, 10)
            padding.setValue(rule.padding)
            padding.valueChanged.connect(lambda v: (setattr(rule, "padding", v), schedule()))
            self._detail_layout.addRow("Startwert:", start)
            self._detail_layout.addRow("Padding:", padding)
        elif isinstance(rule, DateRule):
            fmt = QLineEdit(rule.format)
            fmt.textChanged.connect(lambda t: (setattr(rule, "format", t), schedule()))
            self._detail_layout.addRow("Format:", fmt)
        elif isinstance(rule, VariablesRule):
            edit = QLineEdit(rule.template)
            edit.textChanged.connect(lambda t: (setattr(rule, "template", t), schedule()))
            self._detail_layout.addRow("Vorlage:", edit)
        elif isinstance(rule, RemoveRule):
            edit = QLineEdit(rule.text)
            edit.textChanged.connect(lambda t: (setattr(rule, "text", t), schedule()))
            self._detail_layout.addRow("Text:", edit)
        elif isinstance(rule, CharReplaceRule):
            old = QLineEdit(rule.old_char)
            new = QLineEdit(rule.new_char)
            old.textChanged.connect(lambda t: (setattr(rule, "old_char", t), schedule()))
            new.textChanged.connect(lambda t: (setattr(rule, "new_char", t), schedule()))
            self._detail_layout.addRow("Alt:", old)
            self._detail_layout.addRow("Neu:", new)
        elif isinstance(rule, MetadataRule):
            combo = QComboBox()
            combo.addItems([s.value for s in MetadataSource])
            combo.setCurrentText(rule.source.value)
            combo.currentTextChanged.connect(
                lambda t: (setattr(rule, "source", MetadataSource(t)), schedule())
            )
            self._detail_layout.addRow("Quelle:", combo)
        elif isinstance(rule, CleanupRule):
            self._detail_layout.addRow("Modi:", QLabel("Ungültige Zeichen, Leerzeichen"))

    def _schedule_emit(self) -> None:
        self._debounce.start()

    def _emit_rules(self) -> None:
        self.rules_changed.emit(list(self._rules))

    def set_rules(self, rules: list[Rule]) -> None:
        self._rules = list(rules)
        self._list.clear()
        type_labels = {v: k for k, v in RULE_TYPES.items()}
        for rule in self._rules:
            self._list.addItem(type_labels.get(rule.type, rule.type))
        if self._rules:
            self._list.setCurrentRow(0)

    def rules(self) -> list[Rule]:
        return list(self._rules)
