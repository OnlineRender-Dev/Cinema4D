import tkinter as tk
from tkinter import filedialog, messagebox
import os
import json

class ThumbnailCheckerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Thumbnail Cleanup Tool")

        self.referenced_thumbs = set()
        self.thumb_folder = ""
        self.extra_thumbs = []
        self.folder_files = []

        self.build_ui()

    def build_ui(self):
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack(fill='both', expand=True)

        tk.Button(frame, text="Load JSON", command=self.load_json).grid(row=0, column=0, padx=5, pady=5)
        tk.Button(frame, text="Select Thumbnail Folder", command=self.select_thumb_folder).grid(row=0, column=1, padx=5, pady=5)

        self.listbox = tk.Listbox(frame, selectmode=tk.MULTIPLE, width=60, height=20)
        self.listbox.grid(row=1, column=0, columnspan=2, sticky='nsew', padx=5, pady=5)

        scrollbar = tk.Scrollbar(frame, orient='vertical', command=self.listbox.yview)
        scrollbar.grid(row=1, column=2, sticky='ns')
        self.listbox.config(yscrollcommand=scrollbar.set)

        tk.Button(frame, text="Delete Selected", command=self.delete_selected).grid(row=2, column=0, padx=5, pady=5, sticky='ew')
        tk.Button(frame, text="Delete All Extras", command=self.delete_all).grid(row=2, column=1, padx=5, pady=5, sticky='ew')

        self.stats_label = tk.Label(frame, text="📊 Stats will appear here after loading JSON and selecting folder.", anchor='w', justify='left')
        self.stats_label.grid(row=3, column=0, columnspan=3, sticky='w', padx=5, pady=10)

        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(1, weight=1)

    def load_json(self):
        file_path = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
        if not file_path:
            return
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.referenced_thumbs = self.extract_thumbnails(data)
            messagebox.showinfo("Loaded", f"{len(self.referenced_thumbs)} thumbnails found in JSON.")
            self.scan_folder()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load JSON:\n{e}")

    def extract_thumbnails(self, data):
        thumbs = set()
        if isinstance(data, list):
            for item in data:
                thumb = item.get("thumbnail")
                if thumb:
                    thumbs.add(os.path.basename(thumb))
        elif isinstance(data, dict):
            thumb = data.get("thumbnail")
            if thumb:
                thumbs.add(os.path.basename(thumb))
        return thumbs

    def select_thumb_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.thumb_folder = folder
            self.scan_folder()

    def scan_folder(self):
        if not self.thumb_folder:
            return

        self.folder_files = [f for f in os.listdir(self.thumb_folder) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]

        self.extra_thumbs = [f for f in self.folder_files if f not in self.referenced_thumbs]

        self.update_listbox()
        self.update_stats()

    def update_listbox(self):
        self.listbox.delete(0, tk.END)
        for f in self.extra_thumbs:
            self.listbox.insert(tk.END, f)

    def update_stats(self):
        json_count = len(self.referenced_thumbs)
        folder_count = len(self.folder_files)
        extra_count = len(self.extra_thumbs)

        self.stats_label.config(
            text=(
                f"📁 Total thumbnails in folder: {folder_count}\n"
                f"📄 Total thumbnails in JSON: {json_count}\n"
                f"❌ Extra thumbnails not in JSON: {extra_count}"
            )
        )

    def delete_selected(self):
        selected = [self.listbox.get(i) for i in self.listbox.curselection()]
        if not selected:
            return
        for fname in selected:
            try:
                os.remove(os.path.join(self.thumb_folder, fname))
            except Exception as e:
                messagebox.showerror("Error", f"Could not delete {fname}:\n{e}")
        self.scan_folder()

    def delete_all(self):
        if not self.extra_thumbs:
            return
        confirm = messagebox.askyesno("Confirm", f"Delete all {len(self.extra_thumbs)} extra thumbnails?")
        if confirm:
            for fname in self.extra_thumbs:
                try:
                    os.remove(os.path.join(self.thumb_folder, fname))
                except Exception as e:
                    messagebox.showerror("Error", f"Could not delete {fname}:\n{e}")
            self.scan_folder()

if __name__ == "__main__":
    root = tk.Tk()
    app = ThumbnailCheckerApp(root)
    root.mainloop()
