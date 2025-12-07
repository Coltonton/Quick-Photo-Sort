import os, shutil, json, re, time
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk

os.makedirs("mappings", exist_ok=True)

class KeyMappingPopup(tk.Toplevel):
    last_folder = ""

    def __init__(self, master, current_mappings, callback, icon_image=None, icon_path=None):
        super().__init__(master)
        self.title("Map Keys to Folders")
        self.callback = callback
        self.geometry("600x400")
        self.resizable(True, True)
        self.mappings = current_mappings.copy()
        self._icon_image = icon_image
        self._icon_path = icon_path
        self.apply_icon(self)

        # Control buttons at the top
        self.top_controls = tk.Frame(self)
        self.top_controls.pack(fill=tk.X, padx=10, pady=(5, 0))
        self.top_controls_inner = tk.Frame(self.top_controls)
        self.top_controls_inner.pack()
        self.add_button = tk.Button(self.top_controls_inner, text="Add", command=self.add_mapping)
        self.add_button.pack(side=tk.LEFT, padx=5)
        tk.Button(self.top_controls_inner, text="Load", command=self.load_mapping_file).pack(side=tk.LEFT, padx=5)
        tk.Button(self.top_controls_inner, text="Clear All", command=self.clear_all_mappings).pack(side=tk.LEFT, padx=5)
        self.save_button = tk.Button(self.top_controls_inner, text="Save", command=self.save_mapping_file)
        self.separator = tk.Frame(self, height=2, bd=1, relief=tk.SUNKEN)
        self.separator.pack(fill=tk.X, padx=10, pady=(5, 5))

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

        # Apply button anchored at the bottom
        self.bottom_controls = tk.Frame(self)
        self.bottom_controls.pack(pady=10)
        self.apply_button = tk.Button(self.bottom_controls, text="Apply & Close", command=self.apply_and_close)
        self.apply_button.pack()
        self.save_button_visible = False
        self.update_save_button_visibility()
        self.update_mapping_list()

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
            def make_edit(k):
                return lambda: self.add_mapping(k)
            tk.Button(frame, text="Delete", fg="red", command=make_delete(key)).pack(side=tk.RIGHT, padx=(2, 0))
            tk.Button(frame, text="Edit", command=make_edit(key)).pack(side=tk.RIGHT, padx=(0, 2))
        self.update_save_button_visibility()

    def update_save_button_visibility(self):
        if self.mappings and not self.save_button_visible:
            self.save_button.pack(side=tk.LEFT, padx=5)
            self.save_button_visible = True
        elif not self.mappings and self.save_button_visible:
            self.save_button.pack_forget()
            self.save_button_visible = False

    def add_mapping(self, edit_key=None):
        key_win = tk.Toplevel(self)
        key_win.title("Add/Change Key Mapping")
        key_win.geometry("500x200")
        key_win.resizable(True, True)
        self.apply_icon(key_win)

        tk.Label(key_win, text="Enter Key (single character):").pack(pady=5)

        def validate_char(P):
            return len(P) <= 1
        key_entry = tk.Entry(key_win, font=("Arial", 12), validate="key")
        key_entry['validatecommand'] = (key_entry.register(validate_char), '%P')
        key_entry.pack(pady=5, fill=tk.X, padx=10)
        if edit_key:
            key_entry.insert(0, edit_key)

        initial_folder = self.mappings.get(edit_key, KeyMappingPopup.last_folder) if edit_key else KeyMappingPopup.last_folder
        folder_path = tk.StringVar(value=initial_folder)
        parent_dir = ""
        if initial_folder:
            parent_dir = os.path.dirname(os.path.normpath(initial_folder))
        if not parent_dir:
            parent_dir = initial_folder if initial_folder else os.getcwd()
        if not os.path.isdir(parent_dir):
            parent_dir = os.getcwd()

        tk.Label(key_win, text="Folder for this key:").pack(pady=5)
        folder_frame = tk.Frame(key_win)
        folder_frame.pack(pady=5, fill=tk.X, padx=10)

        folder_entry = tk.Entry(folder_frame, textvariable=folder_path, font=("Arial", 10))
        folder_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        def browse_folder():
            folder = filedialog.askdirectory(initialdir=parent_dir)
            if folder:
                folder_path.set(folder)
        tk.Button(folder_frame, text="Browse", command=browse_folder).pack(side=tk.LEFT, padx=5)

        def save_mapping():
            key = key_entry.get().strip()
            folder = folder_path.get()
            if key and folder:
                if edit_key and edit_key != key and edit_key in self.mappings:
                    del self.mappings[edit_key]
                self.mappings[key] = folder
                KeyMappingPopup.last_folder = folder
                self.update_mapping_list()
                key_win.destroy()
        tk.Button(key_win, text="Save", command=save_mapping).pack(pady=10)

    def delete_mapping(self, key):
        if key in self.mappings:
            del self.mappings[key]
            self.update_mapping_list()

    def clear_all_mappings(self):
        if self.mappings:
            self.mappings.clear()
            self.update_mapping_list()

    def apply_and_close(self):
        self.callback(self.mappings)
        self.destroy()

    def save_mapping_file(self):
        if not self.mappings:
            messagebox.showinfo("No Mappings", "There are no mappings to save.")
            return
        name_win = tk.Toplevel(self)
        name_win.title("Save Mapping")
        name_win.geometry("300x100")
        self.apply_icon(name_win)
        tk.Label(name_win, text="Enter mapping name:").pack(pady=5)
        name_entry = tk.Entry(name_win)
        name_entry.pack(pady=5, fill=tk.X, padx=10)

        def save_named():
            mapping_name = name_entry.get().strip()
            if mapping_name:
                file_path = os.path.join("mappings", f"{mapping_name}.json")
                with open(file_path, "w") as f:
                    json.dump(self.mappings, f)
                name_win.destroy()
        tk.Button(name_win, text="Save", command=save_named).pack(pady=5)

    def load_mapping_file(self):
        files = [f for f in os.listdir("mappings") if f.endswith(".json")]
        if not files:
            messagebox.showinfo("No Mappings", "No saved mappings found.")
            return
        select_win = tk.Toplevel(self)
        select_win.title("Load Mapping")
        select_win.geometry("350x250")
        self.apply_icon(select_win)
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
                        self.mappings = json.load(f)
                    except Exception:
                        self.mappings = {}
                self.update_mapping_list()
                select_win.destroy()
        tk.Button(select_win, text="Choose", command=load_selected).pack(pady=5)

    def apply_icon(self, window):
        if self._icon_image:
            window.iconphoto(False, self._icon_image)
        if self._icon_path:
            try:
                window.iconbitmap(self._icon_path)
            except Exception:
                pass

class PhotoEditor:
    def __init__(self, app):
        self.app = app
        self.root = app.root
        self.popup = None

    def open_popup(self):
        if self.popup and self.popup.winfo_exists():
            self.popup.lift()
            return
        self.popup = tk.Toplevel(self.root)
        self.popup.title("Photo Editor")
        self.popup.geometry("600x400")
        self.popup.resizable(True, True)
        self.app._apply_window_icon(self.popup)

        tk.Label(self.popup, text="Photo editing tools coming soon.", font=("Arial", 14)).pack(expand=True)
        tk.Button(self.popup, text="Close", command=self.popup.destroy).pack(pady=20)

class DuplicateFinder:
    def __init__(self, app):
        self.app = app
        self.root = app.root
        self.popup = None
        self.results_inner = None
        self.photo_refs = []
        self.groups = []
        self.group_index = 0
        self.option_name = tk.BooleanVar(master=self.root, value=True)
        self.option_size = tk.BooleanVar(master=self.root, value=False)
        self.prev_button = None
        self.next_button = None
        self.group_label = None

    # Open Popup
    def open_popup(self):
        if self.popup and self.popup.winfo_exists():
            self.popup.lift()
            return

        self.popup = tk.Toplevel(self.root)
        self.popup.title("Find Duplicates")
        self.popup.geometry("900x600")
        self.popup.resizable(True, True)
        self.app.apply_window_icon(self.popup)

        top_controls = tk.Frame(self.popup)
        top_controls.pack(fill=tk.X, padx=10, pady=10)
        left_controls = tk.Frame(top_controls)
        left_controls.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=(0, 5))
        right_controls = tk.Frame(top_controls)
        right_controls.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=(5, 0))

        tk.Button(
            left_controls,
            text="Select Input Folder",
            command=self.app.select_input_folder
        ).pack(anchor="w", pady=(0, 5))
        tk.Button(
            left_controls,
            text="Scan for Duplicates",
            command=self.run_duplicate_scan
        ).pack(anchor="w")

        tk.Label(right_controls, text="Options:", font=("Arial", 12, "bold")).pack(anchor="w")
        tk.Checkbutton(right_controls, text="Name", variable=self.option_name).pack(anchor="w", pady=2)
        tk.Checkbutton(right_controls, text="File Size", variable=self.option_size).pack(anchor="w", pady=2)

        separator = tk.Frame(self.popup, height=2, bd=1, relief=tk.SUNKEN)
        separator.pack(fill=tk.X, padx=10, pady=(0, 5))

        nav_frame = tk.Frame(self.popup)
        nav_frame.pack(fill=tk.X, padx=10, pady=(0, 5))
        self.prev_button = tk.Button(
            nav_frame,
            text="← Previous",
            state=tk.DISABLED,
            command=lambda: self.change_group(-1)
        )
        self.prev_button.pack(side=tk.LEFT)
        self.group_label = tk.Label(nav_frame, text="No groups")
        self.group_label.pack(side=tk.LEFT, expand=True, fill=tk.X)
        self.next_button = tk.Button(
            nav_frame,
            text="Next →",
            state=tk.DISABLED,
            command=lambda: self.change_group(1)
        )
        self.next_button.pack(side=tk.RIGHT)

        results_frame = tk.Frame(self.popup)
        results_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.results_inner = tk.Frame(results_frame)
        self.results_inner.pack(fill=tk.BOTH, expand=True)

        self.photo_refs = []
        self.groups = []
        self.group_index = 0

        self.popup.bind("<Left>", lambda e: self.change_group(-1))
        self.popup.bind("<Right>", lambda e: self.change_group(1))
        self.popup.protocol("WM_DELETE_WINDOW", self._close_popup)

        self.display_group()

    # Close Popup
    def _close_popup(self):
        if self.popup:
            try:
                self.popup.destroy()
            finally:
                self.popup = None

    # Scan for duplicates
    def run_duplicate_scan(self):
        if not self.app.input_folder:
            messagebox.showinfo("No Folder", "Select an input folder before scanning for duplicates.")
            return

        scan_by_name = self.option_name.get()
        scan_by_size = self.option_size.get()
        if not scan_by_name and not scan_by_size:
            messagebox.showinfo("No Options", "Please select at least one option before scanning.")
            return

        groups = []
        if scan_by_name:
            name_groups = self.find_groups_by_name(self.app.input_folder)
            if scan_by_size:
                groups.extend(self.filter_groups_by_size(name_groups))
            else:
                groups.extend(name_groups)
        elif scan_by_size:
            groups.extend(self.find_groups_by_size(self.app.input_folder))

        self.groups = groups
        self.group_index = 0
        self.display_group()

    # Display Routeen
    def display_group(self):
        if not self.popup:
            return
        for widget in self.results_inner.winfo_children():
            widget.destroy()
        self.photo_refs = []

        if not self.groups:
            tk.Label(self.results_inner, text="No duplicates found. Adjust options and scan again.", fg="gray").pack(pady=20)
            if self.group_label:
                self.group_label.config(text="No groups")
            if self.prev_button:
                self.prev_button.config(state=tk.DISABLED)
            if self.next_button:
                self.next_button.config(state=tk.DISABLED)
            return

        self.group_index = max(0, min(self.group_index, len(self.groups) - 1))
        group = self.groups[self.group_index]
        if self.group_label:
            self.group_label.config(text=f"Group {self.group_index + 1} of {len(self.groups)}")
        if self.prev_button:
            self.prev_button.config(state=tk.NORMAL if self.group_index > 0 else tk.DISABLED)
        if self.next_button:
            self.next_button.config(state=tk.NORMAL if self.group_index < len(self.groups) - 1 else tk.DISABLED)

        row = tk.Frame(self.results_inner)
        row.pack(anchor="w", pady=10)
        for file_path in group:
            thumb_frame = tk.Frame(row, relief=tk.GROOVE, bd=1, padx=5, pady=5)
            thumb_frame.pack(side=tk.LEFT, padx=5, pady=5)
            meta = self.gather_metadata(file_path)
            try:
                img = Image.open(file_path)
                img.thumbnail((220, 220))
                photo = ImageTk.PhotoImage(img)
                self.photo_refs.append(photo)
                tk.Label(thumb_frame, image=photo).pack()
            except Exception:
                placeholder = tk.Frame(thumb_frame, width=220, height=160, bg="#ddd")
                placeholder.pack()
                placeholder.pack_propagate(False)
                tk.Label(placeholder, text="Preview\nunavailable", fg="#555").pack(expand=True)

            tk.Label(
                thumb_frame,
                text=os.path.basename(file_path),
                wraplength=200,
                justify="center"
            ).pack(pady=2)

            tk.Label(thumb_frame, text=f"Size: {meta['size']}", fg="#555").pack(anchor="w")
            tk.Label(thumb_frame, text=f"Date: {meta['date']}", fg="#555").pack(anchor="w")
            tk.Label(thumb_frame, text=f"Resolution: {meta['resolution']}", fg="#555").pack(anchor="w")

            btn_bar = tk.Frame(thumb_frame)
            btn_bar.pack(pady=(6, 0), fill=tk.X)
            tk.Button(btn_bar, text="Rename", command=lambda p=file_path: self.rename_file(p)).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))
            tk.Button(btn_bar,text="Keep",command=lambda p=file_path, grp=group: self.keep_choice(grp, p)).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(2, 0))
            tk.Button(thumb_frame,text="Delete",fg="red",command=lambda p=file_path, grp=group: self.delete_file(grp, p)).pack(pady=(6, 0), fill=tk.X)

    # Function For Navigating The Duplicae Groups
    def change_group(self, delta):
        if not self.groups:
            return
        new_index = self.group_index + delta
        if 0 <= new_index < len(self.groups):
            self.group_index = new_index
            self.display_group()

    # Rename A Given Duplicate
    def rename_file(self, file_path):
        rename_win = tk.Toplevel(self.popup)
        rename_win.title("Rename File")
        rename_win.geometry("400x120")
        rename_win.resizable(False, False)
        self.app.apply_window_icon(rename_win)

        tk.Label(rename_win, text="New file name:").pack(pady=5)
        new_name_var = tk.StringVar(value=os.path.basename(file_path))
        entry = tk.Entry(rename_win, textvariable=new_name_var)
        entry.pack(fill=tk.X, padx=10)
        entry.select_range(0, tk.END)
        entry.focus_set()

        def apply_rename():
            new_name = new_name_var.get().strip()
            if not new_name:
                messagebox.showwarning("Invalid Name", "Please enter a valid file name.")
                return
            new_path = os.path.join(os.path.dirname(file_path), new_name)
            if os.path.exists(new_path):
                messagebox.showwarning("Exists", "A file with that name already exists.")
                return
            try:
                os.rename(file_path, new_path)
            except Exception as e:
                messagebox.showwarning("Rename Failed", f"Could not rename file:\n{e}")
                return
            rename_win.destroy()
            self.groups = [
                [new_path if p == file_path else p for p in grp]
                for grp in self.groups
            ]
            self.display_group()

        button_bar = tk.Frame(rename_win)
        button_bar.pack(pady=10)
        tk.Button(button_bar, text="Close", command=rename_win.destroy).pack(side=tk.RIGHT, padx=5)
        tk.Button(button_bar, text="Rename", command=apply_rename).pack(side=tk.RIGHT, padx=5)
        rename_win.bind("<Return>", lambda e: apply_rename())

    # Keeps one Duplicate And Deletes the Rest
    def keep_choice(self, group, keep_path):
        for path in group:
            if path == keep_path:
                continue
            try:
                os.remove(path)
            except Exception as e:
                messagebox.showwarning("Delete Failed", f"Could not delete {path}:\n{e}")
        self.groups = [
            [p for p in grp if os.path.exists(p)]
            for grp in self.groups
        ]
        '''self.groups = [grp for grp in self.groups if len(grp) > 1]
        if self.group_index >= len(self.groups):
            self.group_index = max(0, len(self.groups) - 1)'''
        self.display_group()

    # Delete Function
    def delete_file(self, group, file_path):
        confirm = messagebox.askyesno("Delete File", f"Delete {os.path.basename(file_path)}?")
        if not confirm:
            return
        try:
            os.remove(file_path)
        except Exception as e:
            messagebox.showwarning("Delete Failed", f"Could not delete {file_path}:\n{e}")
            return
        group[:] = [p for p in group if p != file_path] #Set index to the last avil group (or 0)
        '''self.groups = [ # Refresh
            [p for p in grp if os.path.exists(p)]
            for grp in self.groups
        ]
        self.groups = [grp for grp in self.groups if len(grp) > 1]
        if self.group_index >= len(self.groups):
            self.group_index = max(0, len(self.groups) - 1)
        self.display_group()'''

    # Get File Metadata
    def gather_metadata(self, file_path):
        size_bytes = os.path.getsize(file_path) if os.path.exists(file_path) else 0
        size_kb = size_bytes / 1024
        try:
            modified = time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(file_path)))
        except Exception:
            modified = "Unknown"
        resolution = "Unknown"
        try:
            with Image.open(file_path) as img:
                resolution = f"{img.width}x{img.height}"
        except Exception:
            pass
        return {
            "size": f"{size_kb:.1f} KB",
            "date": modified,
            "resolution": resolution,
        }

    # Code For Finding Duplicates By Name
    def find_groups_by_name(self, folder):
        files = [
            f for f in os.listdir(folder)
            if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))
            and not f.startswith("._")
        ]
        grouped = {}
        for filename in files:
            name, _ = os.path.splitext(filename)
            base = self.normalize_name(name)
            grouped.setdefault(base, []).append(os.path.join(folder, filename))
        duplicates = [sorted(paths) for paths in grouped.values() if len(paths) > 1]
        duplicates.sort(key=lambda grp: grp[0].lower())
        return duplicates

    # Code For Finding Duplicates By File Size
    def find_groups_by_size(self, folder):
        files = [
            f for f in os.listdir(folder)
            if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))
            and not f.startswith("._")
        ]
        grouped = {}
        for filename in files:
            path = os.path.join(folder, filename)
            size = os.path.getsize(path)
            grouped.setdefault(size, []).append(path)
        duplicates = [sorted(paths) for paths in grouped.values() if len(paths) > 1]
        duplicates.sort(key=lambda grp: grp[0].lower())
        return duplicates

    # Code For Filering Duplicates By File Size
    def filter_groups_by_size(self, groups):
        filtered = []
        for group in groups:
            size_map = {}
            for path in group:
                size = os.path.getsize(path)
                size_map.setdefault(size, []).append(path)
            for paths in size_map.values():
                if len(paths) > 1:
                    filtered.append(sorted(paths))
        filtered.sort(key=lambda grp: grp[0].lower())
        return filtered

    # This function takes the file name and makes it basic
    def normalize_name(self, name):
        base = name.strip()
        base = re.sub(r'\s+', ' ', base)
        base = base.strip('_-. ')
        if not base:
            return name.lower()

        copy_pattern = re.compile(r'(?i)(?:[\s_-]*(?:copy|copy of)(?:[\s_-]*\d+)?)$')
        while True:
            match = copy_pattern.search(base)
            if not match:
                break
            candidate = base[:match.start()].strip('_-. ')
            if not candidate:
                break
            base = candidate

        paren_pattern = re.compile(r'(?<=\d)\(\d+\)$')
        if paren_pattern.search(base):
            base = paren_pattern.sub('', base).rstrip('_-. ')

        suffix_pattern = re.compile(r'(?<=\d)[\s_-]+\d+$')
        while True:
            match = suffix_pattern.search(base)
            if not match:
                break
            candidate = base[:match.start()].rstrip('_-. ')
            if not candidate or not any(ch.isdigit() for ch in candidate):
                break
            base = candidate

        return base.lower() if base else name.lower()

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
        self.default_photos_dir = self.detect_default_photos_dir()
        self.delete_on_fail = tk.BooleanVar(value=False)  # Settings toggle
        self.duplicate_finder = DuplicateFinder(self)
        self.photo_editor = PhotoEditor(self)
        base_dir = os.path.dirname(os.path.abspath(__file__))
        support_dir = os.path.join(base_dir, "support")
        icon_png = os.path.join(support_dir, "icon.png")
        icon_ico = os.path.join(support_dir, "icon.ico")
        self.window_icon_image = None
        self.window_icon_path = icon_ico if os.path.exists(icon_ico) else None
        if os.path.exists(icon_png):
            try:
                self.window_icon_image = tk.PhotoImage(file=icon_png)
                self.root.iconphoto(True, self.window_icon_image)
            except Exception:
                self.window_icon_image = None
        if self.window_icon_path:
            try:
                self.root.iconbitmap(self.window_icon_path)
            except Exception:
                pass


        #####################
        #     Menu bar      #
        #####################
        self.menu_bar = tk.Menu(self.root)
        # File
        file_menu = tk.Menu(self.menu_bar, tearoff=0)
        file_menu.add_command(label="Open Folder", command=self.select_input_folder)
        file_menu.add_separator()
        file_menu.add_command(label="Save Mapping", command=self.save_key_mappings)
        file_menu.add_command(label="Load Mapping", command=self.load_key_mappings)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        self.menu_bar.add_cascade(label="File", menu=file_menu)
        # Edit
        edit_menu = tk.Menu(self.menu_bar, tearoff=0)
        edit_menu.add_command(label="Map Keys", command=self.open_key_mapping)
        edit_menu.add_separator()
        edit_menu.add_command(label="Remove All Keys", command=self.remove_all_keys)
        self.menu_bar.add_cascade(label="Edit", menu=edit_menu)
        #Tools
        tools_menu = tk.Menu(self.menu_bar, tearoff=0)
        tools_menu.add_command(label="Send All to...", command=self.send_all_to)
        tools_menu.add_command(label="Find Duplicate Photos", command=self.open_find_duplicates_popup)
        tools_menu.add_command(label="Photo Editor", command=self.open_photo_editor)
        self.menu_bar.add_cascade(label="Tools", menu=tools_menu)
        # View
        view_menu = tk.Menu(self.menu_bar, tearoff=0)
        view_menu.add_command(label="Refresh Images", command=self.show_image)
        self.menu_bar.add_cascade(label="View", menu=view_menu)
        # Settings
        settings_menu = tk.Menu(self.menu_bar, tearoff=0)
        settings_menu.add_checkbutton(label="Delete on failed move", variable=self.delete_on_fail)
        self.menu_bar.add_cascade(label="Settings", menu=settings_menu)


        self.root.config(menu=self.menu_bar)


        #####################
        #    App Design     #
        #####################
        # Input Folder Selector
        self.controls_frame = tk.Frame(root)
        self.controls_frame.pack(fill=tk.X, padx=10, pady=(10, 0))
        self.folder_btn = tk.Button(self.controls_frame, text="Select Input Folder", command=self.select_input_folder)
        self.folder_btn.pack(anchor=tk.CENTER)

        # Photo Display
        self.image_frame = tk.Frame(root)
        self.image_frame.pack(padx=10, pady=10, expand=True, fill=tk.BOTH)
        self.image_label = tk.Label(self.image_frame, text="Folder not selected", font=("Arial", 24))
        self.image_label.pack(expand=True)

        self.image_meta_label = tk.Label(self.image_frame, text="", font=("Arial", 11), fg="gray")
        self.image_meta_label.pack(side=tk.BOTTOM, pady=(0, 2))
        self.counter_label = tk.Label(self.image_frame, text="", font=("Arial", 12))
        self.counter_label.pack(side=tk.BOTTOM, pady=5)

        # Divider
        self.image_key_divider = tk.Frame(root, height=2, bd=1, relief=tk.SUNKEN)
        self.image_key_divider.pack(fill=tk.X, padx=10, pady=(0, 5))

        # Map keys button
        self.key_controls_frame = tk.Frame(root)
        self.key_controls_frame.pack(fill=tk.X, padx=10, pady=(0, 5))
        self.map_keys_btn = tk.Button(self.key_controls_frame, text="Map Keys", command=self.open_key_mapping)
        self.map_keys_btn.pack(anchor=tk.CENTER)

        # Mapped Keys Display
        self.keys_frame = tk.Frame(root)
        self.keys_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        self.keys_inner = tk.Frame(self.keys_frame)
        self.keys_inner.pack(anchor=tk.CENTER)
        self.key_containers = []
        self.key_canvases = []
        self.key_labels = []
        for _ in range(9):
            container = tk.Frame(self.keys_inner)
            canvas = tk.Canvas(
                container,
                width=70,
                height=70,
                highlightthickness=0,
                bg=root.cget("bg")
            )
            canvas.pack(pady=(0, 4))
            lbl = tk.Label(container, text="", fg="gray", wraplength=150, justify="center")
            lbl.pack(fill=tk.X)
            self.key_containers.append(container)
            self.key_canvases.append(canvas)
            self.key_labels.append(lbl)
            self.ui_draw_keycap(canvas, "")
            container.pack_forget()

        self.root.bind("<Key>", self.key_press)

    # Apply Custom Icon, ByeBye Rocketship!
    def apply_window_icon(self, window):
        if self.window_icon_image:
            window.iconphoto(False, self.window_icon_image)
        if self.window_icon_path:
            try:
                window.iconbitmap(self.window_icon_path)
            except Exception:
                pass

    # Folder Selection Popup
    def select_input_folder(self):
        initial_dir = self.input_folder or self.default_photos_dir
        dialog_kwargs = {}
        if initial_dir and os.path.isdir(initial_dir):
            dialog_kwargs["initialdir"] = initial_dir
        folder = filedialog.askdirectory(**dialog_kwargs)
        self.root.focus_force()
        if folder:
            self.input_folder = folder
            self.images = [f for f in os.listdir(folder) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))]
            self.image_index = 0
            self.show_image()
        else:
            self.image_label.config(image="", text="Folder not selected")
    
    # Find duplicates tool Popup
    def open_find_duplicates_popup(self):
        self.duplicate_finder.open_popup()

    def open_photo_editor(self):
        self.photo_editor.open_popup()

    # Detect Users System Photo Directory
    def detect_default_photos_dir(self):
        candidate_dirs = [
            os.path.join(os.path.expanduser("~"), "Photos"),
            os.path.join(os.path.expanduser("~"), "Pictures"),
        ]
        for path in candidate_dirs:
            if os.path.isdir(path):
                return path
        return os.path.expanduser("~")
    
    # Draw the UI Keycap Design
    def ui_draw_keycap(self, canvas, text):
        canvas.delete("all")
        width = int(float(canvas.cget("width")))
        height = int(float(canvas.cget("height")))
        pad = 4
        radius = 12
        x1, y1 = pad, pad
        x2, y2 = width - pad, height - pad
        fill = "#f7f7f7"
        outline = "#bdbdbd"
        points = [
            x1 + radius, y1,
            x2 - radius, y1,
            x2, y1,
            x2, y1 + radius,
            x2, y2 - radius,
            x2, y2,
            x2 - radius, y2,
            x1 + radius, y2,
            x1, y2,
            x1, y2 - radius,
            x1, y1 + radius,
            x1, y1,
        ]
        canvas.create_polygon(
            points,
            smooth=True,
            splinesteps=24,
            fill=fill,
            outline=outline,
            width=2
        )
        available = max(8, min(width, height) - (pad * 2))
        font_size = max(12, int(available * 0.7))
        canvas.create_text(
            (x1 + x2) / 2,
            (y1 + y2) / 2,
            text=text.upper() if text else "",
            font=("Arial", font_size, "bold"),
            fill="#333333"
        )

     # Save mapping with name
    
    # Map Keys Popup
    def open_key_mapping(self):
        KeyMappingPopup(
            self.root,
            self.key_folders,
            self.apply_key_mappings,
            self.window_icon_image,
            self.window_icon_path
        )

    # Save Curent Key Mapping
    def save_key_mappings(self):
        if not self.key_folders:
            messagebox.showinfo("No Mappings", "There are no mappings to save.")
            return
        name_win = tk.Toplevel(self.root)
        name_win.title("Save Mapping")
        name_win.geometry("300x100")
        self.apply_window_icon(name_win)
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
        self.apply_window_icon(select_win)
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

    # Apply mappings
    def apply_key_mappings(self, mappings):
        self.key_folders = mappings
        for container in self.key_containers:
            container.pack_forget()
        for canvas in self.key_canvases:
            self.ui_draw_keycap(canvas, "")
        for lbl in self.key_labels:
            lbl.config(text="")
        for i, (key, folder) in enumerate(mappings.items()):
            if i < len(self.key_canvases):
                self.key_containers[i].pack(side=tk.LEFT, padx=5)
                self.ui_draw_keycap(self.key_canvases[i], key)
                self.key_labels[i].config(text=folder)

    # Remove all mappings
    def remove_all_keys(self):
        self.key_folders.clear()
        for container in self.key_containers:
            container.pack_forget()
        for canvas in self.key_canvases:
            self.ui_draw_keycap(canvas, "")
        for lbl in self.key_labels:
            lbl.config(text="")

    # Show image
    def show_image(self):
        if not self.input_folder or not self.images or self.image_index >= len(self.images):
            self.image_label.config(image="", text="Folder not selected", font=("Arial", 28))
            self.counter_label.config(text="")
            self.image_meta_label.config(text="")
        else:
            image_path = os.path.join(self.input_folder, self.images[self.image_index])
            if not os.path.exists(image_path):
                self.image_index += 1
                self.show_image()
                return
            img = Image.open(image_path)
            self.root.update_idletasks()
            max_width = self.root.winfo_width() - 100
            max_height = self.root.winfo_height() - 250
            if max_width <= 0:
                max_width = 900
            if max_height <= 0:
                max_height = 600
            max_height = max(400, max_height)
            img.thumbnail((max_width, max_height))
            self.tk_img = ImageTk.PhotoImage(img)
            self.image_label.config(image=self.tk_img, text="")
            # Update counter
            self.counter_label.config(text=f"Image {self.image_index + 1} of {len(self.images)}")
            metadata = self.duplicate_finder.gather_metadata(image_path)
            self.image_meta_label.config(
                text=f"{os.path.basename(image_path)}  |  {metadata['resolution']}  |  {metadata['date']}  |  {metadata['size']}"
            )

    # Show Next Image
    def next_image(self, event=None):
        if self.images:
            self.image_index = (self.image_index + 1) % len(self.images)
            self.show_image()

    # Show Previous Image
    def prev_image(self, event=None):
        if self.images:
            self.image_index = (self.image_index - 1) % len(self.images)
            self.show_image()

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

   
    ############################################
                    ## Tools ##
    ############################################
    # Send all remaining to folder
    def send_all_to(self):
        if not self.images or not self.input_folder:
            messagebox.showinfo("No Images", "No images loaded to send.")
            return

        options_win = tk.Toplevel(self.root)
        options_win.title("Select Destination Folder")
        options_win.geometry("500x250")
        self.apply_window_icon(options_win)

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
