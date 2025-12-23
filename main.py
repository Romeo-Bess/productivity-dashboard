import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import csv
from datetime import datetime, timedelta
import os
import json

# -------------------- CONFIG --------------------
DATA_FILE = "tasks.json"

# -------------------- UTILITY FUNCTIONS --------------------
def load_tasks():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            try:
                return json.load(f)
            except:
                return []
    return []

def save_tasks(tasks):
    with open(DATA_FILE, "w") as f:
        json.dump(tasks, f, indent=4)

def export_csv(tasks):
    if not tasks:
        messagebox.showwarning("Export CSV", "No tasks to export!")
        return
    filename = f"tasks_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Title", "Description", "Due Date", "Priority", "Status"])
        for t in tasks:
            writer.writerow([t["title"], t["desc"], t["due"], t["priority"], t["status"]])
    messagebox.showinfo("Export CSV", f"Tasks exported to {filename}")

# -------------------- APP CLASS --------------------
class ProductivityDashboard(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Productivity Dashboard")
        self.geometry("900x600")
        self.configure(bg="#f5f5f5")
        self.tasks = load_tasks()

        self.create_ui()
        self.refresh_tree()

    # -------------------- UI --------------------
    def create_ui(self):
        # Frame for buttons
        btn_frame = tk.Frame(self, bg="#f5f5f5")
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Add Task", command=self.add_task, bg="#4caf50", fg="white").pack(side="left", padx=5)
        tk.Button(btn_frame, text="Edit Task", command=self.edit_task, bg="#2196f3", fg="white").pack(side="left", padx=5)
        tk.Button(btn_frame, text="Delete Task", command=self.delete_task, bg="#f44336", fg="white").pack(side="left", padx=5)
        tk.Button(btn_frame, text="Export CSV", command=lambda: export_csv(self.tasks), bg="#ff9800", fg="white").pack(side="left", padx=5)

        # Filter and sort
        filter_frame = tk.Frame(self, bg="#f5f5f5")
        filter_frame.pack(pady=5)

        tk.Label(filter_frame, text="Filter by Priority:", bg="#f5f5f5").pack(side="left")
        self.priority_filter = ttk.Combobox(filter_frame, values=["All", "High", "Medium", "Low"], state="readonly")
        self.priority_filter.current(0)
        self.priority_filter.pack(side="left", padx=5)
        self.priority_filter.bind("<<ComboboxSelected>>", lambda e: self.refresh_tree())

        tk.Label(filter_frame, text="Sort by:", bg="#f5f5f5").pack(side="left", padx=10)
        self.sort_by = ttk.Combobox(filter_frame, values=["Due Date", "Priority", "Status"], state="readonly")
        self.sort_by.current(0)
        self.sort_by.pack(side="left", padx=5)
        self.sort_by.bind("<<ComboboxSelected>>", lambda e: self.refresh_tree())

        # Treeview
        columns = ("Title", "Description", "Due Date", "Priority", "Status")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", selectmode="browse")
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150, anchor="center")
        self.tree.pack(expand=True, fill="both", padx=10, pady=10)
        self.tree.bind("<Motion>", self.on_hover)
        self.tree.bind("<Leave>", self.on_leave)

        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress = ttk.Progressbar(self, variable=self.progress_var, maximum=100)
        self.progress.pack(fill="x", padx=10, pady=5)
        self.update_progress_bar()

    # -------------------- TREE REFRESH --------------------
    def refresh_tree(self):
        for i in self.tree.get_children():
            self.tree.delete(i)

        tasks_to_show = self.tasks
        if self.priority_filter.get() != "All":
            tasks_to_show = [t for t in self.tasks if t["priority"] == self.priority_filter.get()]

        # Sorting
        key_map = {"Due Date": lambda x: datetime.strptime(x["due"], "%d/%m/%Y"),
                   "Priority": lambda x: {"High": 1, "Medium": 2, "Low": 3}[x["priority"]],
                   "Status": lambda x: 0 if x["status"]=="Pending" else 1}
        tasks_to_show.sort(key=key_map[self.sort_by.get()])

        for t in tasks_to_show:
            self.tree.insert("", "end", values=(t["title"], t["desc"], t["due"], t["priority"], t["status"]))

        self.update_progress_bar()

    # -------------------- PROGRESS --------------------
    def update_progress_bar(self):
        if not self.tasks:
            self.progress_var.set(0)
        else:
            completed = sum(1 for t in self.tasks if t["status"]=="Completed")
            self.progress_var.set((completed/len(self.tasks))*100)

    # -------------------- TASK ACTIONS --------------------
    def add_task(self):
        dialog = TaskDialog(self, "Add Task")
        self.wait_window(dialog)
        if dialog.result:
            self.tasks.append(dialog.result)
            save_tasks(self.tasks)
            self.refresh_tree()

    def edit_task(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Edit Task", "Select a task first")
            return
        index = self.tree.index(selected)
        task = self.tasks[index]
        dialog = TaskDialog(self, "Edit Task", task)
        self.wait_window(dialog)
        if dialog.result:
            self.tasks[index] = dialog.result
            save_tasks(self.tasks)
            self.refresh_tree()

    def delete_task(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Delete Task", "Select a task first")
            return
        index = self.tree.index(selected)
        if messagebox.askyesno("Delete Task", f"Delete '{self.tasks[index]['title']}'?"):
            self.tasks.pop(index)
            save_tasks(self.tasks)
            self.refresh_tree()

    # -------------------- HOVER HIGHLIGHT --------------------
    def on_hover(self, event):
        row_id = self.tree.identify_row(event.y)
        for iid in self.tree.get_children():
            self.tree.item(iid, tags=())
        if row_id:
            self.tree.item(row_id, tags=("hover",))
            self.tree.tag_configure("hover", background="#d1e7dd")

    def on_leave(self, event):
        for iid in self.tree.get_children():
            self.tree.item(iid, tags=())

# -------------------- TASK DIALOG --------------------
class TaskDialog(tk.Toplevel):
    def __init__(self, parent, title, task=None):
        super().__init__(parent)
        self.title(title)
        self.geometry("400x300")
        self.configure(bg="#f5f5f5")
        self.result = None

        tk.Label(self, text="Title:", bg="#f5f5f5").pack(pady=5)
        self.title_entry = tk.Entry(self)
        self.title_entry.pack(fill="x", padx=20)

        tk.Label(self, text="Description:", bg="#f5f5f5").pack(pady=5)
        self.desc_entry = tk.Entry(self)
        self.desc_entry.pack(fill="x", padx=20)

        tk.Label(self, text="Due Date (DD/MM/YYYY):", bg="#f5f5f5").pack(pady=5)
        self.due_entry = tk.Entry(self)
        self.due_entry.pack(fill="x", padx=20)

        tk.Label(self, text="Priority:", bg="#f5f5f5").pack(pady=5)
        self.priority = ttk.Combobox(self, values=["High", "Medium", "Low"], state="readonly")
        self.priority.pack(fill="x", padx=20)
        self.priority.current(1)

        tk.Label(self, text="Status:", bg="#f5f5f5").pack(pady=5)
        self.status = ttk.Combobox(self, values=["Pending", "Completed"], state="readonly")
        self.status.pack(fill="x", padx=20)
        self.status.current(0)

        tk.Button(self, text="Save", command=self.save, bg="#4caf50", fg="white").pack(pady=10)

        if task:
            self.title_entry.insert(0, task["title"])
            self.desc_entry.insert(0, task["desc"])
            self.due_entry.insert(0, task["due"])
            self.priority.set(task["priority"])
            self.status.set(task["status"])

    def save(self):
        title = self.title_entry.get().strip()
        desc = self.desc_entry.get().strip()
        due = self.due_entry.get().strip()
        priority = self.priority.get()
        status = self.status.get()
        try:
            datetime.strptime(due, "%d/%m/%Y")
        except:
            messagebox.showerror("Invalid Date", "Use DD/MM/YYYY format for Due Date")
            return
        if not title:
            messagebox.showerror("Invalid Input", "Title cannot be empty")
            return
        self.result = {"title": title, "desc": desc, "due": due, "priority": priority, "status": status}
        self.destroy()

# -------------------- RUN APP --------------------
if __name__ == "__main__":
    app = ProductivityDashboard()
    app.mainloop()
