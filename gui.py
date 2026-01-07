import threading
import queue
import tkinter as tk
from tkinter import ttk, messagebox
import requests

API_BASE = "http://127.0.0.1:8000"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Quotes Manager")
        self.geometry("800x600")

        self.q = queue.Queue()
        self.selected_id = None

        self._build_ui()
        self._set_status("Ready.")
        self.refresh_async()
        self.after(100, self._process_queue)

    def _build_ui(self):
        top = ttk.Frame(self)
        top.pack(fill="both", expand=True, padx=10, pady=10)

        columns = ("id", "author", "text", "tags")
        self.tree = ttk.Treeview(top, columns=columns, show="headings", height=12)
        for c, title in zip(columns, ("ID", "Author", "Text", "Tags")):
            self.tree.heading(c, text=title)

        self.tree.column("id", width=60, anchor="center")
        self.tree.column("author", width=140, anchor="w")
        self.tree.column("text", width=360, anchor="w")
        self.tree.column("tags", width=200, anchor="w")

        yscroll = ttk.Scrollbar(top, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=yscroll.set)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        self.tree.pack(side="left", fill="both", expand=True)
        yscroll.pack(side="right", fill="y")

        mid = ttk.LabelFrame(self, text="Create / Edit")
        mid.pack(fill="x", padx=10, pady=(0, 10))

        ttk.Label(mid, text="Author:").grid(row=0, column=0, sticky="w", padx=8, pady=6)
        self.author_var = tk.StringVar()
        ttk.Entry(mid, textvariable=self.author_var, width=40).grid(row=0, column=1, sticky="we", padx=8, pady=6)

        ttk.Label(mid, text="Tags:").grid(row=0, column=2, sticky="w", padx=8, pady=6)
        self.tags_var = tk.StringVar()
        ttk.Entry(mid, textvariable=self.tags_var, width=40).grid(row=0, column=3, sticky="we", padx=8, pady=6)

        ttk.Label(mid, text="Text:").grid(row=1, column=0, sticky="nw", padx=8, pady=6)
        self.text_box = tk.Text(mid, height=5, wrap="word")
        self.text_box.grid(row=1, column=1, columnspan=3, sticky="we", padx=8, pady=6)

        mid.columnconfigure(1, weight=1)
        mid.columnconfigure(3, weight=1)

        btns = ttk.Frame(self)
        btns.pack(fill="x", padx=10)

        self.refresh_btn = ttk.Button(btns, text="Refresh", command=self.refresh_async)
        self.create_btn = ttk.Button(btns, text="Create", command=self.create_async)
        self.update_btn = ttk.Button(btns, text="Update", command=self.update_async, state="disabled")
        self.delete_btn = ttk.Button(btns, text="Delete", command=self.delete_async, state="disabled")
        self.clear_btn = ttk.Button(btns, text="Clear", command=self.clear_form)

        for b in (self.refresh_btn, self.create_btn, self.update_btn, self.delete_btn, self.clear_btn):
            b.pack(side="left", padx=5, pady=8)

        self.status_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.status_var, anchor="w").pack(fill="x", padx=10, pady=(0, 8))

    def _set_status(self, msg: str):
        self.status_var.set(msg)

    def _set_buttons_busy(self, busy: bool):
        state = "disabled" if busy else "normal"
        self.refresh_btn.config(state=state)
        self.create_btn.config(state=state)
        self.clear_btn.config(state=state)

        if busy or self.selected_id is None:
            self.update_btn.config(state="disabled")
            self.delete_btn.config(state="disabled")
        else:
            self.update_btn.config(state="normal")
            self.delete_btn.config(state="normal")

    def on_select(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        values = self.tree.item(sel[0]).get("values", [])
        if len(values) != 4:
            return

        qid, author, text, tags = values
        self.selected_id = int(qid)

        self.author_var.set(author)
        self.tags_var.set(tags)
        self.text_box.delete("1.0", "end")
        self.text_box.insert("1.0", text)

        self._set_buttons_busy(False)
        self._set_status(f"Selected ID={self.selected_id}")

    def clear_form(self):
        self.selected_id = None
        self.author_var.set("")
        self.tags_var.set("")
        self.text_box.delete("1.0", "end")
        self.tree.selection_remove(self.tree.selection())
        self.update_btn.config(state="disabled")
        self.delete_btn.config(state="disabled")
        self._set_status("Cleared.")

    def _fill_tree(self, quotes):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for q in quotes:
            self.tree.insert("", "end", values=(q["id"], q["author"], q["text"], q.get("tags", "")))

    def _get_form_payload(self):
        author = self.author_var.get().strip()
        tags = self.tags_var.get().strip()
        text = self.text_box.get("1.0", "end").strip()

        if not text:
            messagebox.showwarning("Warning", "Text cannot be empty.")
            return None
        if not author:
            messagebox.showwarning("Warning", "Author cannot be empty.")
            return None
        return {"text": text, "author": author, "tags": tags}

    # ---------- async ----------
    def refresh_async(self):
        self._set_status("Refreshing...")
        self._set_buttons_busy(True)
        threading.Thread(target=self._refresh_worker, daemon=True).start()

    def create_async(self):
        payload = self._get_form_payload()
        if payload is None:
            return
        self._set_status("Creating...")
        self._set_buttons_busy(True)
        threading.Thread(target=self._create_worker, args=(payload,), daemon=True).start()

    def update_async(self):
        if self.selected_id is None:
            messagebox.showwarning("Warning", "Please select a row to update.")
            return
        payload = self._get_form_payload()
        if payload is None:
            return
        self._set_status(f"Updating ID={self.selected_id}...")
        self._set_buttons_busy(True)
        threading.Thread(target=self._update_worker, args=(self.selected_id, payload), daemon=True).start()

    def delete_async(self):
        if self.selected_id is None:
            messagebox.showwarning("Warning", "Please select a row to delete.")
            return
        if not messagebox.askyesno("Confirm", f"Delete ID={self.selected_id}?"):
            return
        self._set_status(f"Deleting ID={self.selected_id}...")
        self._set_buttons_busy(True)
        threading.Thread(target=self._delete_worker, args=(self.selected_id,), daemon=True).start()

    # ---------- workers ----------
    def _refresh_worker(self):
        try:
            r = requests.get(f"{API_BASE}/quotes", timeout=10)
            r.raise_for_status()
            self.q.put(("refresh_ok", r.json()))
        except Exception as e:
            self.q.put(("error", f"Refresh failed: {e}"))

    def _create_worker(self, payload):
        try:
            r = requests.post(f"{API_BASE}/quotes", json=payload, timeout=10)
            r.raise_for_status()
            self.q.put(("create_ok", r.json()))
        except Exception as e:
            self.q.put(("error", f"Create failed: {e}"))

    def _update_worker(self, qid, payload):
        try:
            r = requests.put(f"{API_BASE}/quotes/{qid}", json=payload, timeout=10)
            if r.status_code == 404:
                self.q.put(("error", "Update failed: Quote not found"))
                return
            r.raise_for_status()
            self.q.put(("update_ok", r.json()))
        except Exception as e:
            self.q.put(("error", f"Update failed: {e}"))

    def _delete_worker(self, qid):
        try:
            r = requests.delete(f"{API_BASE}/quotes/{qid}", timeout=10)
            if r.status_code == 404:
                self.q.put(("error", "Delete failed: Quote not found"))
                return
            r.raise_for_status()
            self.q.put(("delete_ok", r.json()))
        except Exception as e:
            self.q.put(("error", f"Delete failed: {e}"))

    def _process_queue(self):
        try:
            while True:
                kind, payload = self.q.get_nowait()

                if kind == "refresh_ok":
                    self._fill_tree(payload)
                    self._set_status(f"Loaded {len(payload)} quotes.")
                    self._set_buttons_busy(False)

                elif kind == "create_ok":
                    self._set_status(f"Created ID={payload.get('id')}. Refreshing...")
                    self.clear_form()
                    self.refresh_async()

                elif kind == "update_ok":
                    self._set_status(f"Updated ID={payload.get('id')}. Refreshing...")
                    self.refresh_async()

                elif kind == "delete_ok":
                    self._set_status("Deleted successfully. Refreshing...")
                    self.clear_form()
                    self.refresh_async()

                elif kind == "error":
                    self._set_buttons_busy(False)
                    messagebox.showerror("Error", payload)
                    self._set_status(payload)

        except queue.Empty:
            pass

        self.after(100, self._process_queue)


if __name__ == "__main__":
    App().mainloop()
