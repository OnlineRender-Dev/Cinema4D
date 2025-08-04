import os
import json
import time
import requests
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
from collections import OrderedDict

def process_json(json_path, delay, log_callback, update_progress):
    thumbs_dir = "thumbs"
    os.makedirs(thumbs_dir, exist_ok=True)

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            videos = json.load(f)
    except Exception as e:
        log_callback(f"✗ Failed to load JSON: {e}\n")
        return

    updated_videos = []
    total = len(videos)
    success = 0
    failed = 0

    for i, video in enumerate(videos, 1):
        try:
            title = video.get("title", f"video_{i}")
            old_thumb = video.get("thumbnail", "")
            video_id = old_thumb.split("/vi/")[1].split("/")[0]
            local_thumb_path = f"thumbs/{video_id}.jpg"
            fallback_url = old_thumb
            image_url = f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"
            save_path = os.path.join(thumbs_dir, f"{video_id}.jpg")

            log_callback(f"[{i}/{total}] Downloading: {title}\n")
            try:
                response = requests.get(image_url, timeout=10)
                response.raise_for_status()
                with open(save_path, "wb") as f_out:
                    f_out.write(response.content)
                log_callback(f"    ✓ Saved to: {save_path}\n")
                success += 1
            except Exception as e:
                log_callback(f"    ✗ Failed to download: {e}\n")
                failed += 1

            # Rebuild ordered entry
            ordered = OrderedDict()
            for key, value in video.items():
                if key == "thumbnail":
                    ordered["thumbnail"] = local_thumb_path
                elif key == "url":
                    ordered["url"] = value
                    ordered["fallback_thumbnail"] = fallback_url
                elif key != "thumbnail":
                    ordered[key] = value

            updated_videos.append(ordered)
        except Exception as e:
            log_callback(f"[{i}] ✗ Failed to process entry: {e}\n")
            failed += 1

        update_progress(i, total, success, failed)
        time.sleep(delay)

    save_path = filedialog.asksaveasfilename(
        defaultextension=".json",
        filetypes=[("JSON Files", "*.json")],
        title="Save Updated JSON"
    )
    if save_path:
        try:
            with open(save_path, "w", encoding="utf-8") as f:
                json.dump(updated_videos, f, indent=2)
            log_callback(f"\n✅ Updated JSON saved to: {save_path}\n")
        except Exception as e:
            log_callback(f"\n✗ Failed to save updated JSON: {e}\n")

# GUI setup
def main():
    def browse_file():
        path = filedialog.askopenfilename(filetypes=[("JSON Files", "*.json")])
        if path:
            json_path_var.set(path)

    def start_process():
        path = json_path_var.get()
        try:
            delay = float(delay_var.get())
            if delay < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Delay", "Please enter a valid delay in seconds (>= 0).")
            return

        if not path or not os.path.exists(path):
            messagebox.showerror("Missing File", "Please select a valid JSON file.")
            return

        log_output.delete(1.0, tk.END)
        progress_var.set(0)
        status_var.set("Starting...")

        def update_progress(count, total, ok, fail):
            progress = int((count / total) * 100)
            progress_var.set(progress)
            status_var.set(f"Downloaded: {ok} / {total} ({fail} failed)")

        threading.Thread(
            target=process_json,
            args=(path, delay, lambda msg: log_output.insert(tk.END, msg), update_progress),
            daemon=True
        ).start()

    root = tk.Tk()
    root.title("YouTube Thumbnail Downloader + JSON Updater")
    root.geometry("700x500")
    root.resizable(False, False)

    json_path_var = tk.StringVar()
    delay_var = tk.StringVar(value="1.5")
    progress_var = tk.IntVar()
    status_var = tk.StringVar(value="Idle.")

    # Layout
    tk.Label(root, text="Select JSON File:").pack(anchor="w", padx=10, pady=(10, 0))
    frame1 = tk.Frame(root)
    frame1.pack(fill="x", padx=10)
    tk.Entry(frame1, textvariable=json_path_var, width=50).pack(side="left", fill="x", expand=True)
    tk.Button(frame1, text="Browse", command=browse_file).pack(side="left", padx=5)

    tk.Label(root, text="Delay between downloads (seconds):").pack(anchor="w", padx=10, pady=(10, 0))
    tk.Entry(root, textvariable=delay_var).pack(fill="x", padx=10)

    tk.Button(root, text="Start Download + Update", command=start_process).pack(pady=10)

    progress_frame = tk.Frame(root)
    progress_frame.pack(fill="x", padx=10)
    ttk.Progressbar(progress_frame, variable=progress_var, maximum=100).pack(fill="x", expand=True)
    tk.Label(progress_frame, textvariable=status_var).pack(anchor="w")

    log_output = scrolledtext.ScrolledText(root, wrap=tk.WORD, height=15)
    log_output.pack(fill="both", expand=True, padx=10, pady=10)

    root.mainloop()

if __name__ == "__main__":
    main()
