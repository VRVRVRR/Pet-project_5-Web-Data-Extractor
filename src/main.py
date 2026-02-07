import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import List
import threading
import pandas as pd


from .file_handler import read_input, validate_input_df, ensure_result_columns, save_output
from .rules import Rule
from .parser import fetch_html, extract_value, PageFetchError


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Web Content Data Extractor")
        self.geometry("820x600")
        self.resizable(False, False)

        self.input_path: str | None = None
        self.rules: List[Rule] = []

        self._build_ui()

    # ---------- UI ----------
    def _build_ui(self):
        # frame: file picker
        f_file = ttk.LabelFrame(self, text="1) Вибір вхідного файлу (.csv або .xlsx)")
        f_file.pack(fill="x", padx=12, pady=10)

        self.path_var = tk.StringVar()
        ttk.Button(f_file, text="Обрати файл", command=self.choose_file).pack(side="left", padx=8, pady=8)
        ttk.Entry(f_file, textvariable=self.path_var, width=80).pack(side="left", padx=8, pady=8)

        # frame: rules
        f_rules = ttk.LabelFrame(self, text="2) Правила парсингу (тег + атрибут = значення) → колонка")
        f_rules.pack(fill="both", expand=True, padx=12, pady=10)

        cols = ("tag", "attr", "value", "column")
        self.tree = ttk.Treeview(f_rules, columns=cols, show="headings", height=8)
        for c, h in zip(cols, ("tag", "attribute", "attr value", "column name")):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=150, anchor="w")
        self.tree.pack(fill="x", padx=8, pady=8)

        btns = ttk.Frame(f_rules)
        btns.pack(fill="x", padx=8, pady=4)
        ttk.Button(btns, text="Додати правило", command=self.add_rule_dialog).pack(side="left", padx=4)
        ttk.Button(btns, text="Видалити вибране", command=self.delete_selected_rule).pack(side="left", padx=4)

        # frame: progress & run
        f_run = ttk.LabelFrame(self, text="3) Запуск")
        f_run.pack(fill="x", padx=12, pady=10)
        self.progress = ttk.Progressbar(f_run, mode="determinate")
        self.progress.pack(fill="x", padx=8, pady=8)
        self.status_var = tk.StringVar(value="Готово до запуску")
        ttk.Label(f_run, textvariable=self.status_var).pack(side="left", padx=8)
        ttk.Button(f_run, text="Старт", command=self.start_processing).pack(side="right", padx=8)

        # frame: log
        f_log = ttk.LabelFrame(self, text="Журнал")
        f_log.pack(fill="both", expand=True, padx=12, pady=10)
        self.log = tk.Text(f_log, height=10, state="disabled")
        self.log.pack(fill="both", expand=True, padx=8, pady=8)

    def choose_file(self):
        path = filedialog.askopenfilename(
            title="Обрати файл",
            filetypes=[("CSV files", "*.csv"), ("Excel files", "*.xlsx *.xls")]
        )
        if path:
            self.input_path = path
            self.path_var.set(path)
            self._log(f"Обрано файл: {path}")

    # ---------- rules ----------
    def add_rule_dialog(self):
        dlg = RuleDialog(self)
        self.wait_window(dlg)
        if dlg.result is not None:
            rule = dlg.result
            self.rules.append(rule)
            self.tree.insert("", "end", values=(rule.tag, rule.attr_name, rule.attr_value, rule.column_name))
            self._log(f"Додано правило: {rule}")

    def delete_selected_rule(self):
        sel = self.tree.selection()
        if not sel:
            return
        for item in sel:
            idx = self.tree.index(item)
            self.tree.delete(item)
            if 0 <= idx < len(self.rules):
                removed = self.rules.pop(idx)
                self._log(f"Видалено правило: {removed}")

    # ---------- run ----------
    def start_processing(self):
        if not self.input_path:
            messagebox.showwarning("Файл не обрано", "Будь ласка, оберіть вхідний файл.")
            return
        if not self.rules:
            messagebox.showwarning("Немає правил", "Додайте хоча б одне правило парсингу.")
            return

        # запускаємо в окремому потоці, щоб GUI не зависав
        t = threading.Thread(target=self._process_worker, daemon=True)
        t.start()

    def _process_worker(self):
        try:
            self._set_status("Зчитування файлу...")
            df = read_input(self.input_path)
            validate_input_df(df)

            # підготуємо колонки під результати
            col_names = [r.column_name for r in self.rules]
            ensure_result_columns(df, col_names)

            total = len(df)
            if total == 0:
                self._set_status("Порожній файл")
                return

            self._set_progress(0, total)
            self._log(f"Рядків для обробки: {total}")

            # основний цикл
            for i, row in df.iterrows():
                url = str(row["url_link"])
                try:
                    soup = fetch_html(url)
                    # для кожного правила вичисляємо значення
                    for r in self.rules:
                        value = extract_value(soup, r)
                        df.at[i, r.column_name] = value
                except PageFetchError as e:
                    for r in self.rules:
                        df.at[i, r.column_name] = "Page not accessible"
                    self._log(f"[{i}] {url} → помилка: {e}")

                # оновлюємо прогрес
                self._set_progress(i + 1, total)

            self._set_status("Збереження результату...")
            out_path = save_output(df, self.input_path)
            self._set_status(f"Готово: {out_path}")
            self._log(f"Файл збережено: {out_path}")

        except Exception as e:
            self._set_status("Помилка")
            self._log(f"ПОМИЛКА: {e}", error=True)

    # ---------- helpers ----------
    def _log(self, msg: str, error: bool = False):
        self.log.configure(state="normal")
        self.log.insert("end", ("[ERR] " if error else "") + msg + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _set_status(self, text: str):
        self.status_var.set(text)

    def _set_progress(self, current: int, total: int):
        self.progress["maximum"] = total
        self.progress["value"] = current


class RuleDialog(tk.Toplevel):
    def __init__(self, master: App):
        super().__init__(master)
        self.title("Нове правило")
        self.resizable(False, False)
        self.result = None

        self.var_tag = tk.StringVar()
        self.var_attr = tk.StringVar()
        self.var_value = tk.StringVar()
        self.var_col = tk.StringVar()

        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="HTML тег (напр. h3, div, p):").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=self.var_tag, width=40).grid(row=0, column=1, pady=4)

        ttk.Label(frm, text="Атрибут (напр. class, id):").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=self.var_attr, width=40).grid(row=1, column=1, pady=4)

        ttk.Label(frm, text="Значення атрибуту:").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=self.var_value, width=40).grid(row=2, column=1, pady=4)

        ttk.Label(frm, text="Назва колонки у файлі:").grid(row=3, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=self.var_col, width=40).grid(row=3, column=1, pady=4)

        btns = ttk.Frame(frm)
        btns.grid(row=4, column=0, columnspan=2, pady=10)
        ttk.Button(btns, text="Додати", command=self._ok).pack(side="left", padx=6)
        ttk.Button(btns, text="Скасувати", command=self.destroy).pack(side="left", padx=6)

        self.grab_set()
        self.transient(master)
        self.focus()

    def _ok(self):
        tag = self.var_tag.get().strip()
        col = self.var_col.get().strip()
        if not tag or not col:
            messagebox.showwarning("Незаповнені поля", "Потрібні принаймні тег і назва колонки.")
            return
        self.result = Rule(
            tag=tag,
            attr_name=self.var_attr.get().strip(),
            attr_value=self.var_value.get().strip(),
            column_name=col,
        )
        self.destroy()


if __name__ == "__main__":
    app = App()
    app.mainloop()
