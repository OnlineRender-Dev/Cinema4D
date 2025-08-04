import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import json

class JSONEditor:
    def __init__(self, root):
        self.root = root
        self.root.title("JSON Video Editor")
        self.root.geometry("1150x650")

        self.all_data = []       # master dataset
        self.data = []           # currently displayed
        self.check_states = {}
        self.duplicates = set()

        self.min_duration_var = tk.StringVar()
        self.search_var = tk.StringVar()
        self.editing_entry = None
        self.sort_column = None
        self.sort_reverse = False
        self._drag_checking = None

        self.setup_ui()

    def setup_ui(self):
        # Top control bar
        top = tk.Frame(self.root)
        top.pack(fill=tk.X, padx=10, pady=5)

        tk.Button(top, text="Load JSON", command=self.load_json).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="Add JSON", command=self.add_json).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="Delete Duplicates", command=self.delete_duplicates).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="Delete Unchecked", command=self.delete_unchecked).pack(side=tk.LEFT, padx=5)
        tk.Button(top, text="Save As...", command=self.save_json).pack(side=tk.LEFT, padx=5)

        tk.Label(top, text="Min Duration (MM:SS):").pack(side=tk.LEFT, padx=(20, 5))
        tk.Entry(top, textvariable=self.min_duration_var, width=8).pack(side=tk.LEFT)
        tk.Button(top, text="Apply Filter", command=self.apply_duration_filter).pack(side=tk.LEFT, padx=5)

        tk.Label(top, text="Search:").pack(side=tk.LEFT, padx=(20, 5))
        tk.Entry(top, textvariable=self.search_var, width=20).pack(side=tk.LEFT)
        tk.Button(top, text="Filter", command=self.apply_search_filter).pack(side=tk.LEFT, padx=2)
        tk.Button(top, text="Clear", command=self.clear_filters).pack(side=tk.LEFT)

        # Treeview + Scrollbar
        container = tk.Frame(self.root)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ("checkbox", "title", "channel", "views", "duration", "upload_date")
        self.tree = ttk.Treeview(container, columns=columns, show="headings", height=25)
        vsb = ttk.Scrollbar(container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        for col in columns:
            self.tree.heading(col, text=col.capitalize(), command=lambda c=col: self.sort_by_column(c))

        self.tree.column("checkbox", width=40, anchor=tk.CENTER)
        self.tree.column("title", width=300, anchor=tk.W)
        self.tree.column("channel", width=150, anchor=tk.W)
        self.tree.column("views", width=80, anchor=tk.E)
        self.tree.column("duration", width=80, anchor=tk.CENTER)
        self.tree.column("upload_date", width=100, anchor=tk.CENTER)

        self.tree.tag_configure("duplicate", background="#ffdddd")

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.bind("<Button-1>", self.on_tree_click)
        self.tree.bind("<ButtonPress-1>", self.on_mouse_down)
        self.tree.bind("<B1-Motion>", self.on_mouse_drag)
        self.tree.bind("<ButtonRelease-1>", self.on_mouse_up)

    def load_json(self):
        path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if not path:
            return
        with open(path, 'r', encoding='utf-8') as f:
            self.all_data = json.load(f)
        self.data = self.all_data.copy()
        self.find_duplicates()
        self.populate_tree()

    def add_json(self):
        path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if not path:
            return
        with open(path, 'r', encoding='utf-8') as f:
            new_data = json.load(f)
        self.all_data.extend(new_data)
        self.data = self.all_data.copy()
        self.find_duplicates()
        self.populate_tree()

    def delete_duplicates(self):
        seen = set()
        unique = []
        for item in self.data:
            url = item.get("url")
            if not url or url not in seen:
                unique.append(item)
                seen.add(url)
        self.data = unique
        self.find_duplicates()
        self.populate_tree()

    def delete_unchecked(self):
        self.data = [item for item in self.data if self.check_states.get(item.get("url", ""), True)]
        self.find_duplicates()
        self.populate_tree()

    def find_duplicates(self):
        seen = set()
        self.duplicates = set()
        for item in self.data:
            url = item.get("url")
            if url in seen:
                self.duplicates.add(url)
            else:
                seen.add(url)

    def populate_tree(self):
        self.tree.delete(*self.tree.get_children())
        for idx, item in enumerate(self.data):
            iid = str(idx)
            url = item.get("url", f"row_{iid}")
            checked = self.check_states.get(url, True)
            self.check_states[url] = checked
            is_dup = url in self.duplicates
            tags = ("duplicate",) if is_dup else ()
            self.tree.insert("", "end", iid=iid, tags=tags,
                             values=(
                                 "☑" if checked else "☐",
                                 item.get("title", ""),
                                 item.get("channel", ""),
                                 item.get("views", ""),
                                 item.get("duration", ""),
                                 item.get("upload_date", "")
                             ))

    def toggle_checkbox(self, row_id):
        idx = int(row_id)
        url = self.data[idx].get("url", f"row_{row_id}")
        current = self.check_states.get(url, True)
        self.check_states[url] = not current
        self.tree.set(row_id, "checkbox", "☑" if not current else "☐")

    def on_tree_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell":
            return
        row_id = self.tree.identify_row(event.y)
        col_id = self.tree.identify_column(event.x)
        if not row_id or not col_id:
            return
        col_index = int(col_id[1:]) - 1
        editable_columns = [2, 4, 5]
        if col_index == 0:
            self.toggle_checkbox(row_id)
            return
        if col_index not in editable_columns:
            return
        column_name = self.tree["columns"][col_index]
        bbox = self.tree.bbox(row_id, column_name)
        if not bbox:
            return
        x, y, w, h = bbox
        value = self.tree.set(row_id, column_name)
        self.editing_entry = tk.Entry(self.tree)
        self.editing_entry.place(x=x, y=y, width=w, height=h)
        self.editing_entry.insert(0, value)
        self.editing_entry.focus()

        def save_edit(event=None):
            new_value = self.editing_entry.get()
            self.tree.set(row_id, column_name, new_value)
            self.editing_entry.destroy()
            self.editing_entry = None
            idx = int(row_id)
            key_map = {
                "channel": "channel",
                "duration": "duration",
                "upload_date": "upload_date"
            }
            data_key = key_map.get(column_name)
            if data_key:
                self.data[idx][data_key] = new_value
                self.find_duplicates()
                self.populate_tree()

        def cancel_edit(event=None):
            if self.editing_entry:
                self.editing_entry.destroy()
                self.editing_entry = None

        self.editing_entry.bind("<Return>", save_edit)
        self.editing_entry.bind("<Escape>", cancel_edit)
        self.editing_entry.bind("<FocusOut>", cancel_edit)

    def on_mouse_down(self, event):
        region = self.tree.identify("region", event.x, event.y)
        col = self.tree.identify_column(event.x)
        if region == "cell" and col == "#1":
            row_id = self.tree.identify_row(event.y)
            if row_id:
                idx = int(row_id)
                url = self.data[idx].get("url", f"row_{row_id}")
                self._drag_checking = not self.check_states.get(url, True)
                self.toggle_checkbox(row_id)

    def on_mouse_drag(self, event):
        if self._drag_checking is None:
            return
        row_id = self.tree.identify_row(event.y)
        col = self.tree.identify_column(event.x)
        if row_id and col == "#1":
            idx = int(row_id)
            url = self.data[idx].get("url", f"row_{row_id}")
            if self.check_states.get(url, True) != self._drag_checking:
                self.check_states[url] = self._drag_checking
                self.tree.set(row_id, "checkbox", "☑" if self._drag_checking else "☐")

    def on_mouse_up(self, event):
        self._drag_checking = None

    def save_json(self):
        if not self.data:
            messagebox.showinfo("No Data", "Nothing to save.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
            messagebox.showinfo("Saved", f"Data saved to:\n{path}")
        except Exception as e:
            messagebox.showerror("Save Failed", str(e))

    def apply_duration_filter(self):
        min_input = self.min_duration_var.get().strip()
        if not min_input:
            self.data = self.all_data.copy()
        else:
            min_seconds = self.duration_to_seconds(min_input)
            self.data = [
                item for item in self.all_data
                if self.duration_to_seconds(item.get("duration", "0:00")) >= min_seconds
            ]
        self.find_duplicates()
        self.populate_tree()

    def apply_search_filter(self):
        query = self.search_var.get().strip().lower()
        self.data = [
            item for item in self.all_data
            if query in item.get("title", "").lower()
            or query in item.get("channel", "").lower()
            or query in item.get("url", "").lower()
        ]
        self.find_duplicates()
        self.populate_tree()

    def clear_filters(self):
        self.search_var.set("")
        self.min_duration_var.set("")
        self.data = self.all_data.copy()
        self.find_duplicates()
        self.populate_tree()

    def duration_to_seconds(self, duration_str):
        parts = duration_str.strip().split(":")
        try:
            parts = [int(p) for p in parts]
            if len(parts) == 2:
                return parts[0] * 60 + parts[1]
            elif len(parts) == 3:
                return parts[0] * 3600 + parts[1] * 60 + parts[2]
        except:
            pass
        return 0

    def sort_by_column(self, col):
        col_index_map = {
            "checkbox": None,
            "title": "title",
            "channel": "channel",
            "views": "views",
            "duration": "duration",
            "upload_date": "upload_date"
        }

        data_key = col_index_map.get(col)
        if not data_key:
            return

        reverse = False if self.sort_column != col else not self.sort_reverse
        self.sort_column = col
        self.sort_reverse = reverse

        def sort_key(item):
            val = item.get(data_key, "")
            if data_key == "views":
                try:
                    return int(val)
                except:
                    return 0
            elif data_key == "duration":
                return self.duration_to_seconds(val)
            else:
                return str(val).lower()

        self.data.sort(key=sort_key, reverse=reverse)
        self.populate_tree()

if __name__ == "__main__":
    root = tk.Tk()
    app = JSONEditor(root)
    root.mainloop()
