import os
from PIL import Image
import tkinter as tk
from tkinter import filedialog, ttk, messagebox, scrolledtext
import threading

def compress_images(input_folder, output_folder, quality, log_callback, update_progress):
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    jpg_files = [f for f in os.listdir(input_folder) if f.lower().endswith(".jpg")]
    total = len(jpg_files)
    success = 0
    failed = 0

    for i, file in enumerate(jpg_files, 1):
        input_path = os.path.join(input_folder, file)
        output_path = os.path.join(output_folder, file)
        try:
            img = Image.open(input_path)
            img.save(output_path, format='JPEG', quality=quality, optimize=True)
            log_callback(f"[{i}/{total}] ✓ Compressed: {file} → {output_path}\n")
            success += 1
        except Exception as e:
            log_callback(f"[{i}/{total}] ✗ Failed: {file} ({e})\n")
            failed += 1

        update_progress(i, total, success, failed)

    log_callback(f"\n✅ Done. Compressed: {success}, Failed: {failed}, Total: {total}\n")

def main():
    def browse_input():
        folder = filedialog.askdirectory(title="Select Folder with Original Thumbnails")
        if folder:
            input_folder_var.set(folder)

    def browse_output():
        folder = filedialog.askdirectory(title="Select Output Folder for Compressed Thumbnails")
        if folder:
            output_folder_var.set(folder)

    def start_compression():
        input_folder = input_folder_var.get()
        output_folder = output_folder_var.get()
        try:
            quality = int(quality_var.get())
            if not (1 <= quality <= 95):
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Quality", "Please enter a value between 1 and 95.")
            return

        if not input_folder or not os.path.exists(input_folder):
            messagebox.showerror("Invalid Folder", "Please select a valid input folder.")
            return

        if not output_folder:
            messagebox.showerror("Invalid Folder", "Please select an output folder.")
            return

        log_output.delete(1.0, tk.END)
        progress_var.set(0)
        status_var.set("Starting...")

        def update_progress(count, total, ok, fail):
            progress = int((count / total) * 100)
            progress_var.set(progress)
            status_var.set(f"Compressed: {ok} / {total} ({fail} failed)")

        threading.Thread(
            target=compress_images,
            args=(input_folder, output_folder, quality, lambda msg: log_output.insert(tk.END, msg), update_progress),
            daemon=True
        ).start()

    # GUI setup
    root = tk.Tk()
    root.title("Thumbnail Compressor")
    root.geometry("700x500")
    root.resizable(False, False)

    input_folder_var = tk.StringVar()
    output_folder_var = tk.StringVar()
    quality_var = tk.StringVar(value="70")
    progress_var = tk.IntVar()
    status_var = tk.StringVar(value="Idle.")

    # Input folder
    tk.Label(root, text="Original Thumbnail Folder:").pack(anchor="w", padx=10, pady=(10, 0))
    frame1 = tk.Frame(root)
    frame1.pack(fill="x", padx=10)
    tk.Entry(frame1, textvariable=input_folder_var, width=50).pack(side="left", fill="x", expand=True)
    tk.Button(frame1, text="Browse", command=browse_input).pack(side="left", padx=5)

    # Output folder
    tk.Label(root, text="Output Folder for Compressed Images:").pack(anchor="w", padx=10, pady=(10, 0))
    frame2 = tk.Frame(root)
    frame2.pack(fill="x", padx=10)
    tk.Entry(frame2, textvariable=output_folder_var, width=50).pack(side="left", fill="x", expand=True)
    tk.Button(frame2, text="Browse", command=browse_output).pack(side="left", padx=5)

    # Quality slider
    tk.Label(root, text="JPEG Quality (1-95, lower = smaller size):").pack(anchor="w", padx=10, pady=(10, 0))
    tk.Entry(root, textvariable=quality_var).pack(fill="x", padx=10)

    # Start button
    tk.Button(root, text="Start Compression", command=start_compression).pack(pady=10)

    # Progress bar and status
    progress_frame = tk.Frame(root)
    progress_frame.pack(fill="x", padx=10)
    ttk.Progressbar(progress_frame, variable=progress_var, maximum=100).pack(fill="x", expand=True)
    tk.Label(progress_frame, textvariable=status_var).pack(anchor="w")

    # Log output
    log_output = scrolledtext.ScrolledText(root, wrap=tk.WORD, height=15)
    log_output.pack(fill="both", expand=True, padx=10, pady=10)

    root.mainloop()

if __name__ == "__main__":
    main()
