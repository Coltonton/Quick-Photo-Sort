import os
import shutil
import json
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
import re

#os.makedirs("mappings", exist_ok=True)

class KeyMappingPopup(tk.Toplevel):
    last_folder = ""

    def __init__(self, master, current_mappings, callback):
        super().__init__(master)
        self.title("Map Keys to Folders")
        self.callback = callback
        self.geometry("600x400")
        self.resizable(True, True)
        self.mappings = current_mappings.copy()

        tk.Label(self, text="Key → Folder Mappings", font=("Arial", 12, "bold")).pack(pady=5)

        self.list_frame = tk.Frame(self)
        self.list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.canvas = tk.Canvas(self.list_frame)
        self.scrollbar = tk.Scrollbar(self.list_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas)
        self.scrollable_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.update_mapping_list()

        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Add/Change Mapping", command=self.add_mapping).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Apply & Close", command=self.apply_and_close).pack(side=tk.LEFT, padx=5)

    def update_mapping_list(self):
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        for key, folder in self.mappings.items():
            frame = tk.Frame(self.scrollable_frame)
            frame.pack(fill=tk.X, pady=2)

            tk.Label(frame, text=f"'{key}' →", width=5).pack(side=tk.LEFT)
            tk.Label(frame, text=folder, fg="blue", anchor="w").pack(side=tk.LEFT, fill=tk.X, expand=True)

            def make_delete(k):
                return lambda: self.delete_mapping(k)
            tk.Button(frame, text="Delete", fg="red", command=make_delete(key)).pack(side=tk.RIGHT)

    def add_mapping(self):
        key_win = tk.Toplevel(self)
        key_win.title("Add/Change Key Mapping")
        key_win.geometry("500x200")
        key_win.resizable(True, True)

        tk.Label(key_win, text="Enter Key (single character):").pack(pady=5)

        def validate_char(P):
            return len(P) <= 1
        key_entry = tk.Entry(key_win, font=("Arial", 12), validate="key")
        key_entry['validatecommand'] = (key_entry.register(validate_char), '%P')
        key_entry.pack(pady=5, fill=tk.X, padx=10)

        folder_path = tk.StringVar(value=KeyMappingPopup.last_folder)
        tk.Label(key_win, text="Folder for this key:").pack(pady=5)
        folder_frame = tk.Frame(key_win)
        folder_frame.pack(pady=5, fill=tk.X, padx=10)

        folder_entry = tk.Entry(folder_frame, textvariable=folder_path, font=("Arial", 10))
        folder_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        def browse_folder():
            folder = filedialog.askdirectory(initialdir=KeyMappingPopup.last_folder or os.getcwd())
            if folder:
                folder_path.set(folder)
        tk.Button(folder_frame, text="Browse", command=browse_folder).pack(side=tk.LEFT, padx=5)

        def save_mapping():
            key = key_entry.get().strip()
            folder = folder_path.get()
            if key and folder:
                self.mappings[key] = folder
                KeyMappingPopup.last_folder = folder
                self.update_mapping_list()
                key_win.destroy()
        tk.Button(key_win, text="Save", command=save_mapping).pack(pady=10)

    def delete_mapping(self, key):
        if key in self.mappings:
            del self.mappings[key]
            self.update_mapping_list()

    def apply_and_close(self):
        self.callback(self.mappings)
        self.destroy()


class PhotoSorterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Photo Sorter")
        self.root.bind("<Left>", self.prev_image)
        self.root.bind("<Right>", self.next_image)
        self.root.bind("<Delete>", self.delete_image)
        self.root.bind("<BackSpace>", self.delete_image)
        self.root.geometry("1000x800")
        self.image_index = 0
        self.images = []
        self.input_folder = ""
        self.key_folders = {}
        self.delete_on_fail = tk.BooleanVar(value=False)  # Settings toggle

        # Menu bar
        self.menu_bar = tk.Menu(self.root)
        # File
        file_menu = tk.Menu(self.menu_bar, tearoff=0)
        file_menu.add_command(label="Open Folder", command=self.select_input_folder)
        file_menu.add_separator()
        file_menu.add_command(label="Save Mapping", command=self.save_key_mappings)
        file_menu.add_command(label="Load Mapping", command=self.load_key_mappings)
        file_menu.add_separator()
        file_menu.add_command(label="Send All to...", command=self.send_all_to)
        file_menu.add_command(label="Find Duplicate Photos", command=self.scan_and_delete_duplicates)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        self.menu_bar.add_cascade(label="File", menu=file_menu)
        # Edit
        edit_menu = tk.Menu(self.menu_bar, tearoff=0)
        edit_menu.add_command(label="Map Keys", command=self.open_key_mapping)
        edit_menu.add_separator()
        edit_menu.add_command(label="Remove All Keys", command=self.remove_all_keys)
        self.menu_bar.add_cascade(label="Edit", menu=edit_menu)
        # View
        view_menu = tk.Menu(self.menu_bar, tearoff=0)
        view_menu.add_command(label="Refresh Images", command=self.show_image)
        self.menu_bar.add_cascade(label="View", menu=view_menu)
        # Settings
        settings_menu = tk.Menu(self.menu_bar, tearoff=0)
        settings_menu.add_checkbutton(label="Delete on failed move", variable=self.delete_on_fail)
        self.menu_bar.add_cascade(label="Settings", menu=settings_menu)

        self.root.config(menu=self.menu_bar)

        # Left frame
        self.left_frame = tk.Frame(root)
        self.left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)
        self.folder_btn = tk.Button(self.left_frame, text="Select Input Folder", command=self.select_input_folder)
        self.folder_btn.pack(fill=tk.X)
        self.map_keys_frame = tk.Frame(self.left_frame)
        self.map_keys_frame.pack(fill=tk.X, pady=5)
        self.map_keys_btn = tk.Button(self.map_keys_frame, text="Map Keys", command=self.open_key_mapping)
        self.map_keys_btn.pack(fill=tk.X)
        self.divider = tk.Frame(self.left_frame, height=2, bd=1, relief=tk.SUNKEN)
        self.divider.pack(fill=tk.X, pady=5)

        # Keys display
        self.keys_frame = tk.Frame(self.left_frame)
        self.keys_frame.pack(expand=True, fill=tk.Y)
        self.key_buttons = []
        self.key_labels = []
        for i in range(9):
            frame = tk.Frame(self.keys_frame)
            frame.pack(expand=True, fill=tk.Y)
            btn = tk.Button(frame, text="", width=4, height=2)
            btn.pack_forget()
            self.key_buttons.append(btn)
            lbl = tk.Label(frame, text="", fg="gray", wraplength=150, justify="center")
            lbl.pack(fill=tk.X, pady=(0, 2))
            self.key_labels.append(lbl)
            if i < 8:
                sep = tk.Frame(self.keys_frame, height=1, bd=1, relief=tk.SUNKEN)
                sep.pack(fill=tk.X, pady=2)

        self.vert_divider = tk.Frame(root, width=2, bd=1, relief=tk.SUNKEN)
        self.vert_divider.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)

        # Right photo display
        self.image_frame = tk.Frame(root)
        self.image_frame.pack(side=tk.LEFT, padx=10, pady=10, expand=True, fill=tk.BOTH)
        self.image_label = tk.Label(self.image_frame, text="Folder not selected", font=("Arial", 24))
        self.image_label.pack(expand=True)
        
        self.counter_label = tk.Label(self.image_frame, text="", font=("Arial", 12))
        self.counter_label.pack(side=tk.BOTTOM, pady=5)

        self.root.bind("<Key>", self.key_press)

    # Folder selection
    def select_input_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.input_folder = folder
            self.images = [f for f in os.listdir(folder) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))]
            self.image_index = 0
            self.show_image()
        else:
            self.image_label.config(image="", text="Folder not selected")

    # Map Keys
    def open_key_mapping(self):
        KeyMappingPopup(self.root, self.key_folders, self.apply_key_mappings)

    # Apply mappings
    def apply_key_mappings(self, mappings):
        self.key_folders = mappings
        for i, btn in enumerate(self.key_buttons):
            btn.pack_forget()
            btn.config(text="")
        for lbl in self.key_labels:
            lbl.config(text="")
        for i, (key, folder) in enumerate(mappings.items()):
            if i < len(self.key_buttons):
                self.key_buttons[i].config(text=key)
                self.key_buttons[i].pack(pady=(2,0))
                self.key_labels[i].config(text=folder)

    # Remove all keys
    def remove_all_keys(self):
        self.key_folders.clear()
        for btn in self.key_buttons:
            btn.pack_forget()
            btn.config(text="")
        for lbl in self.key_labels:
            lbl.config(text="")

    # Show image
    def show_image(self):
        if not self.input_folder or not self.images or self.image_index >= len(self.images):
            self.image_label.config(image="", text="Folder not selected", font=("Arial", 28))
            self.counter_label.config(text="")
        else:
            image_path = os.path.join(self.input_folder, self.images[self.image_index])
            if not os.path.exists(image_path):
                self.image_index += 1
                self.show_image()
                return
            img = Image.open(image_path)
            img.thumbnail((900, 900))
            self.tk_img = ImageTk.PhotoImage(img)
            self.image_label.config(image=self.tk_img, text="")
            # Update counter
            self.counter_label.config(text=f"Image {self.image_index + 1} of {len(self.images)}")

    # Show Next Image
    def next_image(self, event=None):
        if self.images:
            self.image_index = min(len(self.images) - 1, self.image_index + 1)
            self.show_image()

    # Show Previous Image
    def prev_image(self, event=None):
        if self.images:
            self.image_index = max(0, self.image_index - 1)
            self.show_image()

    # Key press handling
    def key_press(self, event):
        key = event.char
        if key in self.key_folders and self.image_index < len(self.images):
            src = os.path.join(self.input_folder, self.images[self.image_index])
            dst_folder = self.key_folders[key]
            dst = os.path.join(dst_folder, self.images[self.image_index])
            try:
                if not os.path.exists(dst_folder):
                    raise FileNotFoundError(f"Destination folder {dst_folder} does not exist")
                shutil.move(src, dst)
            except Exception as e:
                if self.delete_on_fail.get():
                    os.remove(src)
                else:
                    messagebox.showwarning("Move Failed", f"Could not move {src} to {dst_folder}:\n{str(e)}")
            finally:
                self.image_index += 1
                self.show_image()

    # Save mapping with name
    def save_key_mappings(self):
        if not self.key_folders:
            messagebox.showinfo("No Mappings", "There are no mappings to save.")
            return
        name_win = tk.Toplevel(self.root)
        name_win.title("Save Mapping")
        name_win.geometry("300x100")
        tk.Label(name_win, text="Enter mapping name:").pack(pady=5)
        name_entry = tk.Entry(name_win)
        name_entry.pack(pady=5, fill=tk.X, padx=10)
        def save_named():
            mapping_name = name_entry.get().strip()
            if mapping_name:
                file_path = os.path.join("mappings", f"{mapping_name}.json")
                with open(file_path, "w") as f:
                    json.dump(self.key_folders, f)
                name_win.destroy()
        tk.Button(name_win, text="Save", command=save_named).pack(pady=5)

    # Load mapping from file
    def load_key_mappings(self):
        files = [f for f in os.listdir("mappings") if f.endswith(".json")]
        if not files:
            messagebox.showinfo("No Mappings", "No saved mappings found.")
            return
        select_win = tk.Toplevel(self.root)
        select_win.title("Load Mapping")
        select_win.geometry("350x250")
        tk.Label(select_win, text="Select mapping to load:").pack(pady=5)
        listbox = tk.Listbox(select_win)
        for f in files:
            listbox.insert(tk.END, f)
        listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        def load_selected():
            selection = listbox.curselection()
            if selection:
                file_path = os.path.join("mappings", listbox.get(selection[0]))
                with open(file_path, "r") as f:
                    try:
                        self.key_folders = json.load(f)
                    except:
                        self.key_folders = {}
                self.apply_key_mappings(self.key_folders)
                select_win.destroy()
        tk.Button(select_win, text="Choose", command=load_selected).pack(pady=5)

    #finddupes
    def find_duplicates(self):
        folder = filedialog.askdirectory(title="Select Folder to Scan for Duplicates")
        if not folder:
            return
        files = [f for f in os.listdir(folder)
        if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))
        and not f.startswith("._")]

        normalized = {}
        deleted_files = []

        pattern = re.compile(r"(.*?)(\s?copy(?: \d+)?|\s\d+)?$", re.IGNORECASE)  # captures base name ignoring " copy X" or " X"

        for f in files:
            name, ext = os.path.splitext(f)
            match = pattern.match(name)
            base_name = match.group(1).strip() if match else name

            if base_name in normalized:
                # duplicate found, delete it
                try:
                    os.remove(os.path.join(folder, f))
                    deleted_files.append(f)
                except Exception as e:
                    messagebox.showwarning("Delete Failed", f"Could not delete {f}:\n{str(e)}")
            else:
                normalized[base_name] = f

        if deleted_files:
            msg = "Deleted duplicate files:\n" + "\n".join(deleted_files)
            messagebox.showinfo("Duplicates Deleted", msg)
        else:
            messagebox.showinfo("Duplicates Deleted", "No duplicates found.")
    def scan_and_delete_duplicates(self):
        if not self.input_folder or not self.images:
            messagebox.showinfo("No Folder", "No input folder selected or no images loaded.")
            return

        files = [f for f in os.listdir(self.input_folder)
        if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))
        and not f.startswith("._")]
        
        pattern = re.compile(r"(.*?)( copy \d+|\s\d+)?$", re.IGNORECASE)  # Base name ignoring " copy X" or " X"
        originals = {}
        deleted_files = []

        for f in files:
            name, ext = os.path.splitext(f)
            match = pattern.match(name)
            base_name = match.group(1).strip() if match else name

            # Keep first-seen original; delete "copy" or numbered duplicates
            if f == base_name + ext:
                originals[base_name] = f
            else:
                try:
                    os.remove(os.path.join(self.input_folder, f))
                    deleted_files.append(f)
                except Exception as e:
                    messagebox.showwarning("Delete Failed", f"Could not delete {f}:\n{str(e)}")

        # Update image list after deletion
        self.images = [f for f in self.images if os.path.exists(os.path.join(self.input_folder, f))]
        self.image_index = 0
        self.show_image()

        if deleted_files:
            messagebox.showinfo("Duplicates Deleted", "Deleted duplicate files:\n" + "\n".join(deleted_files))
        else:
            messagebox.showinfo("Duplicates Deleted", "No duplicates found.")


    # Deletes the image is DELETE pressed
    def delete_image(self, event=None):
        if not self.images or self.image_index >= len(self.images):
            return

        image_path = os.path.join(self.input_folder, self.images[self.image_index])
        try:
            os.remove(image_path)
        except Exception as e:
            messagebox.showwarning("Delete Failed", f"Could not delete {image_path}:\n{str(e)}")
            return

        # Remove from list and update display
        del self.images[self.image_index]
        if self.image_index >= len(self.images):
            self.image_index = len(self.images) - 1
        self.show_image()

    # Send all remaining to folder
    def send_all_to(self):
        if not self.images or not self.input_folder:
            messagebox.showinfo("No Images", "No images loaded to send.")
            return

        options_win = tk.Toplevel(self.root)
        options_win.title("Select Destination Folder")
        options_win.geometry("500x250")

        tk.Label(options_win, text="Select destination folder:").pack(pady=5)

        folder_var = tk.StringVar()
        entry = tk.Entry(options_win, textvariable=folder_var, width=50)
        entry.pack(pady=5, padx=10)

        def choose_folder():
            folder = filedialog.askdirectory(title="Choose Destination Folder")
            if folder:
                folder_var.set(folder)

        choose_btn = tk.Button(options_win, text="Choose...", command=choose_folder)
        choose_btn.pack(pady=5)

        def confirm_selection(event=None):
            dest_folder = folder_var.get()
            if not dest_folder or not os.path.exists(dest_folder):
                messagebox.showwarning("Invalid Folder", "Please select a valid destination folder.")
                return

            deleted_files = []
            failed_files = []

            for img in self.images[:]:
                src = os.path.join(self.input_folder, img)
                dst = os.path.join(dest_folder, img)
                try:
                    shutil.move(src, dst)
                    self.images.remove(img)
                except Exception as e:
                    if getattr(self, "delete_on_fail", tk.BooleanVar()).get():
                        try:
                            os.remove(src)
                            deleted_files.append(img)
                        except:
                            failed_files.append(img)
                    else:
                        failed_files.append(img)

            self.image_index = 0
            self.show_image()
            msg = ""
            if deleted_files:
                msg += f"Deleted due to failure:\n" + "\n".join(deleted_files) + "\n\n"
            if failed_files:
                msg += f"Failed to move:\n" + "\n".join(failed_files)
            if msg:
                messagebox.showinfo("Send All Result", msg)
            else:
                messagebox.showinfo("Send All Result", "All images sent successfully.")
            options_win.destroy()

        enter_btn = tk.Button(options_win, text="Enter", command=confirm_selection)
        enter_btn.pack(pady=10)
        options_win.bind("<Return>", confirm_selection)


if __name__ == "__main__":
    root = tk.Tk()
    app = PhotoSorterApp(root)
    root.mainloop()
