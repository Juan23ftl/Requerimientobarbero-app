import os
import re
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import mysql.connector
from mysql.connector import Error
import bcrypt


DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", "arroyolorenzo04*A"),
    "database": os.getenv("DB_NAME", "barberia"),
    "autocommit": False,
}

NUMERIC_PATTERN = re.compile(r"^\d+(\.\d{1,2})?$")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_PATTERN = re.compile(r"^\d{2}:\d{2}:\d{2}$")

def is_bcrypt_hash(value: str) -> bool:
    return isinstance(value, str) and value.startswith("$2")

def safe_float(text: str):
    if text and NUMERIC_PATTERN.match(text.strip()):
        return float(text)
    return None

def configure_styles():
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("TButton", font=("Segoe UI", 11, "bold"), padding=8)
    style.map("TButton", relief=[("pressed", "sunken"), ("!pressed", "flat")])
    style.configure("TLabel", font=("Segoe UI", 11))
    style.configure("TEntry", font=("Segoe UI", 11), padding=5)
    style.configure("TCombobox", font=("Segoe UI", 11), padding=5)
    style.configure("Treeview", font=("Segoe UI", 10), rowheight=25)
    style.configure("Treeview.Heading", font=("Segoe UI", 11, "bold"))

def show_info(msg): messagebox.showinfo("Información", msg)
def show_error(msg): messagebox.showerror("Error", msg)
def ask_yes_no(msg): return messagebox.askyesno("Confirmar", msg)


class DB:
    def __init__(self):
        self.conn = None
        self.cursor = None
        self.connect()

    def connect(self):
        try:
            self.conn = mysql.connector.connect(**DB_CONFIG)
            self.cursor = self.conn.cursor()
        except Error as e:
            show_error(f"No se pudo conectar a la BD: {e}")
            raise

    def execute(self, query, params=None, commit=False, many=False):
        try:
            if many:
                self.cursor.executemany(query, params or [])
            else:
                self.cursor.execute(query, params or ())
            if commit:
                self.conn.commit()
        except Error as e:
            if self.conn:
                self.conn.rollback()
            show_error(f"Error de BD: {e}")
            raise

    def fetchone(self):
        return self.cursor.fetchone()

    def fetchall(self):
        return self.cursor.fetchall()

    def close(self):
        try:
            if self.cursor: self.cursor.close()
            if self.conn: self.conn.close()
        except:
            pass


class LoginView(ttk.Frame):
    def __init__(self, master, db: DB, on_success):
        super().__init__(master, padding=20)
        self.db = db
        self.on_success = on_success

        tk.Label(self, text="🔑 Iniciar Sesión", font=("Segoe UI", 18, "bold")).pack(pady=10)
        ttk.Label(self, text="Usuario:").pack(anchor="w")
        self.entry_user = ttk.Entry(self, width=30)
        self.entry_user.pack(pady=5)

        ttk.Label(self, text="Contraseña:").pack(anchor="w")
        self.entry_pass = ttk.Entry(self, show="*", width=30)
        self.entry_pass.pack(pady=5)

        ttk.Button(self, text="Ingresar", command=self.login).pack(pady=15)

    def login(self):
        usuario = self.entry_user.get().strip()
        contrasena = self.entry_pass.get()
        if not usuario or not contrasena:
            show_error("Debe llenar todos los campos.")
            return
        try:
            self.db.execute("SELECT username, password FROM usuarios WHERE username=%s", (usuario,))
            row = self.db.fetchone()
            if not row:
                show_error("Usuario o contraseña incorrectos.")
                return
            _, stored = row
            ok = False
            if is_bcrypt_hash(stored):
                try:
                    ok = bcrypt.checkpw(contrasena.encode("utf-8"), stored.encode("utf-8"))
                except Exception:
                    ok = False
            else:
                ok = (contrasena == stored)
            if ok:
                show_info(f"Bienvenido {usuario}")
                self.on_success()
            else:
                show_error("Usuario o contraseña incorrectos.")
        except Exception:
            pass


class MenuView(tk.Toplevel):
    def __init__(self, master, db: DB):
        super().__init__(master)
        self.db = db
        self.title("Barbería El Mapache Bigotón - Menú Principal")
        self.geometry("460x480")
        self.configure(padx=20, pady=20)

        tk.Label(self, text="Menú Principal", font=("Segoe UI", 20, "bold")).pack(pady=12)
        ttk.Button(self, text="😎 Clientes", command=self.open_clientes, width=30).pack(pady=8)
        ttk.Button(self, text="💈 Servicios", command=self.open_servicios, width=30).pack(pady=8)
        ttk.Button(self, text="✂️ Cortes", command=self.open_cortes, width=30).pack(pady=8)
        ttk.Button(self, text="📅 Citas", command=self.open_citas, width=30).pack(pady=8)
        ttk.Button(self, text="🧔‍♂️ Barberos", command=self.open_barberos, width=30).pack(pady=8)

    def open_clientes(self): ClientesView(self, self.db)
    def open_servicios(self): ServiciosView(self, self.db)
    def open_cortes(self): CortesView(self, self.db)
    def open_citas(self): CitasView(self, self.db)
    def open_barberos(self): BarberosView(self, self.db)


class BaseCRUDWindow(tk.Toplevel):
    def __init__(self, master, db: DB, title):
        super().__init__(master)
        self.db = db
        self.title(title)
        self.configure(padx=16, pady=16)
        self.grid_columnconfigure(1, weight=1)
        self.tree = None
        self._add_tree_area()

    def _add_tree_area(self):
        frame = ttk.Frame(self)
        frame.grid(row=99, column=0, columnspan=3, sticky="nsew", pady=(10,0))
        self.grid_rowconfigure(99, weight=1)
        for i in range(3): self.grid_columnconfigure(i, weight=1)
        self.tree = ttk.Treeview(frame, show="headings", selectmode="browse")
        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscroll=vsb.set, xscroll=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)


class ClientesView(BaseCRUDWindow):

    pass

# --- CRUD SERVICIOS ---
class ServiciosView(BaseCRUDWindow):
  
    pass

# --- CRUD CORTES ---
class CortesView(BaseCRUDWindow):
    
    pass

# --- CRUD CITAS ---
class CitasView(BaseCRUDWindow):
   
    pass

# --- NUEVO CRUD BARBEROS ---
class BarberosView(BaseCRUDWindow):
    def __init__(self, master, db: DB):
        super().__init__(master, db, "Gestión de Barberos")

        ttk.Label(self, text="Nombre:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.entry_nombre = ttk.Entry(self)
        self.entry_nombre.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        ttk.Label(self, text="Apellido:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
        self.entry_apellido = ttk.Entry(self)
        self.entry_apellido.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        ttk.Label(self, text="Teléfono:").grid(row=2, column=0, padx=5, pady=5, sticky="e")
        self.entry_tel = ttk.Entry(self)
        self.entry_tel.grid(row=2, column=1, padx=5, pady=5, sticky="ew")

        ttk.Label(self, text="Correo:").grid(row=3, column=0, padx=5, pady=5, sticky="e")
        self.entry_correo = ttk.Entry(self)
        self.entry_correo.grid(row=3, column=1, padx=5, pady=5, sticky="ew")

        ttk.Label(self, text="Especialidad:").grid(row=4, column=0, padx=5, pady=5, sticky="e")
        self.entry_esp = ttk.Entry(self)
        self.entry_esp.grid(row=4, column=1, padx=5, pady=5, sticky="ew")

        ttk.Button(self, text="Agregar", command=self.agregar).grid(row=5, column=0, pady=8)
        ttk.Button(self, text="Actualizar", command=self.actualizar).grid(row=5, column=1, pady=8)
        ttk.Button(self, text="Eliminar", command=self.eliminar).grid(row=5, column=2, pady=8)

        self.tree["columns"] = ("ID", "Nombre", "Apellido", "Teléfono", "Correo", "Especialidad")
        for col, w in [
            ("ID", 50),
            ("Nombre", 120),
            ("Apellido", 120),
            ("Teléfono", 100),
            ("Correo", 160),
            ("Especialidad", 150)
        ]:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w, anchor="center")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.cargar()

    def cargar(self):
        for r in self.tree.get_children(): self.tree.delete(r)
        try:
            self.db.execute("SELECT id, nombre, apellido, telefono, correo, especialidad FROM barberos")
            for row in self.db.fetchall():
                self.tree.insert("", tk.END, values=row)
        except Exception:
            pass

    def on_select(self, _):
        sel = self.tree.selection()
        if not sel: return
        v = self.tree.item(sel[0])["values"]
        self.entry_nombre.delete(0, tk.END); self.entry_nombre.insert(0, v[1])
        self.entry_apellido.delete(0, tk.END); self.entry_apellido.insert(0, v[2])
        self.entry_tel.delete(0, tk.END); self.entry_tel.insert(0, v[3])
        self.entry_correo.delete(0, tk.END); self.entry_correo.insert(0, v[4])
        self.entry_esp.delete(0, tk.END); self.entry_esp.insert(0, v[5])

    def agregar(self):
        n, a, t, c, e = (self.entry_nombre.get().strip(), self.entry_apellido.get().strip(),
                         self.entry_tel.get().strip(), self.entry_correo.get().strip(),
                         self.entry_esp.get().strip())
        if not n or not a:
            show_error("Nombre y Apellido son obligatorios.")
            return
        try:
            self.db.execute(
                "INSERT INTO barberos (nombre, apellido, telefono, correo, especialidad) VALUES (%s,%s,%s,%s,%s)",
                (n, a, t, c, e), commit=True)
            show_info("Barbero agregado.")
            self.cargar()
        except Exception:
            pass

    def actualizar(self):
        sel = self.tree.selection()
        if not sel:
            show_error("Seleccione un barbero.")
            return
        bid = self.tree.item(sel[0])["values"][0]
        n, a, t, c, e = (self.entry_nombre.get().strip(), self.entry_apellido.get().strip(),
                         self.entry_tel.get().strip(), self.entry_correo.get().strip(),
                         self.entry_esp.get().strip())
        if not n or not a:
            show_error("Nombre y Apellido son obligatorios.")
            return
        try:
            self.db.execute(
                "UPDATE barberos SET nombre=%s, apellido=%s, telefono=%s, correo=%s, especialidad=%s WHERE id=%s",
                (n, a, t, c, e, bid), commit=True)
            show_info("Barbero actualizado.")
            self.cargar()
        except Exception:
            pass

    def eliminar(self):
        sel = self.tree.selection()
        if not sel:
            show_error("Seleccione un barbero.")
            return
        bid = self.tree.item(sel[0])["values"][0]
        if not ask_yes_no("¿Eliminar barbero seleccionado?"):
            return
        try:
            self.db.execute("DELETE FROM barberos WHERE id=%s", (bid,), commit=True)
            show_info("Barbero eliminado.")
            self.cargar()
        except Exception:
            pass

# --- APP PRINCIPAL ---
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Login - Barbería El Mapache Bigotón")
        self.geometry("420x260")
        configure_styles()
        self.db = DB()
        self.login_frame = LoginView(self, self.db, on_success=self.open_menu)
        self.login_frame.pack(expand=True, fill="both")

    def open_menu(self):
        self.login_frame.destroy()
        MenuView(self, self.db)

    def on_closing(self):
        try: self.db.close()
        finally: self.destroy()

if __name__ == "__main__":
    app = App()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
