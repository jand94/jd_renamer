"""Windows Explorer Kontextmenü-Integration."""

from __future__ import annotations

import sys
import winreg
from pathlib import Path

from jd_renamer.services.presets import PresetService, preset_menu_key


MENU_NAME = "JDRenamer"
MENU_LABEL = "JD Renamer öffnen"
PRESET_LABEL_PREFIX = "JD Renamer:"

# Alte Untermenü-Keys (wird bei register/unregister entfernt)
LEGACY_CASCADE_MENU = "JDRenamerPresets"

# %1 = zuverlässig pro markiertem Objekt (Mutex sammelt alles in einer Instanz)
REGISTRY_BASES = (
    (r"AllFilesystemObjects\shell", "single"),
    (r"Directory\shell", "single"),
    (r"Directory\Background\shell", "multi"),
)

LEGACY_KEYS = (
    r"*\shell\\" + MENU_NAME,
    r"AllFilesystemObjects\shell\\" + MENU_NAME,
    r"Directory\shell\\" + MENU_NAME,
    r"Directory\Background\shell\\" + MENU_NAME,
    r"AllFilesystemObjects\shell\\" + LEGACY_CASCADE_MENU,
    r"Directory\shell\\" + LEGACY_CASCADE_MENU,
    r"Directory\Background\shell\\" + LEGACY_CASCADE_MENU,
)


class ExplorerIntegration:
    HKCR = winreg.HKEY_CLASSES_ROOT

    def __init__(self, exe_path: Path | None = None, preset_service: PresetService | None = None) -> None:
        self._frozen = getattr(sys, "frozen", False)
        self._preset_service = preset_service or PresetService()
        if exe_path is not None:
            self.exe_path = exe_path
            self._use_module = False
            return
        if self._frozen:
            self.exe_path = Path(sys.executable)
            self._use_module = False
        else:
            self.exe_path = Path(sys.executable)
            self._use_module = True

    @staticmethod
    def preset_shell_key(preset_name: str) -> str:
        return f"{MENU_NAME}_{preset_menu_key(preset_name)}"

    @staticmethod
    def preset_shell_label(preset_name: str) -> str:
        return f"{PRESET_LABEL_PREFIX} {preset_name}"

    def _launch_command(self, *args: str) -> str:
        parts = [f'"{self.exe_path}"']
        if self._use_module:
            parts.extend(["-m", "jd_renamer"])
        parts.extend(args)
        return " ".join(parts)

    def _menu_icon_value(self) -> str:
        """Icon für Explorer-Kontextmenü (Registry-Wert 'Icon')."""
        if not self._use_module:
            return f'"{self.exe_path}",0'

        from jd_renamer.resources.branding import resources_dir

        for name in ("icon.ico", "icon.png"):
            candidate = resources_dir() / name
            if candidate.exists():
                return f'"{candidate}",0'
        return f'"{self.exe_path}",0'

    def register(self) -> None:
        self.unregister()
        icon = self._menu_icon_value()
        context_presets = self._preset_service.list_context_menu_presets()
        for base_path, mode in REGISTRY_BASES:
            placeholder = '"%1"' if mode == "single" else "%*"
            open_command = self._launch_command("--paths", placeholder)
            open_key = rf"{base_path}\{MENU_NAME}"
            self._register_flat_item(open_key, MENU_LABEL, icon, open_command)

            for preset in context_presets:
                preset_key = rf"{base_path}\{self.preset_shell_key(preset.name)}"
                preset_command = self._launch_command(
                    "--apply-preset",
                    f'"{preset.name}"',
                    "--paths",
                    placeholder,
                )
                self._register_flat_item(
                    preset_key,
                    self.preset_shell_label(preset.name),
                    icon,
                    preset_command,
                )

    def _register_flat_item(
        self, key_path: str, label: str, icon: str, command: str
    ) -> None:
        menu_key = winreg.CreateKey(self.HKCR, key_path)
        winreg.SetValueEx(menu_key, None, 0, winreg.REG_SZ, label)
        winreg.SetValueEx(menu_key, "Icon", 0, winreg.REG_SZ, icon)
        winreg.CloseKey(menu_key)

        cmd_key = winreg.CreateKey(self.HKCR, key_path + r"\command")
        winreg.SetValueEx(cmd_key, None, 0, winreg.REG_SZ, command)
        winreg.CloseKey(cmd_key)

    def unregister(self) -> None:
        for key_path in LEGACY_KEYS:
            self._delete_key_tree(key_path)
        for preset in self._preset_service.list_presets():
            shell_key = self.preset_shell_key(preset.name)
            for base_path, _ in REGISTRY_BASES:
                self._delete_key_tree(rf"{base_path}\{shell_key}")

    def _delete_key_tree(self, key_path: str) -> None:
        try:
            key = winreg.OpenKey(self.HKCR, key_path, 0, winreg.KEY_READ)
        except OSError:
            return
        try:
            while True:
                try:
                    sub_name = winreg.EnumKey(key, 0)
                except OSError:
                    break
                self._delete_key_tree(key_path + "\\" + sub_name)
        finally:
            winreg.CloseKey(key)

        try:
            winreg.DeleteKey(self.HKCR, key_path + r"\command")
        except OSError:
            pass
        try:
            winreg.DeleteKey(self.HKCR, key_path)
        except OSError:
            pass

    def is_registered(self) -> bool:
        try:
            winreg.OpenKey(self.HKCR, rf"AllFilesystemObjects\shell\{MENU_NAME}\command")
            return True
        except OSError:
            return False

    @staticmethod
    def parse_cli_paths(args: list[str]) -> list[str]:
        paths: list[str] = []
        i = 0
        while i < len(args):
            if args[i] == "--paths":
                i += 1
                while i < len(args) and not args[i].startswith("--"):
                    paths.append(args[i])
                    i += 1
            else:
                i += 1
        return paths

    @staticmethod
    def collect_launch_paths(argv: list[str]) -> list[str]:
        """Alle Pfade aus Explorer/CLI extrahieren."""
        skip_flags = {
            "--register-shell",
            "--unregister-shell",
            "--paths",
            "--apply-preset",
            "--dry-run",
        }
        paths = ExplorerIntegration.parse_cli_paths(argv)

        if not paths:
            for arg in argv:
                if arg in skip_flags or arg.startswith("--"):
                    continue
                cleaned = arg.strip('"')
                if not cleaned:
                    continue
                path = Path(cleaned)
                if path.exists():
                    paths.append(str(path.resolve()))

        seen: set[str] = set()
        unique: list[str] = []
        for path in paths:
            if path not in seen:
                seen.add(path)
                unique.append(path)
        return unique

    @staticmethod
    def refresh_context_menu() -> None:
        try:
            ExplorerIntegration().register()
        except OSError:
            pass
