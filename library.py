import tkinter as tk
from tkinter import messagebox, ttk
import sqlite3
from datetime import datetime, timedelta

# ---------------- Database Setup ----------------
conn = sqlite3.connect("library.db")
c = conn.cursor()

# Books table
c.execute('''CREATE TABLE IF NOT EXISTS books
             (id INTEGER PRIMARY KEY AUTOINCREMENT,
              title TEXT,
              author TEXT,
              total_copies INTEGER DEFAULT 1,
              available_copies INTEGER DEFAULT 1)''')

# Borrowers table
c.execute('''CREATE TABLE IF NOT EXISTS borrowers
             (id INTEGER PRIMARY KEY AUTOINCREMENT,
              name TEXT,
              contact TEXT)''')

# Borrowed table
c.execute('''CREATE TABLE IF NOT EXISTS borrowed
             (id INTEGER PRIMARY KEY AUTOINCREMENT,
              book_id INTEGER,
              borrower_id INTEGER,
              issue_date TEXT,
              due_date TEXT,
              returned INTEGER DEFAULT 0)''')

conn.commit()

# ---------------- Helper Functions ----------------
def refresh_books():
    for row in book_tree.get_children():
        book_tree.delete(row)
    c.execute("SELECT id, title, author, total_copies, available_copies FROM books")
    for book in c.fetchall():
        availability = "Yes" if book[4] > 0 else "No"
        book_tree.insert("", "end", values=(book[0], book[1], book[2], book[3], availability))

def refresh_borrowers():
    for row in borrower_tree.get_children():
        borrower_tree.delete(row)
    c.execute("SELECT * FROM borrowers")
    for borrower in c.fetchall():
        borrower_tree.insert("", "end", values=borrower)

def refresh_borrowed():
    for row in borrowed_tree.get_children():
        borrowed_tree.delete(row)
    query = '''SELECT borrowed.id, books.title, borrowers.name, borrowed.issue_date, borrowed.due_date, borrowed.returned, books.available_copies
               FROM borrowed
               JOIN books ON borrowed.book_id = books.id
               JOIN borrowers ON borrowed.borrower_id = borrowers.id'''
    for record in c.execute(query):
        status = "Returned" if record[5]==1 else "Pending"
        if status=="Pending":
            due_date = datetime.strptime(record[4], "%Y-%m-%d").date() if record[4] else datetime.now().date()
            if due_date < datetime.now().date():
                status = "Overdue"
        availability = "Yes" if record[6] > 0 else "No"
        borrowed_tree.insert("", "end", values=(record[0], record[1], record[2], record[3], record[4], status, availability))

# ---------------- Book Functions ----------------
def add_book():
    title = title_entry.get()
    author = author_entry.get()
    total = total_entry.get()
    if title and author and total.isdigit():
        total = int(total)
        c.execute("INSERT INTO books (title, author, total_copies, available_copies) VALUES (?, ?, ?, ?)",
                  (title, author, total, total))
        conn.commit()
        refresh_books()
        title_entry.delete(0, tk.END)
        author_entry.delete(0, tk.END)
        total_entry.delete(0, tk.END)
        messagebox.showinfo("Success", "Book added!")
    else:
        messagebox.showerror("Error", "Enter valid Title, Author, and Total Copies")

def delete_book():
    selected = book_tree.focus()
    if selected:
        book_id = book_tree.item(selected)['values'][0]
        c.execute("DELETE FROM books WHERE id=?", (book_id,))
        conn.commit()
        refresh_books()
        refresh_borrowed()
        messagebox.showinfo("Deleted", "Book deleted")

# ---------------- Borrower Functions ----------------
def add_borrower():
    name = borrower_name_entry.get()
    contact = borrower_contact_entry.get()
    if name and contact:
        c.execute("INSERT INTO borrowers (name, contact) VALUES (?, ?)", (name, contact))
        conn.commit()
        refresh_borrowers()
        borrower_name_entry.delete(0, tk.END)
        borrower_contact_entry.delete(0, tk.END)
        messagebox.showinfo("Success", "Borrower added!")
    else:
        messagebox.showerror("Error", "Enter both Name and Contact")

def delete_borrower():
    selected = borrower_tree.focus()
    if selected:
        borrower_id = borrower_tree.item(selected)['values'][0]
        c.execute("DELETE FROM borrowers WHERE id=?", (borrower_id,))
        conn.commit()
        refresh_borrowers()
        refresh_borrowed()
        messagebox.showinfo("Deleted", "Borrower deleted")

# ---------------- Borrow & Return ----------------
def issue_book():
    selected_book = book_tree.focus()
    selected_borrower = borrower_tree.focus()
    if selected_book and selected_borrower:
        book_id, availability = book_tree.item(selected_book)['values'][0], book_tree.item(selected_book)['values'][4]
        borrower_id = borrower_tree.item(selected_borrower)['values'][0]

        if availability == "Yes":
            issue_date = datetime.now().date()
            due_date = issue_date + timedelta(days=14)
            c.execute("INSERT INTO borrowed (book_id, borrower_id, issue_date, due_date, returned) VALUES (?, ?, ?, ?, 0)",
                      (book_id, borrower_id, str(issue_date), str(due_date)))
            c.execute("UPDATE books SET available_copies = available_copies - 1 WHERE id=?", (book_id,))
            conn.commit()
            refresh_books()
            refresh_borrowed()
            messagebox.showinfo("Success", f"Book issued! Due date: {due_date}")
        else:
            messagebox.showerror("Error", "No copies available")
    else:
        messagebox.showerror("Error", "Select both Book and Borrower")

def return_book():
    selected = borrowed_tree.focus()
    if selected:
        borrowed_id = borrowed_tree.item(selected)['values'][0]
        c.execute("SELECT book_id, returned FROM borrowed WHERE id=?", (borrowed_id,))
        book_id, returned = c.fetchone()
        if returned == 0:
            c.execute("UPDATE borrowed SET returned=1 WHERE id=?", (borrowed_id,))
            c.execute("UPDATE books SET available_copies = available_copies + 1 WHERE id=?", (book_id,))
            conn.commit()
            refresh_books()
            refresh_borrowed()
            messagebox.showinfo("Returned", "Book returned successfully")
        else:
            messagebox.showerror("Error", "Book already returned")
    else:
        messagebox.showerror("Error", "Select a borrowed book from the Borrowed Books list")

# ---------------- Clear All Data ----------------
def clear_all_data():
    if messagebox.askyesno("Confirm", "Are you sure you want to delete ALL data?"):
        c.execute("DELETE FROM borrowed")
        c.execute("DELETE FROM books")
        c.execute("DELETE FROM borrowers")
        conn.commit()
        refresh_books()
        refresh_borrowers()
        refresh_borrowed()
        messagebox.showinfo("Cleared", "All data cleared!")

# ---------------- GUI ----------------
root = tk.Tk()
root.title("Library Management System")
root.geometry("1150x700")

# --- Book Frame ---
book_frame = tk.LabelFrame(root, text="Books")
book_frame.pack(fill="x", padx=10, pady=5)

tk.Label(book_frame, text="Title").grid(row=0, column=0, sticky="w")
title_entry = tk.Entry(book_frame)
title_entry.grid(row=0, column=1)

tk.Label(book_frame, text="Author").grid(row=0, column=2, sticky="w")
author_entry = tk.Entry(book_frame)
author_entry.grid(row=0, column=3)

tk.Label(book_frame, text="Total Copies").grid(row=0, column=4, sticky="w")
total_entry = tk.Entry(book_frame)
total_entry.grid(row=0, column=5)

tk.Button(book_frame, text="Add Book", command=add_book).grid(row=0, column=6)
tk.Button(book_frame, text="Delete Book", command=delete_book).grid(row=0, column=7)
tk.Button(book_frame, text="Issue Book", command=issue_book).grid(row=0, column=8)
tk.Button(book_frame, text="Return Book", command=return_book).grid(row=0, column=9)
tk.Button(book_frame, text="Clear All Data", command=clear_all_data, fg="red").grid(row=0, column=10)

# Scrollable Book TreeView
book_tree_frame = tk.Frame(root)
book_tree_frame.pack(fill="x", padx=10, pady=5)
book_tree_scroll = tk.Scrollbar(book_tree_frame)
book_tree_scroll.pack(side="right", fill="y")
book_tree = ttk.Treeview(book_tree_frame, columns=("ID", "Title", "Author", "Total", "Available"), show="headings", height=6, yscrollcommand=book_tree_scroll.set)
for col in ("ID", "Title", "Author", "Total", "Available"):
    book_tree.heading(col, text=col)
book_tree.pack(fill="x")
book_tree_scroll.config(command=book_tree.yview)

# --- Borrower Frame ---
borrower_frame = tk.LabelFrame(root, text="Borrowers")
borrower_frame.pack(fill="x", padx=10, pady=5)

tk.Label(borrower_frame, text="Name").grid(row=0, column=0, sticky="w")
borrower_name_entry = tk.Entry(borrower_frame)
borrower_name_entry.grid(row=0, column=1)

tk.Label(borrower_frame, text="Contact").grid(row=0, column=2, sticky="w")
borrower_contact_entry = tk.Entry(borrower_frame)
borrower_contact_entry.grid(row=0, column=3)

tk.Button(borrower_frame, text="Add Borrower", command=add_borrower).grid(row=0, column=4)
tk.Button(borrower_frame, text="Delete Borrower", command=delete_borrower).grid(row=0, column=5)

# Scrollable Borrower TreeView
borrower_tree_frame = tk.Frame(borrower_frame)
borrower_tree_frame.grid(row=1, column=0, columnspan=6, pady=5, sticky="nsew")
borrower_tree_scroll = tk.Scrollbar(borrower_tree_frame)
borrower_tree_scroll.pack(side="right", fill="y")
borrower_tree = ttk.Treeview(borrower_tree_frame, columns=("ID", "Name", "Contact"), show="headings", height=6, yscrollcommand=borrower_tree_scroll.set)
for col in ("ID", "Name", "Contact"):
    borrower_tree.heading(col, text=col)
borrower_tree.pack(fill="both", expand=True)
borrower_tree_scroll.config(command=borrower_tree.yview)

# --- Borrowed Books Frame ---
borrowed_frame = tk.LabelFrame(root, text="Borrowed Books")
borrowed_frame.pack(fill="x", padx=10, pady=5)

borrowed_tree_frame = tk.Frame(borrowed_frame)
borrowed_tree_frame.pack(fill="x")
borrowed_tree_scroll = tk.Scrollbar(borrowed_tree_frame)
borrowed_tree_scroll.pack(side="right", fill="y")
borrowed_tree = ttk.Treeview(borrowed_tree_frame, columns=("ID", "Book", "Borrower", "Issue Date", "Due Date", "Status", "Available"), show="headings", height=6, yscrollcommand=borrowed_tree_scroll.set)
for col in ("ID", "Book", "Borrower", "Issue Date", "Due Date", "Status", "Available"):
    borrowed_tree.heading(col, text=col)
borrowed_tree.pack(fill="x")
borrowed_tree_scroll.config(command=borrowed_tree.yview)

# Initialize tables
refresh_books()
refresh_borrowers()
refresh_borrowed()

root.mainloop()
