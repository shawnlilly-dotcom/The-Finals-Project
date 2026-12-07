import tkinter as tk
from tkinter import messagebox, ttk
from database import add_game, create_database, get_games, search_games, update_game, delete_game, register_user, authenticate_user, get_dashboard_metrics

create_database()
current_user = None

BG = "#20232A"
PANEL = "#2C313C"
TEXT = "#FFFFFF"

# Main application window
root = tk.Tk()
root.title("GameVault - Video Game Collection Manager")
root.geometry("900x750")
root.minsize(700, 600)
root.configure(bg=BG)

tk.Label(
    root,
    text="GameVault",
    font=("Arial", 28, "bold"),
    bg=BG,
    fg=TEXT
).pack(pady=(20, 3))

tk.Label(
    root,
    text="Personal Video Game Collection Manager",
    font=("Arial", 12),
    bg=BG,
    fg="#BBBBBB"
).pack()

# Main container
panel = tk.Frame(root, bg=PANEL)
panel.pack(padx=25, pady=20, fill="both", expand=True)

# Separate screens
main_frame = tk.Frame(panel, bg=PANEL)
collection_frame = tk.Frame(panel, bg=PANEL)
dashboard_frame = tk.Frame(panel, bg=PANEL)


def show_main():
    """Return to the Add Game screen."""
    collection_frame.pack_forget()
    dashboard_frame.pack_forget()
    main_frame.pack(fill="both", expand=True)


def show_collection():
    """Open the collection screen and refresh saved games."""
    main_frame.pack_forget()
    dashboard_frame.pack_forget()
    collection_frame.pack(fill="both", expand=True)
    refresh_games()


def populate_table(games):
    """Display a list of games in the collection table."""
    for item in game_table.get_children():
        game_table.delete(item)

    for game in games:
        values = tuple(
            "" if value is None else value
            for value in game
        )
        game_table.insert("", "end", values=values)


def refresh_games():
    """Load all saved games from SQLite."""
    try:
        populate_table(get_games(current_user[0]))
    except Exception:
        messagebox.showerror(
            "Database Error",
            "Could not load your game collection. Please try again."
        )


def perform_search():
    """Search saved games and display matching results."""
    search_text = search_entry.get().strip()

    if not search_text:
        refresh_games()
        return

    try:
        results = search_games(current_user[0], search_text)
    except Exception:
        messagebox.showerror(
            "Database Error",
            "Could not search games. Please try again."
        )
        return

    populate_table(results)

    if not results:
        messagebox.showinfo(
            "No Results",
            f"No games found matching '{search_text}'."
        )

def save_game():
    """Validate and save a new game."""
    title = title_entry.get().strip()
    genre = genre_entry.get().strip()
    platform = platform_entry.get().strip()
    status = status_combo.get()
    rating = rating_entry.get().strip()

    if not title:
        messagebox.showwarning(
            "Missing Title",
            "Please enter a game title."
        )
        title_entry.focus_set()
        return

    try:
        add_game(
            current_user[0],
            title,
            genre,
            platform,
            status,
            rating
        )
    except ValueError as error:
        messagebox.showerror(
            "Invalid Input",
            str(error)
        )
        return
    except Exception:
        messagebox.showerror(
            "Database Error",
            "Could not save the game. Please try again."
        )
        return

    refresh_games()

    title_entry.delete(0, tk.END)
    genre_entry.delete(0, tk.END)
    platform_entry.delete(0, tk.END)
    rating_entry.delete(0, tk.END)
    status_combo.set("Not Started")
    title_entry.focus_set()

    messagebox.showinfo(
        "Saved",
        f"{title} was added to your collection."
    )


# -----------------------------
# GV-04.1 - EDIT GAME FORM
# -----------------------------

def open_edit_game():
    """Open an edit form for the selected game."""
    selected_items = game_table.selection()

    if not selected_items:
        messagebox.showwarning(
            "No Game Selected",
            "Please select a game from the collection first."
        )
        return

    selected_game = game_table.item(
        selected_items[0],
        "values"
    )

    game_id = selected_game[0]
    game_title = selected_game[1]
    game_genre = selected_game[2]
    game_platform = selected_game[3]
    game_status = selected_game[4]
    game_rating = selected_game[5]

    edit_window = tk.Toplevel(root)
    edit_window.title("GameVault - Edit Game")
    edit_window.geometry("450x510")
    edit_window.resizable(False, False)
    edit_window.configure(bg=BG)
    edit_window.transient(root)
    edit_window.grab_set()

    tk.Label(
        edit_window,
        text="Edit Game Information",
        font=("Arial", 18, "bold"),
        bg=BG,
        fg=TEXT
    ).pack(pady=(20, 15))

    edit_form = tk.Frame(edit_window, bg=PANEL)
    edit_form.pack(fill="both", expand=True, padx=20, pady=10)

    def add_edit_label(text):
        tk.Label(
            edit_form,
            text=text,
            bg=PANEL,
            fg=TEXT,
            anchor="w"
        ).pack(fill="x", padx=20, pady=(10, 3))

    add_edit_label("Title")
    edit_title = ttk.Entry(edit_form)
    edit_title.pack(fill="x", padx=20)
    edit_title.insert(0, game_title)

    add_edit_label("Genre")
    edit_genre = ttk.Entry(edit_form)
    edit_genre.pack(fill="x", padx=20)
    edit_genre.insert(0, game_genre)

    add_edit_label("Platform")
    edit_platform = ttk.Entry(edit_form)
    edit_platform.pack(fill="x", padx=20)
    edit_platform.insert(0, game_platform)

    add_edit_label("Completion Status")
    edit_status = ttk.Combobox(
        edit_form,
        values=["Not Started", "In Progress", "Completed"],
        state="readonly"
    )
    edit_status.pack(fill="x", padx=20)
    edit_status.set(game_status)

    add_edit_label("Rating (1-10, optional)")
    edit_rating = ttk.Entry(edit_form)
    edit_rating.pack(fill="x", padx=20)

    if game_rating not in (None, "", "None"):
        edit_rating.insert(0, game_rating)

    def save_edit():
        """Save changes to the selected game in SQLite."""
        new_title = edit_title.get().strip()
        new_genre = edit_genre.get().strip()
        new_platform = edit_platform.get().strip()
        new_status = edit_status.get()
        new_rating = edit_rating.get().strip()

        if not new_title:
            messagebox.showwarning(
                "Missing Title",
                "Please enter a game title.",
                parent=edit_window
            )
            edit_title.focus_set()
            return

        if not current_user:
            messagebox.showwarning(
                "Sign In Required",
                "Please sign in before editing a game.",
                parent=edit_window
            )
            return

        try:
            rows_updated = update_game(
                current_user[0],
                game_id,
                new_title,
                new_genre,
                new_platform,
                new_status,
                new_rating
            )

            if rows_updated == 0:
                messagebox.showwarning(
                    "Game Not Found",
                    "This game is no longer available.",
                    parent=edit_window
                )
                return

        except ValueError as error:
            messagebox.showerror(
                "Invalid Input",
                str(error),
                parent=edit_window
            )
            edit_rating.focus_set()
            return

        except Exception:
            messagebox.showerror(
                "Database Error",
                "Could not update the game. Please try again.",
                parent=edit_window
            )
            return

        refresh_games()
        edit_window.destroy()

        messagebox.showinfo(
            "Game Updated",
            f"{new_title} was updated successfully."
        )

    button_frame = tk.Frame(edit_form, bg=PANEL)
    button_frame.pack(pady=20)

    ttk.Button(
        button_frame,
        text="Save Changes",
        command=save_edit
    ).pack(side="left", padx=5)

    ttk.Button(
        button_frame,
        text="Cancel",
        command=edit_window.destroy
    ).pack(side="left", padx=5)

    edit_title.focus_set()

# -----------------------------
# GV-05 - DELETE GAME
# -----------------------------

def delete_selected_game():
    """Delete the selected game after confirmation."""

    selected_items = game_table.selection()

    if not selected_items:
        messagebox.showwarning(
            "No Game Selected",
            "Please select a game from the collection first."
        )
        return

    selected_game = game_table.item(selected_items[0], "values")

    game_id = selected_game[0]
    game_title = selected_game[1]

    confirm = messagebox.askyesno(
        "Confirm Delete",
        f"Are you sure you want to delete '{game_title}'?\n\n"
        "This action cannot be undone."
    )

    if not confirm:
        return

    try:
        rows_deleted = delete_game(current_user[0], game_id)

        if rows_deleted == 0:
            messagebox.showwarning(
                "Game Not Found",
                "This game no longer exists in the database."
            )
            refresh_games()
            return

    except Exception:
        messagebox.showerror(
            "Database Error",
            "Unable to delete the game. Please try again."
        )
        return

    refresh_games()

    messagebox.showinfo(
        "Game Deleted",
        f"'{game_title}' was deleted successfully."
    )
# -----------------------------
# MAIN SCREEN - ADD GAME
# -----------------------------

tk.Label(
    main_frame,
    text="Add a Game",
    font=("Arial", 18, "bold"),
    bg=PANEL,
    fg=TEXT
).pack(pady=(20, 15))

form = tk.Frame(main_frame, bg=PANEL)
form.pack(fill="x", padx=20)


def form_label(text, row, column):
    tk.Label(
        form,
        text=text,
        bg=PANEL,
        fg=TEXT,
        anchor="w"
    ).grid(
        row=row,
        column=column,
        sticky="w",
        padx=8,
        pady=(6, 2)
    )


form.columnconfigure(0, weight=1)
form.columnconfigure(1, weight=1)

form_label("Title", 0, 0)
form_label("Genre", 0, 1)

title_entry = ttk.Entry(form)
title_entry.grid(row=1, column=0, sticky="ew", padx=8)

genre_entry = ttk.Entry(form)
genre_entry.grid(row=1, column=1, sticky="ew", padx=8)

form_label("Platform", 2, 0)
form_label("Completion Status", 2, 1)

platform_entry = ttk.Entry(form)
platform_entry.grid(row=3, column=0, sticky="ew", padx=8)

status_combo = ttk.Combobox(
    form,
    values=["Not Started", "In Progress", "Completed"],
    state="readonly"
)
status_combo.set("Not Started")
status_combo.grid(row=3, column=1, sticky="ew", padx=8)
form_label("Rating (1-10, optional)", 4, 0)

rating_entry = ttk.Entry(form)
rating_entry.grid(row=5, column=0, sticky="ew", padx=8)

ttk.Button(
    main_frame,
    text="Add Game",
    command=save_game
).pack(pady=(20, 10))

ttk.Button(
    main_frame,
    text="View Game Collection",
    command=show_collection
).pack(pady=10)


# GV-06.3 - DASHBOARD DISPLAY

def refresh_dashboard():
    if current_user is None:
        return False

    try:
        metrics = get_dashboard_metrics(current_user[0])
    except Exception:
        messagebox.showerror(
            "Dashboard Error",
            "Could not load the dashboard. Please try again."
        )
        return False

    for key, variable in dashboard_values.items():
        value = metrics[key]
        variable.set(
            f"{value:.1f}%" if key == "completion_percentage"
            else str(value)
        )

    dashboard_progress["value"] = metrics["completion_percentage"]
    return True


def show_dashboard():
    if not refresh_dashboard():
        return
    main_frame.pack_forget()
    collection_frame.pack_forget()
    dashboard_frame.pack(fill="both", expand=True)


ttk.Button(main_frame, text="View Dashboard", command=show_dashboard).pack(pady=10)

tk.Label(dashboard_frame, text="Collection Dashboard", font=("Arial", 20, "bold"),
         bg=PANEL, fg=TEXT).pack(pady=(20, 15))

metrics_frame = tk.Frame(dashboard_frame, bg=PANEL)
metrics_frame.pack(fill="x", padx=25)
metrics_frame.columnconfigure(0, weight=1, uniform="metrics")
metrics_frame.columnconfigure(1, weight=1, uniform="metrics")
dashboard_values = {}
for index, (key, label) in enumerate((
    ("total", "Total Games"), ("not_started", "Not Started"),
    ("in_progress", "In Progress"), ("completed", "Completed"),
    ("completion_percentage", "Completion Percentage"), ("platforms", "Unique Platforms")
)):
    card = tk.Frame(metrics_frame, bg=BG)
    card.grid(row=index // 2, column=index % 2, sticky="nsew", padx=6, pady=6)
    tk.Label(card, text=label, bg=BG, fg=TEXT, font=("Arial", 11)).pack(pady=(8, 2))
    variable = tk.StringVar(value="0.0%" if key == "completion_percentage" else "0")
    dashboard_values[key] = variable
    tk.Label(card, textvariable=variable, bg=BG, fg=TEXT,
             font=("Arial", 22, "bold")).pack(pady=(0, 8))

dashboard_progress = ttk.Progressbar(dashboard_frame, maximum=100, mode="determinate")
dashboard_progress.pack(fill="x", padx=31, pady=12)
ttk.Button(dashboard_frame, text="Refresh Dashboard", command=refresh_dashboard).pack(pady=4)
ttk.Button(dashboard_frame, text="Back to Main", command=show_main).pack(pady=(4, 12))


# -----------------------------
# COLLECTION SCREEN
# -----------------------------

tk.Label(
    collection_frame,
    text="My Game Collection",
    font=("Arial", 18, "bold"),
    bg=PANEL,
    fg=TEXT
).pack(pady=(20, 15))

search_frame = tk.Frame(collection_frame, bg=PANEL)
search_frame.pack(fill="x", padx=20, pady=(0, 15))

search_entry = ttk.Entry(search_frame)
search_entry.pack(
    side="left",
    fill="x",
    expand=True,
    padx=(0, 10)
)

search_button = ttk.Button(
    search_frame,
    text="Search",
    command=perform_search
)
search_button.pack(side="left")

search_entry.bind(
    "<Return>",
    lambda event: perform_search()
)

table_frame = tk.Frame(collection_frame, bg=PANEL)
table_frame.pack(
    fill="both",
    expand=True,
    padx=20,
    pady=(0, 15)
)

columns = (
    "ID",
    "Title",
    "Genre",
    "Platform",
    "Status",
    "Rating"
)

game_table = ttk.Treeview(
    table_frame,
    columns=columns,
    show="headings",
    height=12,
    selectmode="browse"
)

for col in columns:
    game_table.heading(col, text=col)
    game_table.column(
        col,
        width=65 if col == "ID" else 145,
        stretch=(col != "ID")
    )

scrollbar = ttk.Scrollbar(
    table_frame,
    orient="vertical",
    command=game_table.yview
)

game_table.configure(yscrollcommand=scrollbar.set)

game_table.pack(
    side="left",
    fill="both",
    expand=True
)

scrollbar.pack(side="right", fill="y")

# Edit Selected Game button
ttk.Button(
    collection_frame,
    text="Edit Selected Game",
    command=open_edit_game
).pack(pady=(0, 10))

# Delete Selected Game button
ttk.Button(
    collection_frame,
    text="Delete Selected Game",
    command=delete_selected_game
).pack(pady=(0, 10))

# Refresh Collection button
ttk.Button(
    collection_frame,
    text="Refresh Collection",
    command=refresh_games
).pack(pady=(0, 10))

# Back to Main button
ttk.Button(
    collection_frame,
    text="Back to Main",
    command=show_main
).pack(pady=(0, 20))

# -----------------------------
# START APPLICATION
# -----------------------------

# Account screens and session controls
account_bar = tk.Frame(root, bg=BG)
account_label = tk.Label(account_bar, bg=BG, fg=TEXT)
account_label.pack(side="left", padx=10)
login_frame = tk.Frame(panel, bg=PANEL)


def show_login():
    global current_user
    current_user = None
    account_bar.pack_forget()
    main_frame.pack_forget()
    collection_frame.pack_forget()
    dashboard_frame.pack_forget()
    for key, variable in dashboard_values.items():
        variable.set("0.0%" if key == "completion_percentage" else "0")
    dashboard_progress["value"] = 0
    populate_table([])
    for entry in (title_entry, genre_entry, platform_entry, search_entry,
                  login_username, login_password):
        entry.delete(0, tk.END)
    status_combo.set("Not Started")
    login_frame.pack(fill="both", expand=True)
    login_username.focus_set()


def sign_in():
    global current_user
    try:
        user = authenticate_user(login_username.get(), login_password.get())
    except Exception as error:
        messagebox.showerror("Login Error", str(error))
        return
    login_password.delete(0, tk.END)
    if user is None:
        messagebox.showerror("Login Failed", "Invalid username or password.")
        return
    current_user = user
    login_frame.pack_forget()
    account_label.config(text=f"Signed in as: {user[1]}")
    account_bar.pack(before=panel, fill="x", padx=25)
    show_main()
    title_entry.focus_set()


def open_registration():
    window = tk.Toplevel(root)
    window.title("GameVault - Create Account")
    window.geometry("420x420")
    window.configure(bg=PANEL)
    window.transient(root)
    window.grab_set()
    tk.Label(window, text="Create Account", font=("Arial", 20, "bold"), bg=PANEL, fg=TEXT).pack(pady=20)
    entries = []
    for label in ("Username", "Password (at least 8 characters)", "Confirm Password"):
        tk.Label(window, text=label, bg=PANEL, fg=TEXT).pack(pady=(8, 3))
        entry = ttk.Entry(window, show="*" if entries else "")
        entry.pack(fill="x", padx=45)
        entries.append(entry)

    def submit():
        username, password, confirm = (entry.get() for entry in entries)
        if password != confirm:
            messagebox.showwarning("Password Mismatch", "Passwords must match.", parent=window)
            return
        try:
            register_user(username, password)
        except Exception as error:
            messagebox.showerror("Registration Error", str(error), parent=window)
            return
        window.destroy()
        login_username.delete(0, tk.END)
        login_username.insert(0, username.strip())
        login_password.delete(0, tk.END)
        messagebox.showinfo("Account Created", "Your account is ready. Please sign in.")
        login_password.focus_set()

    ttk.Button(window, text="Create Account", command=submit).pack(pady=20)
    ttk.Button(window, text="Cancel", command=window.destroy).pack()
    entries[0].focus_set()



def sign_out():
    show_login()
    messagebox.showinfo(
        "Signed Out",
        "You have successfully signed out."
    )


ttk.Button(account_bar, text="Sign Out", command=sign_out).pack(side="right")

tk.Label(login_frame, text="Sign In", font=("Arial", 22, "bold"), bg=PANEL, fg=TEXT).pack(pady=(35, 20))
tk.Label(login_frame, text="Username", bg=PANEL, fg=TEXT).pack()
login_username = ttk.Entry(login_frame, width=35)
login_username.pack(pady=(5, 15))
tk.Label(login_frame, text="Password", bg=PANEL, fg=TEXT).pack()
login_password = ttk.Entry(login_frame, width=35, show="*")
login_password.pack(pady=(5, 15))
login_password.bind("<Return>", lambda event: sign_in())
ttk.Button(login_frame, text="Sign In", command=sign_in).pack(pady=10)
ttk.Button(login_frame, text="Create Account", command=open_registration).pack(pady=10)
show_login()
root.mainloop()
