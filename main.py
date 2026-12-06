"""Interface gráfica minimalista (CustomTkinter) da Calculadora CRG - UFPA."""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Callable
import unicodedata

import customtkinter as ctk

from calculator import (
    calcular_cr_semestre,
    calcular_crg,
    formatar_cr,
    formatar_crg,
)
from curriculum_data import (
    COURSE_KEYS,
    COURSES,
    PET_SPECIES_KEYS,
    get_curriculum_catalog,
)
from pet_system import PET_SPECIES, PetStatus, avaliar_pet, obter_sprite_pet
from storage import StateManager, is_extra_semester

FONT_FAMILY = "Segoe UI"

CONCEITO_OPTIONS: list[str] = ["—", "EXC", "BOM", "REG", "INS"]

CONCEITO_TO_DISPLAY: dict[str, str] = {
    "PENDENTE": "—",
    "EXC": "EXC",
    "E": "EXC",
    "BOM": "BOM",
    "B": "BOM",
    "REG": "REG",
    "R": "REG",
    "INS": "INS",
    "I": "INS",
    "INSUFICIENTE": "INS",
}

DISPLAY_TO_CONCEITO: dict[str, str] = {
    "—": "PENDENTE",
    "EXC": "EXC",
    "BOM": "BOM",
    "REG": "REG",
    "INS": "INS",
}

APPROVED_CONCEITOS: set[str] = {"EXC", "E", "BOM", "B", "REG", "R"}
INS_CONCEITOS: set[str] = {"INS", "I", "INSUFICIENTE"}

TAB_GRADE = "Disciplina da Grade"
TAB_OPTATIVA = "Optativa"

HUMOR_COLORS: dict[str, tuple[str, str]] = {
    "radiante": ("#D97706", "#FACC15"),
    "saudavel": ("#059669", "#34D399"),
    "dormindo": ("#6B7280", "#9CA3AF"),
    "cansado": ("#EA580C", "#FB923C"),
    "triste": ("#2563EB", "#60A5FA"),
}

COLORS: dict[str, tuple[str, str]] = {
    "bg": ("#F5F6F8", "#111318"),
    "surface": ("#FFFFFF", "#1A1D24"),
    "surface_alt": ("#EEF1F5", "#232732"),
    "surface_hover": ("#E5E9F0", "#2C3140"),
    "border": ("#E2E6ED", "#2A2F3D"),
    "text": ("#111827", "#F3F4F6"),
    "text_muted": ("#6B7280", "#9CA3AF"),
    "accent": ("#2563EB", "#3B82F6"),
    "accent_hover": ("#1D4ED8", "#2563EB"),
    "accent_soft": ("#EFF6FF", "#1E293B"),
    "accent_text": ("#1D4ED8", "#93C5FD"),
    "danger": ("#DC2626", "#EF4444"),
    "danger_soft": ("#FEE2E2", "#3B1D22"),
    "danger_hover": ("#FEE2E2", "#3B1D22"),
    "warning_soft": ("#FEF3C7", "#2B2212"),
    "warning_text": ("#B45309", "#FCD34D"),
    "seg_bg": ("#E5E7EB", "#262B36"),
    "seg_selected": ("#BFDBFE", "#2563EB"),
    "seg_selected_hover": ("#93C5FD", "#1D4ED8"),
    "seg_unselected": ("#E5E7EB", "#262B36"),
    "seg_unselected_hover": ("#D1D5DB", "#323846"),
}


def _semester_sort_key(key: str) -> tuple[int, int | str]:
    """Ordena chaves numéricas de semestre antes de eventuais chaves textuais."""
    key_str = str(key)
    return (0, int(key_str)) if key_str.isdigit() else (1, key_str)


def _format_semester_short(key: str) -> str:
    """Formata o rótulo curto de semestre para a barra lateral."""
    key_str = str(key)
    return f"{key_str}º Sem" if key_str.isdigit() else key_str


def _format_semester_title(key: str) -> str:
    """Formata o título do período para a área principal."""
    key_str = str(key)
    return f"{key_str}º Período" if key_str.isdigit() else f"Período {key_str}"


def _conceito_to_display(conceito: str | None) -> str:
    """Converte um conceito armazenado para o rótulo exibido no seletor."""
    if not isinstance(conceito, str):
        return "—"
    return CONCEITO_TO_DISPLAY.get(conceito.strip().upper(), "—")


def _normalize_search_text(text: str) -> str:
    """Normaliza texto para busca sem acentos e insensível a maiúsculas."""
    decomposed = unicodedata.normalize("NFKD", str(text))
    ascii_text = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(ascii_text.lower().split())


def _is_widget_or_descendant(widget: object, ancestor: object) -> bool:
    """Verifica se um widget Tkinter é o próprio ancestral ou descendente dele."""
    curr = widget
    while curr is not None:
        if curr is ancestor:
            return True
        curr = getattr(curr, "master", None)
    return False


def _center_toplevel(window: ctk.CTkToplevel, parent: ctk.CTk, width: int, height: int) -> None:
    """Centraliza uma janela modal em relação à janela principal."""
    parent.update_idletasks()
    px = parent.winfo_rootx()
    py = parent.winfo_rooty()
    pw = parent.winfo_width()
    ph = parent.winfo_height()
    x = max(0, px + (pw - width) // 2)
    y = max(0, py + (ph - height) // 2)
    window.geometry(f"{width}x{height}+{x}+{y}")


def _get_surface_alt_hex(tema: str | None = None) -> str:
    """Retorna a cor hexadecimal única de fundo para Canvas no tema atual."""
    mode = (tema or ctk.get_appearance_mode()).strip().lower()
    return "#EEF1F5" if mode == "light" else "#232732"


def _get_accent_soft_hex(tema: str | None = None) -> str:
    """Retorna a cor hexadecimal única de seleção suave para Canvas no tema atual."""
    mode = (tema or ctk.get_appearance_mode()).strip().lower()
    return "#EFF6FF" if mode == "light" else "#1E293B"


def _draw_pixel_sprite(
    canvas: tk.Canvas,
    especie: str,
    estagio: int,
    humor_key: str,
    frame: int,
    pixel_size: int = 4,
) -> None:
    """Desenha um sprite 16x16 8-bit em um tkinter.Canvas."""
    canvas.delete("all")
    grid, palette = obter_sprite_pet(especie, estagio, humor_key, frame=frame)
    ps = int(pixel_size)
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            color = palette.get(ch)
            if color:
                canvas.create_rectangle(
                    c * ps,
                    r * ps,
                    (c + 1) * ps,
                    (r + 1) * ps,
                    fill=color,
                    outline="",
                )


class HoverTooltip:
    """Tooltip flutuante discreto ativado após 450ms de hover."""

    DELAY_MS = 450

    def __init__(self, widget: tk.Misc, text_or_fn: str | Callable[[], str]) -> None:
        self.widget = widget
        self._text_or_fn = text_or_fn
        self._after_id: str | None = None
        self._tip_window: tk.Toplevel | None = None
        self._last_x = 0
        self._last_y = 0

        self._bind_tree(widget)
        self._safe_bind(widget, "<Destroy>", self._on_destroy)

    @staticmethod
    def _safe_bind(target: tk.Misc, sequence: str, func: Callable[[tk.Event], None]) -> None:
        try:
            target.bind(sequence, func, add="+")
        except NotImplementedError:
            tk.Misc.bind(target, sequence, func, add="+")

    def _bind_tree(self, target: tk.Misc) -> None:
        self._safe_bind(target, "<Enter>", self._on_enter)
        self._safe_bind(target, "<Motion>", self._on_motion)
        self._safe_bind(target, "<Leave>", self._on_leave)
        self._safe_bind(target, "<ButtonPress>", self._on_press)
        for child in target.winfo_children():
            self._bind_tree(child)

    def _on_enter(self, event: tk.Event) -> None:
        self._last_x = event.x_root
        self._last_y = event.y_root
        if self._tip_window is None and self._after_id is None:
            try:
                self._after_id = self.widget.after(self.DELAY_MS, self._show)
            except Exception:
                self._after_id = None

    def _on_motion(self, event: tk.Event) -> None:
        self._last_x = event.x_root
        self._last_y = event.y_root

    def _on_leave(self, event: tk.Event) -> None:
        try:
            hovered = self.widget.winfo_containing(event.x_root, event.y_root)
        except Exception:
            hovered = None
        if hovered is not None and _is_widget_or_descendant(hovered, self.widget):
            return
        self.hide()

    def _on_press(self, _event: tk.Event) -> None:
        self.hide()

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self.widget:
            self.hide()

    def _cancel_timer(self) -> None:
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

    def hide(self) -> None:
        """Cancela agendamento pendente e fecha a janela de tooltip."""
        self._cancel_timer()
        if self._tip_window is not None:
            try:
                self._tip_window.destroy()
            except Exception:
                pass
            self._tip_window = None

    def _show(self) -> None:
        self._after_id = None
        try:
            if not self.widget.winfo_exists():
                return
        except Exception:
            return

        text = self._text_or_fn() if callable(self._text_or_fn) else str(self._text_or_fn)
        text = text.strip()
        if not text:
            return

        is_dark = ctk.get_appearance_mode().strip().lower() == "dark"
        bg_hex = "#1F2430" if is_dark else "#111827"
        fg_hex = "#F3F4F6" if is_dark else "#F9FAFB"
        border_hex = "#3B4252" if is_dark else "#374151"

        tip = tk.Toplevel(self.widget)
        tip.overrideredirect(True)
        try:
            tip.attributes("-topmost", True)
        except Exception:
            pass
        tip.configure(bg=border_hex, padx=1, pady=1)

        label = tk.Label(
            tip,
            text=text,
            justify="left",
            wraplength=260,
            bg=bg_hex,
            fg=fg_hex,
            font=(FONT_FAMILY, 9),
            padx=8,
            pady=5,
        )
        label.pack()

        tip.update_idletasks()
        tw = tip.winfo_reqwidth()
        th = tip.winfo_reqheight()
        sw = tip.winfo_screenwidth()
        sh = tip.winfo_screenheight()

        x = self._last_x + 14
        y = self._last_y + 18
        if x + tw > sw - 8:
            x = max(8, self._last_x - tw - 10)
        if y + th > sh - 8:
            y = max(8, self._last_y - th - 10)

        tip.geometry(f"+{x}+{y}")
        self._tip_window = tip


class AddDisciplineModal(ctk.CTkToplevel):
    """Modal unificado para adicionar disciplina da grade oficial ou optativa."""

    def __init__(self, parent: CRGApp, semestre: str) -> None:
        super().__init__(parent)
        self.parent_app = parent
        self.semestre = str(semestre)
        self.created = False

        self.selected_catalog_key: str | None = None
        self.catalog_rows: list[dict] = []

        self.title("Adicionar Disciplina")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["surface"])
        self.transient(parent)

        self._build_ui()
        _center_toplevel(self, parent, 540, 560)
        self.grab_set()
        self.search_entry.focus_set()
        self.bind("<Escape>", lambda _e: self.destroy())

    def _compute_catalog_items(self) -> list[dict]:
        """Calcula situação atual e ordena o catálogo para exibição no modal."""
        semestres = self.parent_app.state_manager.active_state.get("semestres", {})
        instances_by_key: dict[str, list[str]] = {}
        for lista in semestres.values():
            for disc in lista:
                key = str(disc.get("catalogo_key") or "").strip()
                if key:
                    conceito = str(disc.get("conceito") or "").strip().upper()
                    instances_by_key.setdefault(key, []).append(conceito)

        items: list[dict] = []
        for idx, entry in enumerate(
            get_curriculum_catalog(self.parent_app.state_manager.active_course_key)
        ):
            key = entry["catalogo_key"]
            conceitos = instances_by_key.get(key, [])
            if not conceitos:
                status_tag = "[Não alocada]"
                priority = 1
            else:
                has_ins = any(c in INS_CONCEITOS for c in conceitos)
                has_approved = any(c in APPROVED_CONCEITOS for c in conceitos)
                if has_ins and not has_approved:
                    status_tag = "[Reprovada - INS]"
                    priority = 0
                else:
                    status_tag = "[Na grade]"
                    priority = 2

            items.append(
                {
                    "catalogo_key": key,
                    "nome": entry["nome"],
                    "ch": int(entry["ch"]),
                    "status_tag": status_tag,
                    "priority": priority,
                    "order_idx": idx,
                    "norm_name": _normalize_search_text(entry["nome"]),
                }
            )

        items.sort(key=lambda item: (item["priority"], item["order_idx"]))
        return items

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=22, pady=18)

        ctk.CTkLabel(
            container,
            text=f"Adicionar Disciplina — {_format_semester_title(self.semestre)}",
            font=(FONT_FAMILY, 15, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x", pady=(0, 12))

        self.tab_seg = ctk.CTkSegmentedButton(
            container,
            values=[TAB_GRADE, TAB_OPTATIVA],
            height=34,
            corner_radius=6,
            fg_color=COLORS["seg_bg"],
            selected_color=COLORS["seg_selected"],
            selected_hover_color=COLORS["seg_selected_hover"],
            unselected_color=COLORS["seg_unselected"],
            unselected_hover_color=COLORS["seg_unselected_hover"],
            text_color=COLORS["text"],
            font=(FONT_FAMILY, 12, "bold"),
            command=self._on_tab_change,
        )
        self.tab_seg.set(TAB_GRADE)
        self.tab_seg.pack(fill="x", pady=(0, 14))

        self.body_frame = ctk.CTkFrame(container, fg_color="transparent")
        self.body_frame.pack(fill="both", expand=True)

        self.grade_frame = ctk.CTkFrame(self.body_frame, fg_color="transparent")
        self.optativa_frame = ctk.CTkFrame(self.body_frame, fg_color="transparent")

        self._build_grade_tab(self.grade_frame)
        self._build_optativa_tab(self.optativa_frame)

        self.grade_frame.pack(fill="both", expand=True)

        self.error_label = ctk.CTkLabel(
            container,
            text="",
            font=(FONT_FAMILY, 11),
            text_color=COLORS["danger"],
            anchor="w",
        )
        self.error_label.pack(fill="x", pady=(8, 8))

        actions = ctk.CTkFrame(container, fg_color="transparent")
        actions.pack(fill="x", side="bottom")

        ctk.CTkButton(
            actions,
            text="Cancelar",
            width=96,
            height=34,
            corner_radius=6,
            fg_color=COLORS["surface_alt"],
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text"],
            font=(FONT_FAMILY, 12),
            command=self.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            actions,
            text="Adicionar",
            width=116,
            height=34,
            corner_radius=6,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=(FONT_FAMILY, 12, "bold"),
            command=self._on_confirm,
        ).pack(side="right")

    def _build_grade_tab(self, parent: ctk.CTkFrame) -> None:
        self.search_var = ctk.StringVar()
        self.search_entry = ctk.CTkEntry(
            parent,
            textvariable=self.search_var,
            height=34,
            corner_radius=6,
            border_width=1,
            border_color=COLORS["border"],
            fg_color=COLORS["bg"],
            text_color=COLORS["text"],
            font=(FONT_FAMILY, 13),
            placeholder_text="Buscar disciplina da grade pelo nome...",
        )
        self.search_entry.pack(fill="x", pady=(0, 10))
        self.search_var.trace_add("write", lambda *_args: self._filter_catalog_rows())

        self.catalog_scroll = ctk.CTkScrollableFrame(
            parent,
            fg_color=COLORS["bg"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.catalog_scroll.pack(fill="both", expand=True, pady=(0, 12))
        self.catalog_scroll.grid_columnconfigure(0, weight=1)

        self.empty_search_label = ctk.CTkLabel(
            self.catalog_scroll,
            text="Nenhuma disciplina encontrada para esta busca.",
            font=(FONT_FAMILY, 12),
            text_color=COLORS["text_muted"],
        )

        items = self._compute_catalog_items()
        for item in items:
            row_frame = ctk.CTkFrame(
                self.catalog_scroll,
                fg_color=COLORS["surface"],
                corner_radius=6,
                border_width=1,
                border_color=COLORS["border"],
                cursor="hand2",
            )
            row_frame.grid_columnconfigure(0, weight=1)
            row_frame.grid_columnconfigure(1, weight=0)
            row_frame.grid_columnconfigure(2, weight=0)

            name_lbl = ctk.CTkLabel(
                row_frame,
                text=item["nome"],
                font=(FONT_FAMILY, 12, "bold"),
                text_color=COLORS["text"],
                anchor="w",
                justify="left",
                wraplength=255,
                cursor="hand2",
            )
            name_lbl.grid(row=0, column=0, sticky="w", padx=(10, 6), pady=8)

            tag = item["status_tag"]
            if tag == "[Reprovada - INS]":
                tag_fg = COLORS["danger_soft"]
                tag_tc = COLORS["danger"]
            elif tag == "[Não alocada]":
                tag_fg = COLORS["warning_soft"]
                tag_tc = COLORS["warning_text"]
            else:
                tag_fg = COLORS["surface_alt"]
                tag_tc = COLORS["text_muted"]

            tag_lbl = ctk.CTkLabel(
                row_frame,
                text=tag,
                font=(FONT_FAMILY, 10, "bold"),
                text_color=tag_tc,
                fg_color=tag_fg,
                corner_radius=4,
                padx=6,
                pady=2,
                cursor="hand2",
            )
            tag_lbl.grid(row=0, column=1, sticky="e", padx=(0, 6), pady=8)

            ch_lbl = ctk.CTkLabel(
                row_frame,
                text=f"{item['ch']}h",
                font=(FONT_FAMILY, 11, "bold"),
                text_color=COLORS["text_muted"],
                fg_color=COLORS["surface_alt"],
                corner_radius=4,
                width=42,
                height=24,
                cursor="hand2",
            )
            ch_lbl.grid(row=0, column=2, sticky="e", padx=(0, 10), pady=8)

            key = item["catalogo_key"]
            for widget in (row_frame, name_lbl, tag_lbl, ch_lbl):
                widget.bind("<Button-1>", lambda _e, k=key: self._on_select_catalog_item(k))

            self.catalog_rows.append(
                {
                    "key": key,
                    "norm_name": item["norm_name"],
                    "frame": row_frame,
                    "name_lbl": name_lbl,
                }
            )

        self._filter_catalog_rows()

        ctk.CTkLabel(
            parent,
            text="Conceito Inicial",
            font=(FONT_FAMILY, 12, "bold"),
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.grade_conceito_seg = ctk.CTkSegmentedButton(
            parent,
            values=CONCEITO_OPTIONS,
            height=32,
            corner_radius=6,
            fg_color=COLORS["seg_bg"],
            selected_color=COLORS["seg_selected"],
            selected_hover_color=COLORS["seg_selected_hover"],
            unselected_color=COLORS["seg_unselected"],
            unselected_hover_color=COLORS["seg_unselected_hover"],
            text_color=COLORS["text"],
            font=(FONT_FAMILY, 12, "bold"),
        )
        self.grade_conceito_seg.set("—")
        self.grade_conceito_seg.pack(fill="x")

    def _build_optativa_tab(self, parent: ctk.CTkFrame) -> None:
        ctk.CTkLabel(
            parent,
            text="Nome da Disciplina *",
            font=(FONT_FAMILY, 12, "bold"),
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", pady=(4, 6))

        self.nome_var = ctk.StringVar()
        self.nome_entry = ctk.CTkEntry(
            parent,
            textvariable=self.nome_var,
            height=36,
            corner_radius=6,
            border_width=1,
            border_color=COLORS["border"],
            fg_color=COLORS["bg"],
            text_color=COLORS["text"],
            font=(FONT_FAMILY, 13),
            placeholder_text="Ex: Tópicos Especiais em Redes",
        )
        self.nome_entry.pack(fill="x", pady=(0, 16))

        ctk.CTkLabel(
            parent,
            text="Carga Horária (horas) *",
            font=(FONT_FAMILY, 12, "bold"),
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        ch_row = ctk.CTkFrame(parent, fg_color="transparent")
        ch_row.pack(fill="x", pady=(0, 16))

        self.ch_var = ctk.StringVar(value="60")
        for valor in (30, 60, 90):
            ctk.CTkButton(
                ch_row,
                text=f"{valor}h",
                width=64,
                height=34,
                corner_radius=6,
                fg_color=COLORS["surface_alt"],
                hover_color=COLORS["surface_hover"],
                text_color=COLORS["text"],
                font=(FONT_FAMILY, 12, "bold"),
                command=lambda v=valor: self.ch_var.set(str(v)),
            ).pack(side="left", padx=(0, 8))

        ctk.CTkEntry(
            ch_row,
            textvariable=self.ch_var,
            height=34,
            corner_radius=6,
            border_width=1,
            border_color=COLORS["border"],
            fg_color=COLORS["bg"],
            text_color=COLORS["text"],
            font=(FONT_FAMILY, 13),
            placeholder_text="Custom",
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            parent,
            text="Conceito Inicial",
            font=(FONT_FAMILY, 12, "bold"),
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.opt_conceito_seg = ctk.CTkSegmentedButton(
            parent,
            values=CONCEITO_OPTIONS,
            height=32,
            corner_radius=6,
            fg_color=COLORS["seg_bg"],
            selected_color=COLORS["seg_selected"],
            selected_hover_color=COLORS["seg_selected_hover"],
            unselected_color=COLORS["seg_unselected"],
            unselected_hover_color=COLORS["seg_unselected_hover"],
            text_color=COLORS["text"],
            font=(FONT_FAMILY, 12, "bold"),
        )
        self.opt_conceito_seg.set("—")
        self.opt_conceito_seg.pack(fill="x")

    def _filter_catalog_rows(self) -> None:
        query = _normalize_search_text(self.search_var.get())
        visible_idx = 0
        for row in self.catalog_rows:
            if not query or query in row["norm_name"]:
                row["frame"].grid(row=visible_idx, column=0, sticky="ew", padx=4, pady=3)
                visible_idx += 1
            else:
                row["frame"].grid_remove()

        if visible_idx == 0:
            self.empty_search_label.grid(row=0, column=0, pady=24, padx=12)
        else:
            self.empty_search_label.grid_remove()

        try:
            self.catalog_scroll._parent_canvas.yview_moveto(0)
        except Exception:
            pass

    def _on_select_catalog_item(self, catalogo_key: str) -> None:
        self.selected_catalog_key = catalogo_key
        self.error_label.configure(text="")
        for row in self.catalog_rows:
            is_selected = row["key"] == catalogo_key
            row["frame"].configure(
                fg_color=COLORS["accent_soft"] if is_selected else COLORS["surface"],
                border_color=COLORS["accent"] if is_selected else COLORS["border"],
            )
            row["name_lbl"].configure(
                text_color=COLORS["accent_text"] if is_selected else COLORS["text"],
            )

    def _on_tab_change(self, tab_name: str) -> None:
        self.error_label.configure(text="")
        if tab_name == TAB_GRADE:
            self.optativa_frame.pack_forget()
            self.grade_frame.pack(fill="both", expand=True)
            self.search_entry.focus_set()
        else:
            self.grade_frame.pack_forget()
            self.optativa_frame.pack(fill="both", expand=True)
            self.nome_entry.focus_set()

    def _on_confirm(self) -> None:
        if self.tab_seg.get() == TAB_GRADE:
            if not self.selected_catalog_key:
                self.error_label.configure(text="Selecione uma disciplina da grade para adicionar.")
                return
            conceito = DISPLAY_TO_CONCEITO.get(self.grade_conceito_seg.get(), "PENDENTE")
            self.parent_app.state_manager.add_catalog_discipline(
                semestre=self.semestre,
                catalogo_key=self.selected_catalog_key,
                conceito=conceito,
            )
            self.created = True
            self.destroy()
            return

        nome = self.nome_var.get().strip()
        if not nome:
            self.error_label.configure(text="Informe o nome da disciplina optativa.")
            return

        raw_ch = self.ch_var.get().strip()
        try:
            ch = int(raw_ch)
            if ch <= 0:
                raise ValueError
        except ValueError:
            self.error_label.configure(text="Carga horária deve ser um inteiro maior que zero.")
            return

        conceito = DISPLAY_TO_CONCEITO.get(self.opt_conceito_seg.get(), "PENDENTE")
        self.parent_app.state_manager.add_optativa(
            semestre=self.semestre,
            nome=nome,
            ch=ch,
            conceito=conceito,
        )
        self.created = True
        self.destroy()


class PetConfigModal(ctk.CTkToplevel):
    """Modal para escolha da espécie e nomeação do pet 8-bit."""

    def __init__(self, parent: CRGApp) -> None:
        super().__init__(parent)
        self.parent_app = parent
        self.saved = False

        pet_cfg = parent.state_manager.active_state.get("pet", {})
        semestres = parent.state_manager.active_state.get("semestres", {})
        status = avaliar_pet(semestres, pet_cfg)
        self.selected_especie = status.especie
        initial_name = str(pet_cfg.get("nome") or "").strip()[:24]

        self.species_cards: dict[str, dict] = {}
        self._suppress_trace = False

        self.title("Personalizar Pet")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["surface"])
        self.transient(parent)

        self._build_ui(initial_name)
        _center_toplevel(self, parent, 560, 480)
        self.grab_set()
        self.name_entry.focus_set()
        self.bind("<Escape>", lambda _e: self.destroy())

    def _build_ui(self, initial_name: str) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=22, pady=18)

        ctk.CTkLabel(
            container,
            text="Escolha e Nomeie seu Pet",
            font=(FONT_FAMILY, 16, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(fill="x")

        ctk.CTkLabel(
            container,
            text="Selecione o seu mascote 8-bit e dê um nome para ele.",
            font=(FONT_FAMILY, 12),
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", pady=(2, 12))

        grid_frame = ctk.CTkFrame(container, fg_color="transparent")
        grid_frame.pack(fill="both", expand=True, pady=(0, 12))
        grid_frame.grid_columnconfigure(0, weight=1, uniform="petcol")
        grid_frame.grid_columnconfigure(1, weight=1, uniform="petcol")
        grid_frame.grid_rowconfigure(0, weight=1)
        grid_frame.grid_rowconfigure(1, weight=1)

        for idx, key in enumerate(PET_SPECIES_KEYS):
            formas = PET_SPECIES[key]["formas"]
            row_idx, col_idx = divmod(idx, 2)
            pad_x = (0, 6) if col_idx == 0 else (6, 0)
            pad_y = (0, 6) if row_idx == 0 else (6, 0)

            card = ctk.CTkFrame(
                grid_frame,
                fg_color=COLORS["surface_alt"],
                corner_radius=8,
                border_width=1,
                border_color=COLORS["border"],
                cursor="hand2",
            )
            card.grid(row=row_idx, column=col_idx, sticky="nsew", padx=pad_x, pady=pad_y)

            inner = ctk.CTkFrame(card, fg_color="transparent", cursor="hand2")
            inner.pack(fill="both", expand=True, padx=10, pady=10)

            canvas = tk.Canvas(
                inner,
                width=48,
                height=48,
                bg=_get_surface_alt_hex(),
                highlightthickness=0,
                bd=0,
                cursor="hand2",
            )
            canvas.pack(side="left", anchor="center", padx=(0, 10), pady=2)
            _draw_pixel_sprite(canvas, key, 3, "saudavel", frame=0, pixel_size=3)

            text_col = ctk.CTkFrame(inner, fg_color="transparent", cursor="hand2")
            text_col.pack(side="left", fill="both", expand=True, pady=2)

            title_lbl = ctk.CTkLabel(
                text_col,
                text=formas[2],
                font=(FONT_FAMILY, 13, "bold"),
                text_color=COLORS["text"],
                anchor="w",
                cursor="hand2",
            )
            title_lbl.pack(fill="x", pady=(2, 2))

            lineage_lbl = ctk.CTkLabel(
                text_col,
                text=f"{formas[0]} ▸ {formas[1]} ▸ {formas[2]}",
                font=(FONT_FAMILY, 10),
                text_color=COLORS["text_muted"],
                anchor="w",
                justify="left",
                wraplength=175,
                cursor="hand2",
            )
            lineage_lbl.pack(fill="x")

            for w in (card, inner, canvas, text_col, title_lbl, lineage_lbl):
                w.bind("<Button-1>", lambda _e, k=key: self._on_select_species(k))

            self.species_cards[key] = {
                "card": card,
                "canvas": canvas,
                "title_lbl": title_lbl,
            }

        self._update_species_cards()

        ctk.CTkLabel(
            container,
            text="Nome do seu Pet",
            font=(FONT_FAMILY, 12, "bold"),
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.name_var = ctk.StringVar(value=initial_name)
        self.name_var.trace_add("write", self._on_name_change)
        self.name_entry = ctk.CTkEntry(
            container,
            textvariable=self.name_var,
            height=36,
            corner_radius=6,
            border_width=1,
            border_color=COLORS["border"],
            fg_color=COLORS["bg"],
            text_color=COLORS["text"],
            font=(FONT_FAMILY, 13),
            placeholder_text="Ex: Sinalito, Voltim, Bitling... (máx. 24 caracteres)",
        )
        self.name_entry.pack(fill="x")
        self.name_entry.bind("<Return>", lambda _e: self._on_save())

        self.error_label = ctk.CTkLabel(
            container,
            text="",
            font=(FONT_FAMILY, 11),
            text_color=COLORS["danger"],
            anchor="w",
        )
        self.error_label.pack(fill="x", pady=(6, 8))

        actions = ctk.CTkFrame(container, fg_color="transparent")
        actions.pack(fill="x", side="bottom")

        ctk.CTkButton(
            actions,
            text="Cancelar",
            width=96,
            height=34,
            corner_radius=6,
            fg_color=COLORS["surface_alt"],
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text"],
            font=(FONT_FAMILY, 12),
            command=self.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            actions,
            text="Salvar",
            width=116,
            height=34,
            corner_radius=6,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=(FONT_FAMILY, 12, "bold"),
            command=self._on_save,
        ).pack(side="right")

    def _on_name_change(self, *_args: object) -> None:
        if self._suppress_trace:
            return
        val = self.name_var.get()
        if len(val) > 24:
            self._suppress_trace = True
            self.name_var.set(val[:24])
            self._suppress_trace = False
        if self.error_label.cget("text"):
            self.error_label.configure(text="")

    def _on_select_species(self, especie_key: str) -> None:
        self.selected_especie = especie_key
        self._update_species_cards()

    def _update_species_cards(self) -> None:
        bg_normal = _get_surface_alt_hex()
        bg_selected = _get_accent_soft_hex()
        for key, item in self.species_cards.items():
            is_selected = key == self.selected_especie
            item["card"].configure(
                fg_color=COLORS["accent_soft"] if is_selected else COLORS["surface_alt"],
                border_color=COLORS["accent"] if is_selected else COLORS["border"],
                border_width=2 if is_selected else 1,
            )
            item["title_lbl"].configure(
                text_color=COLORS["accent_text"] if is_selected else COLORS["text"],
            )
            item["canvas"].configure(bg=bg_selected if is_selected else bg_normal)

    def _on_save(self) -> None:
        nome = self.name_var.get().strip()[:24]
        if not nome:
            self.error_label.configure(text="Informe um nome para o seu pet.")
            self.name_entry.focus_set()
            return
        try:
            self.parent_app.state_manager.set_pet(self.selected_especie, nome)
        except ValueError as exc:
            self.error_label.configure(text=str(exc))
            return
        self.saved = True
        self.destroy()


class CRGApp(ctk.CTk):
    """Janela principal da Calculadora de CRG com pet mascote 8-bit e persistência."""

    def __init__(self, state_manager: StateManager | None = None, self_test: bool = False) -> None:
        self.state_manager = state_manager if state_manager is not None else StateManager()
        self._is_self_test = bool(self_test)

        tema_inicial = self._normalize_tema(self.state_manager.active_state.get("tema", "dark"))
        ctk.set_appearance_mode(tema_inicial)
        ctk.set_default_color_theme("blue")

        super().__init__()
        self.title("Calculadora de CRG")
        self.geometry("1120x720")
        self.minsize(920, 600)
        self.configure(fg_color=COLORS["bg"])

        semestres = self.state_manager.active_state.get("semestres", {})
        sorted_keys = sorted(semestres.keys(), key=_semester_sort_key)
        self.selected_semester: str | None = sorted_keys[0] if sorted_keys else None

        self.sidebar_items: dict[str, dict] = {}
        self._menu_open = False
        self._course_dropdown_open = False
        self._pet_anim_frame = 0
        self._pet_anim_after_id: str | None = None
        self._pet_modal_after_id: str | None = None
        self._current_pet_status: PetStatus | None = None

        self._build_layout()
        self._build_menu_dropdown()
        self._build_course_dropdown()
        self._refresh_all()

        self.bind("<Button-1>", self._on_global_click, add="+")
        self.bind("<Escape>", lambda _e: self._close_all_dropdowns(), add="+")

        self._pet_anim_after_id = self.after(700, self._tick_pet_animation)
        if not self.state_manager.active_state.get("pet", {}).get("configurado", False) and not self._is_self_test:
            self._pet_modal_after_id = self.after(220, self._on_open_pet_modal)

    @staticmethod
    def _normalize_tema(tema: str | None) -> str:
        if isinstance(tema, str) and tema.strip().lower() == "light":
            return "light"
        return "dark"

    def destroy(self) -> None:
        """Cancela callbacks agendados antes de destruir a janela principal."""
        for attr in ("_pet_anim_after_id", "_pet_modal_after_id"):
            after_id = getattr(self, attr, None)
            if after_id is not None:
                try:
                    self.after_cancel(after_id)
                except Exception:
                    pass
                setattr(self, attr, None)
        super().destroy()

    def _build_layout(self) -> None:
        self.grid_rowconfigure(0, weight=0)  # Cabeçalho
        self.grid_rowconfigure(1, weight=1)  # Corpo principal
        self.grid_columnconfigure(0, weight=0)  # Sidebar
        self.grid_columnconfigure(1, weight=1)  # Área do semestre

        self._build_header()
        self._build_sidebar()
        self._build_main_panel()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=0,
            border_width=1,
            border_color=COLORS["border"],
        )
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        header.grid_columnconfigure(1, weight=0)

        top_bar = ctk.CTkFrame(header, fg_color="transparent")
        top_bar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(10, 6))
        top_bar.grid_columnconfigure(0, weight=1)

        title_block = ctk.CTkFrame(top_bar, fg_color="transparent")
        title_block.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            title_block,
            text="Calculadora de CRG",
            font=(FONT_FAMILY, 15, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).pack(anchor="w")

        self.course_btn = ctk.CTkButton(
            title_block,
            text=f"{self.state_manager.active_course_title}  ▾",
            width=0,
            height=24,
            corner_radius=6,
            anchor="w",
            fg_color="transparent",
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text_muted"],
            font=(FONT_FAMILY, 11),
            cursor="hand2",
            command=self._toggle_course_dropdown,
        )
        self.course_btn.pack(anchor="w", pady=(1, 0))
        HoverTooltip(
            self.course_btn,
            "Clique para trocar de curso (as notas de cada curso são salvas separadamente)",
        )

        actions_block = ctk.CTkFrame(top_bar, fg_color="transparent")
        actions_block.grid(row=0, column=1, sticky="e")

        self.menu_btn = ctk.CTkButton(
            actions_block,
            text="☰",
            width=38,
            height=30,
            corner_radius=6,
            fg_color=COLORS["surface_alt"],
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text"],
            font=(FONT_FAMILY, 14, "bold"),
            command=self._toggle_menu,
        )
        self.menu_btn.pack(side="right")
        HoverTooltip(
            self.menu_btn,
            "Menu: tema, personalizar pet, importar/exportar JSON e resetar",
        )

        # Linha de métricas do dashboard
        metrics_bar = ctk.CTkFrame(header, fg_color="transparent")
        metrics_bar.grid(row=1, column=0, columnspan=2, sticky="ew", padx=20, pady=(2, 14))

        # Destaque CRG
        crg_card = ctk.CTkFrame(
            metrics_bar,
            fg_color=COLORS["surface_alt"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        crg_card.pack(side="left", padx=(0, 12), fill="y")
        ctk.CTkLabel(
            crg_card,
            text="CRG ATUAL",
            font=(FONT_FAMILY, 10, "bold"),
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", padx=14, pady=(8, 0))
        self.crg_value_label = ctk.CTkLabel(
            crg_card,
            text="0.0000",
            font=(FONT_FAMILY, 26, "bold"),
            text_color=COLORS["accent_text"],
        )
        self.crg_value_label.pack(anchor="w", padx=14, pady=(0, 8))

        # Horas Contabilizadas
        hours_card = ctk.CTkFrame(
            metrics_bar,
            fg_color=COLORS["surface_alt"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        hours_card.pack(side="left", padx=(0, 12), fill="y")
        ctk.CTkLabel(
            hours_card,
            text="HORAS CONTABILIZADAS",
            font=(FONT_FAMILY, 10, "bold"),
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", padx=14, pady=(8, 0))
        self.hours_value_label = ctk.CTkLabel(
            hours_card,
            text="0h",
            font=(FONT_FAMILY, 20, "bold"),
            text_color=COLORS["text"],
        )
        self.hours_value_label.pack(anchor="w", padx=14, pady=(2, 10))

        # Pontos Acumulados
        points_card = ctk.CTkFrame(
            metrics_bar,
            fg_color=COLORS["surface_alt"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        points_card.pack(side="left", padx=(0, 12), fill="y")
        ctk.CTkLabel(
            points_card,
            text="PONTOS ACUMULADOS",
            font=(FONT_FAMILY, 10, "bold"),
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", padx=14, pady=(8, 0))
        self.points_value_label = ctk.CTkLabel(
            points_card,
            text="0.0",
            font=(FONT_FAMILY, 20, "bold"),
            text_color=COLORS["text"],
        )
        self.points_value_label.pack(anchor="w", padx=14, pady=(2, 10))

        # Card do Pet 8-Bit
        self.pet_card = ctk.CTkFrame(
            metrics_bar,
            fg_color=COLORS["surface_alt"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
            cursor="hand2",
        )
        self.pet_card.pack(side="right", fill="y")

        pet_inner = ctk.CTkFrame(self.pet_card, fg_color="transparent", cursor="hand2")
        pet_inner.pack(fill="both", expand=True, padx=12, pady=8)

        tema_atual = self._normalize_tema(self.state_manager.active_state.get("tema", "dark"))
        self.pet_canvas = tk.Canvas(
            pet_inner,
            width=64,
            height=64,
            bg=_get_surface_alt_hex(tema_atual),
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.pet_canvas.pack(side="left", padx=(0, 12))

        pet_info = ctk.CTkFrame(pet_inner, fg_color="transparent", cursor="hand2")
        pet_info.pack(side="left", fill="y", pady=4)

        pet_row1 = ctk.CTkFrame(pet_info, fg_color="transparent", cursor="hand2")
        pet_row1.pack(anchor="w", pady=(2, 4))

        self.pet_name_label = ctk.CTkLabel(
            pet_row1,
            text="Sinalito",
            font=(FONT_FAMILY, 14, "bold"),
            text_color=COLORS["text"],
            cursor="hand2",
        )
        self.pet_name_label.pack(side="left", padx=(0, 8))

        self.pet_stage_badge = ctk.CTkLabel(
            pet_row1,
            text="Estágio 1 · Calouro",
            font=(FONT_FAMILY, 10, "bold"),
            text_color=COLORS["accent_text"],
            fg_color=COLORS["surface"],
            corner_radius=4,
            padx=6,
            pady=2,
            cursor="hand2",
        )
        self.pet_stage_badge.pack(side="left")

        pet_row2 = ctk.CTkFrame(pet_info, fg_color="transparent", cursor="hand2")
        pet_row2.pack(anchor="w")

        self.pet_mood_label = ctk.CTkLabel(
            pet_row2,
            text="Dormindo",
            font=(FONT_FAMILY, 12, "bold"),
            text_color=COLORS["text_muted"],
            cursor="hand2",
        )
        self.pet_mood_label.pack(side="left")

        self.pet_evo_label = ctk.CTkLabel(
            pet_row2,
            text=" · Faltam 1000h p/ evoluir",
            font=(FONT_FAMILY, 11),
            text_color=COLORS["text_muted"],
            cursor="hand2",
        )
        self.pet_evo_label.pack(side="left")

        for widget in (
            self.pet_card,
            pet_inner,
            self.pet_canvas,
            pet_info,
            pet_row1,
            self.pet_name_label,
            self.pet_stage_badge,
            pet_row2,
            self.pet_mood_label,
            self.pet_evo_label,
        ):
            widget.bind("<Button-1>", lambda _e: self._on_open_pet_modal(), add="+")

        HoverTooltip(self.pet_card, self._get_pet_tooltip_text)

    def _build_menu_dropdown(self) -> None:
        self.menu_dropdown = ctk.CTkFrame(
            self,
            width=232,
            fg_color=COLORS["surface"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.menu_dropdown.grid_columnconfigure(0, weight=1)

        inner = ctk.CTkFrame(self.menu_dropdown, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=6, pady=6)

        self.menu_theme_btn = ctk.CTkButton(
            inner,
            text="",
            width=220,
            height=32,
            corner_radius=6,
            anchor="w",
            fg_color="transparent",
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text"],
            font=(FONT_FAMILY, 12),
            command=lambda: self._on_menu_action(self._on_toggle_theme),
        )
        self.menu_theme_btn.pack(fill="x", pady=1)

        for label, cmd, is_danger in (
            ("Personalizar Pet", self._on_open_pet_modal, False),
            ("Importar JSON", self._on_import_json, False),
            ("Exportar JSON", self._on_export_json, False),
            ("Resetar Tudo", self._on_reset_all, True),
        ):
            ctk.CTkButton(
                inner,
                text=label,
                width=220,
                height=32,
                corner_radius=6,
                anchor="w",
                fg_color="transparent",
                hover_color=COLORS["danger_hover"] if is_danger else COLORS["surface_hover"],
                text_color=COLORS["danger"] if is_danger else COLORS["text"],
                font=(FONT_FAMILY, 12, "bold" if is_danger else "normal"),
                command=lambda fn=cmd: self._on_menu_action(fn),
            ).pack(fill="x", pady=1)

        self._update_theme_button_label()

    def _build_course_dropdown(self) -> None:
        self.course_dropdown = ctk.CTkFrame(
            self,
            width=310,
            fg_color=COLORS["surface"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.course_dropdown.grid_columnconfigure(0, weight=1)

        inner = ctk.CTkFrame(self.course_dropdown, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=6, pady=6)

        self.course_dropdown_buttons: dict[str, ctk.CTkButton] = {}
        for k in COURSE_KEYS:
            btn = ctk.CTkButton(
                inner,
                text="",
                width=298,
                height=32,
                corner_radius=6,
                anchor="w",
                fg_color="transparent",
                hover_color=COLORS["surface_hover"],
                text_color=COLORS["text"],
                font=(FONT_FAMILY, 12),
                cursor="hand2",
                command=lambda key=k: self._on_select_course(key),
            )
            btn.pack(fill="x", pady=1)
            self.course_dropdown_buttons[k] = btn

        self._update_course_selector_ui()

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(
            self,
            width=248,
            fg_color=COLORS["surface"],
            corner_radius=0,
            border_width=1,
            border_color=COLORS["border"],
        )
        sidebar.grid(row=1, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(1, weight=1)
        sidebar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            sidebar,
            text="PERÍODOS",
            font=(FONT_FAMILY, 11, "bold"),
            text_color=COLORS["text_muted"],
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 6))

        self.sidebar_scroll = ctk.CTkScrollableFrame(
            sidebar,
            fg_color="transparent",
            corner_radius=0,
        )
        self.sidebar_scroll.grid(row=1, column=0, sticky="nsew", padx=8, pady=4)
        self.sidebar_scroll.grid_columnconfigure(0, weight=1)

        add_sem_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        add_sem_frame.grid(row=2, column=0, sticky="ew", padx=12, pady=12)

        self.add_sem_btn = ctk.CTkButton(
            add_sem_frame,
            text="+ Novo Semestre",
            height=34,
            corner_radius=6,
            fg_color=COLORS["surface_alt"],
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text"],
            font=(FONT_FAMILY, 12, "bold"),
            command=self._on_add_semestre,
        )
        self.add_sem_btn.pack(fill="x")
        HoverTooltip(
            self.add_sem_btn,
            "Cria um período extra (11º, 12º...) caso curse em mais de 10 semestres",
        )

    def _build_main_panel(self) -> None:
        main_area = ctk.CTkFrame(self, fg_color="transparent")
        main_area.grid(row=1, column=1, sticky="nsew", padx=20, pady=16)
        main_area.grid_rowconfigure(1, weight=1)
        main_area.grid_columnconfigure(0, weight=1)

        # Cabeçalho do semestre selecionado
        sem_header = ctk.CTkFrame(
            main_area,
            fg_color=COLORS["surface"],
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
        )
        sem_header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        sem_header.grid_columnconfigure(0, weight=1)

        left_info = ctk.CTkFrame(sem_header, fg_color="transparent")
        left_info.grid(row=0, column=0, sticky="w", padx=18, pady=14)

        self.sem_title_label = ctk.CTkLabel(
            left_info,
            text="1º Período",
            font=(FONT_FAMILY, 18, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        self.sem_title_label.pack(anchor="w")

        sem_stats = ctk.CTkFrame(left_info, fg_color="transparent")
        sem_stats.pack(anchor="w", pady=(2, 0))

        self.sem_cr_label = ctk.CTkLabel(
            sem_stats,
            text="CR Semestral: —",
            font=(FONT_FAMILY, 12, "bold"),
            text_color=COLORS["accent_text"],
        )
        self.sem_cr_label.pack(side="left", padx=(0, 16))

        self.sem_ch_label = ctk.CTkLabel(
            sem_stats,
            text="CH Contabilizada: 0h",
            font=(FONT_FAMILY, 12),
            text_color=COLORS["text_muted"],
        )
        self.sem_ch_label.pack(side="left")

        ctk.CTkButton(
            sem_header,
            text="+ Adicionar Disciplina",
            height=34,
            width=174,
            corner_radius=6,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=(FONT_FAMILY, 12, "bold"),
            command=self._on_open_add_discipline,
        ).grid(row=0, column=1, sticky="e", padx=18, pady=14)

        # Lista rolável de disciplinas
        self.courses_scroll = ctk.CTkScrollableFrame(
            main_area,
            fg_color="transparent",
            corner_radius=0,
        )
        self.courses_scroll.grid(row=1, column=0, sticky="nsew")
        self.courses_scroll.grid_columnconfigure(0, weight=1)

    # ------------------------------------------------------------------
    # Atualização de UI
    # ------------------------------------------------------------------

    def _update_theme_button_label(self) -> None:
        tema = self._normalize_tema(self.state_manager.active_state.get("tema", "dark"))
        self.menu_theme_btn.configure(
            text="Alternar para Tema Claro" if tema == "dark" else "Alternar para Tema Escuro"
        )
        if hasattr(self, "pet_canvas"):
            self.pet_canvas.configure(bg=_get_surface_alt_hex(tema))

    def _update_course_selector_ui(self) -> None:
        active_key = self.state_manager.active_course_key
        if hasattr(self, "course_btn"):
            self.course_btn.configure(text=f"{self.state_manager.active_course_title}  ▾")
        if hasattr(self, "course_dropdown_buttons"):
            for k, btn in self.course_dropdown_buttons.items():
                is_active = k == active_key
                btn.configure(
                    text=f"✓ {COURSES[k]}" if is_active else f"  {COURSES[k]}",
                    fg_color=COLORS["accent_soft"] if is_active else "transparent",
                    hover_color=COLORS["accent_soft"] if is_active else COLORS["surface_hover"],
                    text_color=COLORS["accent_text"] if is_active else COLORS["text"],
                    font=(FONT_FAMILY, 12, "bold" if is_active else "normal"),
                )

    def _open_course_dropdown(self) -> None:
        self._close_menu()
        self._update_course_selector_ui()
        self.course_dropdown.place(x=20, y=58, anchor="nw")
        self.course_dropdown.lift()
        self._course_dropdown_open = True

    def _close_course_dropdown(self) -> None:
        if self._course_dropdown_open:
            self.course_dropdown.place_forget()
            self._course_dropdown_open = False

    def _toggle_course_dropdown(self) -> None:
        if self._course_dropdown_open:
            self._close_course_dropdown()
        else:
            self._open_course_dropdown()

    def _close_all_dropdowns(self) -> None:
        self._close_menu()
        self._close_course_dropdown()

    def _open_menu(self) -> None:
        self._close_course_dropdown()
        self._update_theme_button_label()
        self.menu_dropdown.place(relx=1.0, x=-20, y=48, anchor="ne")
        self.menu_dropdown.lift()
        self._menu_open = True

    def _close_menu(self) -> None:
        if self._menu_open:
            self.menu_dropdown.place_forget()
            self._menu_open = False

    def _toggle_menu(self) -> None:
        if self._menu_open:
            self._close_menu()
        else:
            self._open_menu()

    def _on_menu_action(self, callback: Callable[[], None]) -> None:
        self._close_menu()
        callback()

    def _on_global_click(self, event: tk.Event) -> None:
        clicked = getattr(event, "widget", None)
        if self._menu_open:
            if not (
                _is_widget_or_descendant(clicked, self.menu_dropdown)
                or _is_widget_or_descendant(clicked, self.menu_btn)
            ):
                self._close_menu()
        if self._course_dropdown_open:
            if not (
                _is_widget_or_descendant(clicked, self.course_dropdown)
                or _is_widget_or_descendant(clicked, self.course_btn)
            ):
                self._close_course_dropdown()

    def _get_pet_tooltip_text(self) -> str:
        status = self._current_pet_status
        if status is None:
            state = self.state_manager.active_state
            status = avaliar_pet(state.get("semestres", {}), state.get("pet"))
        return (
            f"{status.nome_exibicao} ({status.forma_atual})\n"
            f"Estágio {status.estagio}/3 · {status.titulo_estagio}\n"
            f"Humor: {status.humor_label} | {status.horas_aprovadas}h aprovadas\n"
            "Clique para personalizar seu pet"
        )

    def _render_pet_sprite(self) -> None:
        status = self._current_pet_status
        if status is None:
            return
        _draw_pixel_sprite(
            self.pet_canvas,
            status.especie,
            status.estagio,
            status.humor_key,
            self._pet_anim_frame,
            pixel_size=4,
        )

    def _refresh_pet_card(self) -> None:
        state = self.state_manager.active_state
        status = avaliar_pet(state.get("semestres", {}), state.get("pet"))
        self._current_pet_status = status

        self.pet_name_label.configure(text=status.nome_exibicao)
        self.pet_stage_badge.configure(text=f"Estágio {status.estagio} · {status.titulo_estagio}")
        self.pet_mood_label.configure(
            text=status.humor_label,
            text_color=HUMOR_COLORS.get(status.humor_key, COLORS["text_muted"]),
        )
        if status.estagio >= 3 or status.horas_proxima_evolucao is None:
            self.pet_evo_label.configure(text=" · Evolução máxima!")
        else:
            self.pet_evo_label.configure(
                text=f" · Faltam {status.faltam_horas_evolucao}h p/ evoluir"
            )
        self._render_pet_sprite()

    def _tick_pet_animation(self) -> None:
        self._pet_anim_after_id = None
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        self._pet_anim_frame = 1 - self._pet_anim_frame
        self._render_pet_sprite()
        self._pet_anim_after_id = self.after(700, self._tick_pet_animation)

    def _ensure_valid_selected_semester(self) -> None:
        semestres = self.state_manager.active_state.get("semestres", {})
        if not semestres:
            self.selected_semester = None
            return
        if self.selected_semester not in semestres:
            sorted_keys = sorted(semestres.keys(), key=_semester_sort_key)
            self.selected_semester = sorted_keys[0]

    def _refresh_all(self) -> None:
        """Reconstrói barra lateral e lista de disciplinas e atualiza métricas."""
        self._ensure_valid_selected_semester()
        self._update_course_selector_ui()
        self._update_theme_button_label()
        self._rebuild_sidebar()
        self._rebuild_courses_list()
        self._refresh_metrics_only()

    def _refresh_metrics_only(self) -> None:
        """Atualiza apenas os labels de CRG, horas, pontos, pet, CR do semestre e sidebar sem reconstruir cards."""
        state = self.state_manager.active_state
        semestres = state.get("semestres", {})

        crg_res = calcular_crg(semestres)
        self.crg_value_label.configure(text=formatar_crg(crg_res))
        self.hours_value_label.configure(text=f"{crg_res.horas_contabilizadas}h")
        self.points_value_label.configure(text=f"{crg_res.pontos_acumulados:.1f}")
        self._refresh_pet_card()

        if self.selected_semester is not None and self.selected_semester in semestres:
            sem_res = calcular_cr_semestre(semestres[self.selected_semester])
            self.sem_title_label.configure(text=_format_semester_title(self.selected_semester))
            self.sem_cr_label.configure(text=f"CR Semestral: {formatar_cr(sem_res)}")
            self.sem_ch_label.configure(text=f"CH Contabilizada: {sem_res.horas_contabilizadas}h")
        else:
            self.sem_title_label.configure(text="Nenhum período")
            self.sem_cr_label.configure(text="CR Semestral: —")
            self.sem_ch_label.configure(text="CH Contabilizada: 0h")

        # Atualiza notas e horas na barra lateral sem recriar widgets
        for sem_key, item in self.sidebar_items.items():
            if sem_key in semestres:
                sem_res = calcular_cr_semestre(semestres[sem_key])
                cr_txt = formatar_cr(sem_res)
                has_hours = sem_res.horas_contabilizadas > 0
                item["grade_label"].configure(
                    text=cr_txt,
                    text_color=COLORS["accent_text"] if has_hours else COLORS["text_muted"],
                )
                item["hours_label"].configure(text=f"{sem_res.horas_contabilizadas}h contabilizadas")

    def _rebuild_sidebar(self) -> None:
        for widget in self.sidebar_scroll.winfo_children():
            widget.destroy()
        self.sidebar_items.clear()

        semestres = self.state_manager.active_state.get("semestres", {})
        sorted_keys = sorted(semestres.keys(), key=_semester_sort_key)

        for idx, sem_key in enumerate(sorted_keys):
            is_selected = sem_key == self.selected_semester
            is_extra = is_extra_semester(sem_key)
            sem_res = calcular_cr_semestre(semestres.get(sem_key, []))
            cr_txt = formatar_cr(sem_res)
            has_hours = sem_res.horas_contabilizadas > 0

            item_frame = ctk.CTkFrame(
                self.sidebar_scroll,
                corner_radius=8,
                border_width=1 if is_selected else 0,
                border_color=COLORS["accent"] if is_selected else COLORS["border"],
                fg_color=COLORS["accent_soft"] if is_selected else "transparent",
                cursor="hand2",
            )
            item_frame.grid(row=idx, column=0, sticky="ew", padx=4, pady=3)
            item_frame.grid_columnconfigure(0, weight=1)
            item_frame.grid_columnconfigure(1, weight=0)
            if is_extra:
                item_frame.grid_columnconfigure(2, weight=0)

            name_label = ctk.CTkLabel(
                item_frame,
                text=_format_semester_short(sem_key),
                font=(FONT_FAMILY, 12, "bold" if is_selected else "normal"),
                text_color=COLORS["accent_text"] if is_selected else COLORS["text"],
                anchor="w",
                cursor="hand2",
            )
            name_label.grid(row=0, column=0, sticky="w", padx=(10, 6), pady=(7, 0))

            grade_label = ctk.CTkLabel(
                item_frame,
                text=cr_txt,
                font=(FONT_FAMILY, 12, "bold"),
                text_color=COLORS["accent_text"] if has_hours else COLORS["text_muted"],
                anchor="e",
                cursor="hand2",
            )
            grade_label.grid(
                row=0,
                column=1,
                sticky="e",
                padx=(4, 6) if is_extra else (4, 10),
                pady=(7, 0),
            )

            remove_sem_btn: ctk.CTkButton | None = None
            if is_extra:
                remove_sem_btn = ctk.CTkButton(
                    item_frame,
                    text="✕",
                    width=22,
                    height=22,
                    corner_radius=5,
                    fg_color="transparent",
                    hover_color=COLORS["danger_hover"],
                    text_color=COLORS["danger"],
                    font=(FONT_FAMILY, 11, "bold"),
                    command=lambda k=sem_key: self._on_remove_semestre(k),
                )
                remove_sem_btn.grid(row=0, column=2, padx=(0, 8), pady=(5, 0))
                HoverTooltip(remove_sem_btn, "Remover este semestre extra")

            hours_label = ctk.CTkLabel(
                item_frame,
                text=f"{sem_res.horas_contabilizadas}h contabilizadas",
                font=(FONT_FAMILY, 10),
                text_color=COLORS["text_muted"],
                anchor="w",
                cursor="hand2",
            )
            hours_label.grid(
                row=1,
                column=0,
                columnspan=3 if is_extra else 2,
                sticky="w",
                padx=10,
                pady=(0, 7),
            )

            for widget in (item_frame, name_label, grade_label, hours_label):
                widget.bind("<Button-1>", lambda _e, k=sem_key: self._on_select_semester(k))
                widget.bind("<Enter>", lambda _e, k=sem_key: self._on_sidebar_hover(k, True))
                widget.bind("<Leave>", lambda e, k=sem_key, f=item_frame: self._on_sidebar_leave(e, k, f))

            self.sidebar_items[sem_key] = {
                "frame": item_frame,
                "name_label": name_label,
                "grade_label": grade_label,
                "hours_label": hours_label,
                "remove_btn": remove_sem_btn,
            }

    def _on_sidebar_hover(self, sem_key: str, hovering: bool) -> None:
        item = self.sidebar_items.get(sem_key)
        if item is None or sem_key == self.selected_semester:
            return
        item["frame"].configure(fg_color=COLORS["surface_hover"] if hovering else "transparent")

    def _on_sidebar_leave(self, event: object, sem_key: str, item_frame: ctk.CTkFrame) -> None:
        if sem_key == self.selected_semester:
            return
        try:
            target = item_frame.winfo_containing(event.x_root, event.y_root)  # type: ignore[attr-defined]
        except Exception:
            target = None
        if target is not None and _is_widget_or_descendant(target, item_frame):
            return
        self._on_sidebar_hover(sem_key, False)

    def _update_sidebar_selection_styles(self) -> None:
        for sem_key, item in self.sidebar_items.items():
            is_selected = sem_key == self.selected_semester
            item["frame"].configure(
                fg_color=COLORS["accent_soft"] if is_selected else "transparent",
                border_width=1 if is_selected else 0,
                border_color=COLORS["accent"] if is_selected else COLORS["border"],
            )
            item["name_label"].configure(
                text_color=COLORS["accent_text"] if is_selected else COLORS["text"],
                font=(FONT_FAMILY, 12, "bold" if is_selected else "normal"),
            )

    def _rebuild_courses_list(self) -> None:
        for widget in self.courses_scroll.winfo_children():
            widget.destroy()

        semestres = self.state_manager.active_state.get("semestres", {})
        if self.selected_semester is None or self.selected_semester not in semestres:
            ctk.CTkLabel(
                self.courses_scroll,
                text="Nenhum período disponível.",
                font=(FONT_FAMILY, 13),
                text_color=COLORS["text_muted"],
            ).grid(row=0, column=0, pady=32)
            return

        disciplinas = semestres[self.selected_semester]
        if not disciplinas:
            ctk.CTkLabel(
                self.courses_scroll,
                text="Nenhuma disciplina neste período. Use '+ Adicionar Disciplina' para incluir uma.",
                font=(FONT_FAMILY, 13),
                text_color=COLORS["text_muted"],
            ).grid(row=0, column=0, pady=32)
            return

        for idx, disc in enumerate(disciplinas):
            self._create_course_card(idx, disc)

        try:
            self.courses_scroll._parent_canvas.yview_moveto(0)
        except Exception:
            pass

    def _create_course_card(self, row_idx: int, disc: dict) -> None:
        card = ctk.CTkFrame(
            self.courses_scroll,
            fg_color=COLORS["surface"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        card.grid(row=row_idx, column=0, sticky="ew", padx=(0, 6), pady=4)
        card.grid_columnconfigure(0, weight=1)
        card.grid_columnconfigure(1, weight=0)
        card.grid_columnconfigure(2, weight=0)
        card.grid_columnconfigure(3, weight=0)

        course_id = str(disc.get("id", ""))
        nome = str(disc.get("nome", ""))
        ch = int(disc.get("ch", 60))

        # Coluna 0: Apenas o nome da disciplina
        ctk.CTkLabel(
            card,
            text=nome,
            font=(FONT_FAMILY, 13, "bold"),
            text_color=COLORS["text"],
            anchor="w",
            justify="left",
            wraplength=420,
        ).grid(row=0, column=0, sticky="ew", padx=(14, 10), pady=12)

        # Coluna 1: Toggle 90h/60h para Cálculo I/II (NITAE) ou badge estático de carga horária
        if bool(disc.get("is_calculo_nitae", False)):
            ch_btn = ctk.CTkButton(
                card,
                text=f"{ch}h ⇄",
                width=64,
                height=28,
                corner_radius=6,
                fg_color=COLORS["accent_soft"],
                hover_color=COLORS["surface_hover"],
                border_width=1,
                border_color=COLORS["accent"],
                text_color=COLORS["accent_text"],
                font=(FONT_FAMILY, 11, "bold"),
                cursor="hand2",
            )
            ch_btn.configure(
                command=lambda cid=course_id, btn=ch_btn: self._on_toggle_calculo_ch(cid, btn)
            )
            ch_btn.grid(row=0, column=1, padx=(0, 10), pady=10)
            HoverTooltip(
                ch_btn,
                "Equivalência Cálculo: 90h (NITAE / Newton) ou 60h (outra faculdade). Clique para alternar.",
            )
        else:
            ctk.CTkLabel(
                card,
                text=f"{ch}h",
                width=54,
                height=28,
                corner_radius=6,
                fg_color=COLORS["surface_alt"],
                text_color=COLORS["text_muted"],
                font=(FONT_FAMILY, 11, "bold"),
            ).grid(row=0, column=1, padx=(0, 10), pady=10)

        # Coluna 2: Seletor de conceito
        seg = ctk.CTkSegmentedButton(
            card,
            values=CONCEITO_OPTIONS,
            width=240,
            height=30,
            corner_radius=6,
            fg_color=COLORS["seg_bg"],
            selected_color=COLORS["seg_selected"],
            selected_hover_color=COLORS["seg_selected_hover"],
            unselected_color=COLORS["seg_unselected"],
            unselected_hover_color=COLORS["seg_unselected_hover"],
            text_color=COLORS["text"],
            font=(FONT_FAMILY, 11, "bold"),
            command=lambda val, cid=course_id: self._on_conceito_change(cid, val),
        )
        seg.set(_conceito_to_display(disc.get("conceito")))
        seg.grid(row=0, column=2, padx=(0, 6), pady=10)
        HoverTooltip(
            seg,
            "Pesos UFPA: — Pendente (ignorado) · EXC 10,0 · BOM 7,5 · REG 5,0 · INS 2,5 (reprovado)",
        )

        # Coluna 3: Botão remover para todas as disciplinas
        remove_btn = ctk.CTkButton(
            card,
            text="✕",
            width=30,
            height=30,
            corner_radius=6,
            fg_color="transparent",
            hover_color=COLORS["danger_hover"],
            text_color=COLORS["danger"],
            font=(FONT_FAMILY, 12, "bold"),
            command=lambda cid=course_id: self._on_remove_discipline(cid),
        )
        remove_btn.grid(row=0, column=3, padx=(0, 12), pady=10)
        HoverTooltip(
            remove_btn,
            "Remove esta disciplina do período (você pode readicioná-la depois em '+ Adicionar Disciplina')",
        )

    # ------------------------------------------------------------------
    # Handlers de eventos
    # ------------------------------------------------------------------

    def _on_select_course(self, curso_key: str) -> None:
        self._close_course_dropdown()
        self.state_manager.set_active_course(curso_key)
        semestres = self.state_manager.active_semestres
        sorted_keys = sorted(semestres.keys(), key=_semester_sort_key)
        self.selected_semester = sorted_keys[0] if sorted_keys else None
        self._refresh_all()

    def _on_toggle_calculo_ch(self, course_id: str, btn: ctk.CTkButton) -> None:
        if self.selected_semester is None:
            return
        new_ch = self.state_manager.toggle_calculo_ch(self.selected_semester, course_id)
        if new_ch is not None:
            btn.configure(text=f"{new_ch}h ⇄")
            self._refresh_metrics_only()

    def _on_select_semester(self, sem_key: str) -> None:
        if sem_key == self.selected_semester:
            return
        self.selected_semester = sem_key
        self._update_sidebar_selection_styles()
        self._rebuild_courses_list()
        self._refresh_metrics_only()

    def _on_conceito_change(self, course_id: str, display_value: str) -> None:
        if self.selected_semester is None:
            return
        conceito = DISPLAY_TO_CONCEITO.get(display_value, "PENDENTE")
        self.state_manager.set_conceito(self.selected_semester, course_id, conceito)
        self._refresh_metrics_only()

    def _on_toggle_theme(self) -> None:
        atual = self._normalize_tema(self.state_manager.active_state.get("tema", "dark"))
        novo_tema = "light" if atual == "dark" else "dark"
        self.state_manager.set_tema(novo_tema)
        ctk.set_appearance_mode(novo_tema)
        self._update_theme_button_label()

    def _on_open_pet_modal(self) -> None:
        self._pet_modal_after_id = None
        self._close_menu()
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        modal = PetConfigModal(self)
        self.wait_window(modal)
        if modal.saved:
            self._refresh_metrics_only()

    def _on_add_semestre(self) -> None:
        new_key = self.state_manager.add_semestre()
        self.selected_semester = new_key
        self._refresh_all()

    def _on_remove_semestre(self, sem_key: str) -> None:
        semestres = self.state_manager.active_semestres
        if not is_extra_semester(sem_key) or sem_key not in semestres:
            return

        disciplinas = semestres.get(sem_key, [])
        if len(disciplinas) > 0:
            confirmar = messagebox.askyesno(
                "Remover semestre",
                f"O {_format_semester_title(sem_key)} possui disciplinas cadastradas. Deseja removê-lo mesmo assim?",
                parent=self,
            )
            if not confirmar:
                return

        sorted_before = sorted(semestres.keys(), key=_semester_sort_key)
        prev_selected = self.selected_semester
        prev_selected_list = semestres.get(prev_selected) if prev_selected is not None else None

        if not self.state_manager.remove_semestre(sem_key):
            return

        semestres_after = self.state_manager.active_semestres
        sorted_after = sorted(semestres_after.keys(), key=_semester_sort_key)

        if not sorted_after:
            self.selected_semester = None
        elif prev_selected == sem_key:
            new_sel: str | None = None
            if prev_selected in sorted_before:
                removed_idx = sorted_before.index(prev_selected)
                for candidate in reversed(sorted_before[:removed_idx]):
                    if candidate in semestres_after:
                        new_sel = candidate
                        break
            if new_sel is None and sem_key.isdigit():
                target_num = int(sem_key)
                le_candidates = [
                    k for k in sorted_after if str(k).isdigit() and int(str(k)) <= target_num
                ]
                if le_candidates:
                    new_sel = le_candidates[-1]
            self.selected_semester = new_sel if new_sel is not None else sorted_after[0]
        else:
            mapped_key: str | None = None
            if prev_selected_list is not None:
                for k, lst in semestres_after.items():
                    if lst is prev_selected_list:
                        mapped_key = k
                        break
            if mapped_key is not None:
                self.selected_semester = mapped_key
            elif self.selected_semester not in semestres_after:
                if sem_key.isdigit():
                    target_num = int(sem_key)
                    le_candidates = [
                        k for k in sorted_after if str(k).isdigit() and int(str(k)) <= target_num
                    ]
                    self.selected_semester = le_candidates[-1] if le_candidates else sorted_after[0]
                else:
                    self.selected_semester = sorted_after[0]

        self._refresh_all()

    def _on_open_add_discipline(self) -> None:
        if self.selected_semester is None:
            return
        modal = AddDisciplineModal(self, self.selected_semester)
        self.wait_window(modal)
        if modal.created:
            self._rebuild_courses_list()
            self._refresh_metrics_only()

    def _on_remove_discipline(self, course_id: str) -> None:
        if self.selected_semester is None:
            return
        if self.state_manager.remove_discipline(self.selected_semester, course_id):
            self._rebuild_courses_list()
            self._refresh_metrics_only()

    def _on_import_json(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title="Importar dados de JSON",
            filetypes=[("Arquivos JSON", "*.json"), ("Todos os arquivos", "*.*")],
        )
        if not path:
            return
        try:
            self.state_manager.import_json(path)
        except Exception as exc:
            messagebox.showerror(
                "Erro ao importar",
                f"Não foi possível importar o arquivo JSON:\n{exc}",
                parent=self,
            )
            return

        tema = self._normalize_tema(self.state_manager.active_state.get("tema", "dark"))
        ctk.set_appearance_mode(tema)
        self._refresh_all()

    def _on_export_json(self) -> None:
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Exportar dados para JSON",
            defaultextension=".json",
            initialfile="notas_crg_backup.json",
            filetypes=[("Arquivos JSON", "*.json"), ("Todos os arquivos", "*.*")],
        )
        if not path:
            return
        try:
            self.state_manager.export_json(path)
        except Exception as exc:
            messagebox.showerror(
                "Erro ao exportar",
                f"Não foi possível exportar o arquivo JSON:\n{exc}",
                parent=self,
            )
            return

        messagebox.showinfo(
            "Exportação concluída",
            "Arquivo JSON exportado com sucesso.",
            parent=self,
        )

    def _on_reset_all(self) -> None:
        confirmar = messagebox.askyesno(
            "Confirmar reset",
            "Deseja restaurar todas as notas e disciplinas para o padrão inicial?",
            parent=self,
        )
        if not confirmar:
            return

        self.state_manager.reset_all()
        tema = self._normalize_tema(self.state_manager.active_state.get("tema", "dark"))
        ctk.set_appearance_mode(tema)
        semestres = self.state_manager.active_state.get("semestres", {})
        sorted_keys = sorted(semestres.keys(), key=_semester_sort_key)
        self.selected_semester = sorted_keys[0] if sorted_keys else None
        self._refresh_all()


def main() -> int:
    """Ponto de entrada da aplicação e suporte ao modo --self-test."""
    if "--self-test" in sys.argv:
        state_manager = StateManager(auto_persist=False)
        app = CRGApp(state_manager, self_test=True)
        app.update_idletasks()
        app.after(250, app.destroy)
        app.mainloop()
        return 0

    state_manager = StateManager()
    app = CRGApp(state_manager)
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
