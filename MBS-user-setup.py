import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import ttkbootstrap as ttk_bootstrap
from ttkbootstrap.constants import *
import sqlite3
import configparser
import os
from datetime import datetime
import json

# Try to import reportlab, handle gracefully if not available
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    print("Warning: ReportLab not installed. PDF generation will be disabled.")
    print("To enable PDF generation, install reportlab: pip install reportlab")

class MBSUserSetupApp:
    def __init__(self):
        # Initialize the main window
        self.root = ttk_bootstrap.Window(themename="superhero")
        self.root.title("MBS User Setup Application")
        self.root.geometry("1200x800")
        
        # Initialize database
        self.init_database()
        
        # Load configuration data
        self.load_config_data()
        
        # Create the GUI
        self.create_gui()
        
    def init_database(self):
        """Initialize SQLite database with user table"""
        self.conn = sqlite3.connect('mbs_users.db')
        self.cursor = self.conn.cursor()
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                firstName TEXT NOT NULL,
                lastName TEXT NOT NULL,
                userName TEXT NOT NULL UNIQUE,
                emailAddress TEXT NOT NULL,
                phoneNumber TEXT,
                computerName TEXT,
                company TEXT NOT NULL,
                department TEXT NOT NULL,
                jobTitle TEXT NOT NULL,
                status TEXT NOT NULL,
                password TEXT,
                userCity TEXT,
                userState TEXT,
                created_date TEXT,
                ini_file_created BOOLEAN DEFAULT 0,
                pdf_generated BOOLEAN DEFAULT 0
            )
        ''')
        
        # Create checklist table for per-user checklists
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_checklist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                checklist_item TEXT NOT NULL,
                completed BOOLEAN DEFAULT 0,
                completed_date TEXT,
                notes TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
        ''')
        self.conn.commit()
        
    def load_config_data(self):
        """Load dropdown values and templates"""
        # Placeholder data - you can replace these with your actual values
        self.companies = ["Whirlwind", "Apland Consulting", "BIM Built Innovations", "Contract Engineer", "Contract Drafter", "Contract MBS Dev", "GoSteel Design", "Mexico Group", "Pennar", "SCMW", "Synergeer Engineering", "ACM Supply & Steel", "Alabama Steel", "All-Steel Building Systems", "A-State Metal Buildings", "Beachy Buildings", "Blast Resource Group", "Box Metal Buildings", "Brenham Iron Works", "Caribbean Structural Systems / Aptec Building Systems", "Crest Structures", "Delta Consolidated", "Forge Building Company", "Generic PMFG", "Gulf Coast Metal Buildings", "Gulf Stream", "Hess Services", "Homewood Metalworks", "Icon Building Company", "Intercoastal Builders", "Maverick", "MBMI", "Metal Building Industries", "Moore Construction", "Ostro Steel Structures", "P/C Quality (Union Lasteel)", "Rapidset Buildings", "Show Me Steel Buildings", "Sinecera Metal Buildings", "Thompson Metal Supply", "Triad Corrugated Metal Inc.", "US Building Technologies Inc", "WSB Assets, Inc.", "Your Metal Building Connection", "AMF Steel", "Buck Steel", "EBCOFGA", "Federal Steel Systems", "Gable Steel", "MBO", "Olympia Steel", "Olympia Steel CA", "Peak Steel", "Premier", "Renegade", "Revere Steel", "Rhino Steel Buildings", "Topline", "Worldwide Steel Buildings", "MBS"]
        self.departments = ["NA", "Contract_DEV", "Contract_DE", "Drafting", "Engineering", "Estimating", "IT", "Other_Outside", "Other_WW", "PMFG", "Project Mgmt", "PvtLabel", "Sales", "SturdiStorage", "Unknown"]
        self.job_titles = ["Manager", "Developer", "Analyst", "Specialist", "Director"]
        self.statuses = ["Active", "Inactive", "Pending", "Removed"]
        
        # Department permissions mapping
        self.dept_permissions = {
            "NA": [], 
            "Contract_DEV": [], 
            "Contract_DE": [], 
            "Drafting": [], 
            "Engineering": [], 
            "Estimating": [], 
            "IT": [], 
            "Other_Outside": [], 
            "Other_WW": [], 
            "PMFG": [], 
            "Project Mgmt": [], 
            "PvtLabel": [], 
            "Sales": [], 
            "SturdiStorage": [], 
            "Unknown": [],
            "IT": ["Domain Admins", "IT Support", "Server Access", "Network Admin"],
            "HR": ["HR Staff", "Employee Records", "Payroll Access"],
            "Finance": ["Finance Team", "Accounting Access", "Budget Management"],
            "Engineering": ["Engineering Team", "CAD Access", "Project Management"],
            "Sales": ["Sales Team", "CRM Access", "Customer Data"]
        }
        
        # Default checklist items
        self.default_checklist_items = [
            "Verify user information: First Name, Last Name, Computer Name, Password, Phone Number, Email, Company, Department, Status.",
            "Create user account in Active Directory.",
            "Add user to appropriate security groups.",
            "Create user in MBS License spreadsheet. Mark status as 'Pending'.",
            "Create MBS User Change Request table in MBS License spreadsheet. Paste into email to MBS Support.",
            "Create MBS License Request form. Attach to email to MBS Support",
            "Send email to MBS Support",
            "Generate user .ini files.",
            "Upon recieving new UserList.mul file from MBS support, backup and replace existing UserList.mul files on all MBS Servers."
            "Mark user status on MBS License spreadsheet to 'Active'."
            "Send setup instructions to user.",
            "Send user credentials for Cloudflare and MBS in a separate email."
        ]
        
        # INI template
        self.ini_template = """[User Settings]
CompanyName={company_name}
UserName={user_name}
Department={department}
JobTitle={job_title}
Status={status}
CreatedDate={created_date}

[Database Settings]
Server=MBS-SERVER
Database=MBS_{company_code}
Timeout=30

[Application Settings]
AutoLogin=false
SavePassword=false
Theme=default
"""

    def create_gui(self):
        """Create the main GUI interface"""
        # Create main frame
        main_frame = ttk_bootstrap.Frame(self.root, padding="10")
        main_frame.pack(fill=BOTH, expand=True)
        
        # Create notebook for tabs
        notebook = ttk_bootstrap.Notebook(main_frame)
        notebook.pack(fill=BOTH, expand=True)
        
        # User Entry Tab
        self.create_user_entry_tab(notebook)
        
        # Checklist Tab
        self.create_checklist_tab(notebook)
        
        # User List Tab
        self.create_user_list_tab(notebook)
        
        # Files Tab
        self.create_files_tab(notebook)
        
    def create_user_entry_tab(self, notebook):
        """Create the user entry form tab"""
        user_frame = ttk_bootstrap.Frame(notebook, padding="10")
        notebook.add(user_frame, text="User Entry")
        
        # Create scrollable frame
        canvas = tk.Canvas(user_frame)
        scrollbar = ttk_bootstrap.Scrollbar(user_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk_bootstrap.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Enable mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def _bind_to_mousewheel(event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        def _unbind_from_mousewheel(event):
            canvas.unbind_all("<MouseWheel>")
        
        canvas.bind('<Enter>', _bind_to_mousewheel)
        canvas.bind('<Leave>', _unbind_from_mousewheel)
        
        # Form fields
        self.form_vars = {}
        row = 0
        
        # Personal Information Section
        ttk_bootstrap.Label(scrollable_frame, text="Personal Information", 
                           font=("Arial", 12, "bold")).grid(row=row, column=0, columnspan=2, 
                                                            sticky="w", pady=(0, 10))
        row += 1
        
        # First Name
        ttk_bootstrap.Label(scrollable_frame, text="First Name:").grid(row=row, column=0, sticky="w", pady=2)
        self.form_vars['firstName'] = tk.StringVar()
        ttk_bootstrap.Entry(scrollable_frame, textvariable=self.form_vars['firstName'], width=30).grid(row=row, column=1, sticky="w", pady=2, padx=(10, 0))
        row += 1
        
        # Last Name
        ttk_bootstrap.Label(scrollable_frame, text="Last Name:").grid(row=row, column=0, sticky="w", pady=2)
        self.form_vars['lastName'] = tk.StringVar()
        ttk_bootstrap.Entry(scrollable_frame, textvariable=self.form_vars['lastName'], width=30).grid(row=row, column=1, sticky="w", pady=2, padx=(10, 0))
        row += 1
        
        # Username (auto-generated, read-only)
        ttk_bootstrap.Label(scrollable_frame, text="Username:").grid(row=row, column=0, sticky="w", pady=2)
        self.form_vars['userName'] = tk.StringVar()
        username_entry = ttk_bootstrap.Entry(scrollable_frame, textvariable=self.form_vars['userName'], 
                                           width=30, state="readonly")
        username_entry.grid(row=row, column=1, sticky="w", pady=2, padx=(10, 0))
        
        # Bind events to auto-generate username
        self.form_vars['firstName'].trace_add('write', self.generate_username)
        self.form_vars['lastName'].trace_add('write', self.generate_username)
        row += 1
        
        # Email Address
        ttk_bootstrap.Label(scrollable_frame, text="Email Address:").grid(row=row, column=0, sticky="w", pady=2)
        self.form_vars['emailAddress'] = tk.StringVar()
        ttk_bootstrap.Entry(scrollable_frame, textvariable=self.form_vars['emailAddress'], width=30).grid(row=row, column=1, sticky="w", pady=2, padx=(10, 0))
        row += 1
        
        # Phone Number
        ttk_bootstrap.Label(scrollable_frame, text="Phone Number:").grid(row=row, column=0, sticky="w", pady=2)
        self.form_vars['phoneNumber'] = tk.StringVar()
        ttk_bootstrap.Entry(scrollable_frame, textvariable=self.form_vars['phoneNumber'], width=30).grid(row=row, column=1, sticky="w", pady=2, padx=(10, 0))
        row += 1
        
        # Computer Name
        ttk_bootstrap.Label(scrollable_frame, text="Computer Name:").grid(row=row, column=0, sticky="w", pady=2)
        self.form_vars['computerName'] = tk.StringVar()
        ttk_bootstrap.Entry(scrollable_frame, textvariable=self.form_vars['computerName'], width=30).grid(row=row, column=1, sticky="w", pady=2, padx=(10, 0))
        row += 1
        
        # Work Information Section
        ttk_bootstrap.Label(scrollable_frame, text="Work Information", 
                           font=("Arial", 12, "bold")).grid(row=row, column=0, columnspan=2, 
                                                            sticky="w", pady=(20, 10))
        row += 1
        
        # Company (Dropdown)
        ttk_bootstrap.Label(scrollable_frame, text="Company:").grid(row=row, column=0, sticky="w", pady=2)
        self.form_vars['company'] = tk.StringVar()
        company_combo = ttk_bootstrap.Combobox(scrollable_frame, textvariable=self.form_vars['company'], 
                                              values=self.companies, width=27)
        company_combo.grid(row=row, column=1, sticky="w", pady=2, padx=(10, 0))
        row += 1
        
        # Department (Dropdown)
        ttk_bootstrap.Label(scrollable_frame, text="Department:").grid(row=row, column=0, sticky="w", pady=2)
        self.form_vars['department'] = tk.StringVar()
        self.dept_combo = ttk_bootstrap.Combobox(scrollable_frame, textvariable=self.form_vars['department'], 
                                                values=self.departments, width=27)
        self.dept_combo.grid(row=row, column=1, sticky="w", pady=2, padx=(10, 0))
        self.dept_combo.bind('<<ComboboxSelected>>', self.update_permissions)
        row += 1
        
        # Job Title (Dropdown)
        ttk_bootstrap.Label(scrollable_frame, text="Job Title:").grid(row=row, column=0, sticky="w", pady=2)
        self.form_vars['jobTitle'] = tk.StringVar()
        ttk_bootstrap.Combobox(scrollable_frame, textvariable=self.form_vars['jobTitle'], 
                              values=self.job_titles, width=27).grid(row=row, column=1, sticky="w", pady=2, padx=(10, 0))
        row += 1
        
        # Status (Dropdown)
        ttk_bootstrap.Label(scrollable_frame, text="Status:").grid(row=row, column=0, sticky="w", pady=2)
        self.form_vars['status'] = tk.StringVar()
        ttk_bootstrap.Combobox(scrollable_frame, textvariable=self.form_vars['status'], 
                              values=self.statuses, width=27).grid(row=row, column=1, sticky="w", pady=2, padx=(10, 0))
        row += 1
        
        # Password
        ttk_bootstrap.Label(scrollable_frame, text="Password:").grid(row=row, column=0, sticky="w", pady=2)
        self.form_vars['password'] = tk.StringVar()
        ttk_bootstrap.Entry(scrollable_frame, textvariable=self.form_vars['password'], 
                           width=30, show="*").grid(row=row, column=1, sticky="w", pady=2, padx=(10, 0))
        row += 1
        
        # Location Information Section
        ttk_bootstrap.Label(scrollable_frame, text="Location Information", 
                           font=("Arial", 12, "bold")).grid(row=row, column=0, columnspan=2, 
                                                            sticky="w", pady=(20, 10))
        row += 1
        
        # User City
        ttk_bootstrap.Label(scrollable_frame, text="City:").grid(row=row, column=0, sticky="w", pady=2)
        self.form_vars['userCity'] = tk.StringVar()
        ttk_bootstrap.Entry(scrollable_frame, textvariable=self.form_vars['userCity'], width=30).grid(row=row, column=1, sticky="w", pady=2, padx=(10, 0))
        row += 1
        
        # User State
        ttk_bootstrap.Label(scrollable_frame, text="State:").grid(row=row, column=0, sticky="w", pady=2)
        self.form_vars['userState'] = tk.StringVar()
        ttk_bootstrap.Entry(scrollable_frame, textvariable=self.form_vars['userState'], width=30).grid(row=row, column=1, sticky="w", pady=2, padx=(10, 0))
        row += 1
        
        # Permissions Display
        ttk_bootstrap.Label(scrollable_frame, text="Active Directory Permissions", 
                           font=("Arial", 12, "bold")).grid(row=row, column=0, columnspan=2, 
                                                            sticky="w", pady=(20, 10))
        row += 1
        
        self.permissions_text = tk.Text(scrollable_frame, height=6, width=50, state="disabled")
        self.permissions_text.grid(row=row, column=0, columnspan=2, sticky="w", pady=2)
        row += 1
        
        # Buttons
        button_frame = ttk_bootstrap.Frame(scrollable_frame)
        button_frame.grid(row=row, column=0, columnspan=2, pady=20)
        
        ttk_bootstrap.Button(button_frame, text="Save User", 
                            bootstyle=SUCCESS, command=self.save_user).pack(side=LEFT, padx=5)
        ttk_bootstrap.Button(button_frame, text="Update User", 
                            bootstyle=WARNING, command=self.update_user).pack(side=LEFT, padx=5)
        ttk_bootstrap.Button(button_frame, text="Clear Form", 
                            bootstyle=SECONDARY, command=self.clear_form).pack(side=LEFT, padx=5)
        ttk_bootstrap.Button(button_frame, text="Generate Files", 
                            bootstyle=INFO, command=self.generate_files).pack(side=LEFT, padx=5)
        
        # Add current user ID variable for editing
        self.current_user_id = None
        
        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
    def create_checklist_tab(self, notebook):
        """Create the setup checklist tab"""
        checklist_frame = ttk_bootstrap.Frame(notebook, padding="10")
        notebook.add(checklist_frame, text="Setup Checklist")
        
        # User selection section
        user_selection_frame = ttk_bootstrap.LabelFrame(checklist_frame, text="Select User", padding="10")
        user_selection_frame.pack(fill=X, pady=(0, 10))
        
        # User dropdown
        ttk_bootstrap.Label(user_selection_frame, text="Select User:").pack(side=LEFT, padx=(0, 10))
        self.selected_user_var = tk.StringVar()
        self.user_combo = ttk_bootstrap.Combobox(user_selection_frame, textvariable=self.selected_user_var, 
                                                width=40, state="readonly")
        self.user_combo.pack(side=LEFT, padx=(0, 10))
        self.user_combo.bind('<<ComboboxSelected>>', self.load_user_checklist)
        
        ttk_bootstrap.Button(user_selection_frame, text="Refresh Users", 
                            bootstyle=PRIMARY, command=self.refresh_user_dropdown).pack(side=LEFT, padx=10)
        
        # Checklist section
        checklist_content_frame = ttk_bootstrap.LabelFrame(checklist_frame, text="MBS User Setup Checklist", padding="10")
        checklist_content_frame.pack(fill=BOTH, expand=True, pady=(10, 0))
        
        # Create scrollable frame for checklist
        canvas = tk.Canvas(checklist_content_frame)
        scrollbar = ttk_bootstrap.Scrollbar(checklist_content_frame, orient="vertical", command=canvas.yview)
        self.checklist_scrollable_frame = ttk_bootstrap.Frame(canvas)
        
        self.checklist_scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=self.checklist_scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Enable mouse wheel scrolling for checklist
        def _on_mousewheel_checklist(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def _bind_to_mousewheel_checklist(event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel_checklist)
        
        def _unbind_from_mousewheel_checklist(event):
            canvas.unbind_all("<MouseWheel>")
        
        canvas.bind('<Enter>', _bind_to_mousewheel_checklist)
        canvas.bind('<Leave>', _unbind_from_mousewheel_checklist)
        
        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Initialize empty checklist
        self.checklist_vars = {}
        self.current_checklist_user_id = None
        
        # Initial load
        self.refresh_user_dropdown()
        self.show_no_user_selected()
    
    def create_user_list_tab(self, notebook):
        """Create the user list tab"""
        list_frame = ttk_bootstrap.Frame(notebook, padding="10")
        notebook.add(list_frame, text="User List")
        
        # Create treeview for user list
        columns = ("ID", "Name", "Username", "Email", "Company", "Department", "Status")
        self.user_tree = ttk_bootstrap.Treeview(list_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            self.user_tree.heading(col, text=col, anchor="w")
            self.user_tree.column(col, width=100, anchor="w")
        
        # Configure alternating row colors for better separation
        self.user_tree.tag_configure('oddrow', background='#f0f0f0', foreground='black')
        self.user_tree.tag_configure('evenrow', background='white', foreground='black')
        
        # Bind double-click event to open user in read-only mode
        self.user_tree.bind("<Double-1>", self.view_user_readonly)
        
        # Scrollbars for treeview
        v_scrollbar = ttk_bootstrap.Scrollbar(list_frame, orient="vertical", command=self.user_tree.yview)
        h_scrollbar = ttk_bootstrap.Scrollbar(list_frame, orient="horizontal", command=self.user_tree.xview)
        self.user_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack treeview and scrollbars
        self.user_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        # Configure grid weights
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)
        
        # Buttons
        button_frame = ttk_bootstrap.Frame(list_frame)
        button_frame.grid(row=2, column=0, columnspan=2, pady=10)
        
        ttk_bootstrap.Button(button_frame, text="Refresh List", 
                            bootstyle=PRIMARY, command=self.refresh_user_list).pack(side=LEFT, padx=5)
        ttk_bootstrap.Button(button_frame, text="Edit Selected", 
                            bootstyle=INFO, command=self.edit_selected_user).pack(side=LEFT, padx=5)
        ttk_bootstrap.Button(button_frame, text="Delete Selected", 
                            bootstyle=DANGER, command=self.delete_selected_user).pack(side=LEFT, padx=5)
        
        # Load initial data
        self.refresh_user_list()
    
    def create_files_tab(self, notebook):
        """Create the file generation tab"""
        files_frame = ttk_bootstrap.Frame(notebook, padding="10")
        notebook.add(files_frame, text="File Generation")
        
        ttk_bootstrap.Label(files_frame, text="File Generation Tools", 
                           font=("Arial", 14, "bold")).pack(pady=(0, 20))
        
        # INI File Generation
        ini_frame = ttk_bootstrap.LabelFrame(files_frame, text="INI File Generation", padding="10")
        ini_frame.pack(fill=X, pady=10)
        
        ttk_bootstrap.Label(ini_frame, text="Generate configuration files for selected users").pack(anchor="w")
        ttk_bootstrap.Button(ini_frame, text="Generate INI Files", 
                            bootstyle=INFO, command=self.generate_ini_files).pack(pady=5)
        
        # PDF Generation
        pdf_frame = ttk_bootstrap.LabelFrame(files_frame, text="PDF Document Generation", padding="10")
        pdf_frame.pack(fill=X, pady=10)
        
        ttk_bootstrap.Label(pdf_frame, text="Generate user setup documents").pack(anchor="w")
        
        if REPORTLAB_AVAILABLE:
            ttk_bootstrap.Button(pdf_frame, text="Generate PDF Documents", 
                                bootstyle=INFO, command=self.generate_pdf_documents).pack(pady=5)
        else:
            ttk_bootstrap.Button(pdf_frame, text="Generate Text Documents", 
                                bootstyle=INFO, command=self.generate_text_documents).pack(pady=5)
            ttk_bootstrap.Label(pdf_frame, text="(PDF generation disabled - ReportLab not installed)", 
                               font=("Arial", 8), foreground="orange").pack()
    
    def generate_username(self, *args):
        """Auto-generate username from first and last name"""
        first = self.form_vars['firstName'].get().strip()
        last = self.form_vars['lastName'].get().strip()
        if first and last:
            username = f"{first.lower()}.{last.lower()}"
            self.form_vars['userName'].set(username)
    
    def update_permissions(self, event):
        """Update permissions display based on selected department"""
        dept = self.form_vars['department'].get()
        if dept in self.dept_permissions:
            permissions = self.dept_permissions[dept]
            self.permissions_text.config(state="normal")
            self.permissions_text.delete(1.0, tk.END)
            self.permissions_text.insert(1.0, "\n".join(permissions))
            self.permissions_text.config(state="disabled")
    
    def save_user(self):
        """Save user data to database"""
        try:
            # Validate required fields
            required_fields = ['firstName', 'lastName', 'computerName', 'password']
            for field in required_fields:
                if not self.form_vars[field].get().strip():
                    messagebox.showerror("Error", f"{field.replace('_', ' ').title()} is required!")
                    return
            
            # Check if username already exists (only if not editing current user)
            username = self.form_vars['userName'].get()
            if self.current_user_id is None:  # New user
                self.cursor.execute("SELECT id FROM users WHERE userName = ?", (username,))
                if self.cursor.fetchone():
                    messagebox.showerror("Error", f"Username '{username}' already exists!")
                    return
            else:  # Editing existing user - check if username exists for other users
                self.cursor.execute("SELECT id FROM users WHERE userName = ? AND id != ?", (username, self.current_user_id))
                if self.cursor.fetchone():
                    messagebox.showerror("Error", f"Username '{username}' already exists!")
                    return
            
            # Insert user data
            user_data = {
                'firstName': self.form_vars['firstName'].get(),
                'lastName': self.form_vars['lastName'].get(),
                'userName': self.form_vars['userName'].get(),
                'emailAddress': self.form_vars['emailAddress'].get(),
                'phoneNumber': self.form_vars['phoneNumber'].get(),
                'computerName': self.form_vars['computerName'].get(),
                'company': self.form_vars['company'].get(),
                'department': self.form_vars['department'].get(),
                'jobTitle': self.form_vars['jobTitle'].get(),
                'status': self.form_vars['status'].get(),
                'password': self.form_vars['password'].get(),
                'userCity': self.form_vars['userCity'].get(),
                'userState': self.form_vars['userState'].get(),
                'created_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            self.cursor.execute('''
                INSERT INTO users (firstName, lastName, userName, emailAddress, phoneNumber, 
                                 computerName, company, department, jobTitle, status, password, 
                                 userCity, userState, created_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', tuple(user_data.values()))
            
            self.conn.commit()
            messagebox.showinfo("Success", "User saved successfully!")
            self.refresh_user_list()
            self.refresh_user_dropdown()  # Refresh checklist dropdown
            
            # Create default checklist for new user
            self.create_default_checklist(self.cursor.lastrowid)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save user: {str(e)}")
    
    def update_user(self):
        """Update existing user data in database"""
        if self.current_user_id is None:
            messagebox.showwarning("Warning", "No user selected for editing. Use 'Save User' for new users.")
            return
        
        try:
            # Validate required fields
            required_fields = ['firstName', 'lastName', 'computerName', 'password']
            for field in required_fields:
                if not self.form_vars[field].get().strip():
                    messagebox.showerror("Error", f"{field.replace('_', ' ').title()} is required!")
                    return
            
            # Check if username already exists for other users
            username = self.form_vars['userName'].get()
            self.cursor.execute("SELECT id FROM users WHERE userName = ? AND id != ?", (username, self.current_user_id))
            if self.cursor.fetchone():
                messagebox.showerror("Error", f"Username '{username}' already exists!")
                return
            
            # Update user data
            user_data = (
                self.form_vars['firstName'].get(),
                self.form_vars['lastName'].get(),
                self.form_vars['userName'].get(),
                self.form_vars['emailAddress'].get(),
                self.form_vars['phoneNumber'].get(),
                self.form_vars['computerName'].get(),
                self.form_vars['company'].get(),
                self.form_vars['department'].get(),
                self.form_vars['jobTitle'].get(),
                self.form_vars['status'].get(),
                self.form_vars['password'].get(),
                self.form_vars['userCity'].get(),
                self.form_vars['userState'].get(),
                self.current_user_id
            )
            
            self.cursor.execute('''
                UPDATE users SET firstName=?, lastName=?, userName=?, emailAddress=?, phoneNumber=?, 
                               computerName=?, company=?, department=?, jobTitle=?, status=?, password=?, 
                               userCity=?, userState=?
                WHERE id=?
            ''', user_data)
            
            self.conn.commit()
            messagebox.showinfo("Success", "User updated successfully!")
            self.refresh_user_list()
            self.refresh_user_dropdown()  # Refresh checklist dropdown
            self.clear_form()  # Clear form after successful update
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update user: {str(e)}")
    
    def edit_selected_user(self):
        """Load selected user data into form for editing"""
        selection = self.user_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a user to edit.")
            return
        
        try:
            item = self.user_tree.item(selection[0])
            user_id = item['values'][0]
            
            # Fetch user data from database
            self.cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            user_data = self.cursor.fetchone()
            
            if user_data:
                # Set current user ID for editing mode
                self.current_user_id = user_id
                
                # Populate form fields
                self.form_vars['firstName'].set(user_data[1] or "")
                self.form_vars['lastName'].set(user_data[2] or "")
                self.form_vars['userName'].set(user_data[3] or "")
                self.form_vars['emailAddress'].set(user_data[4] or "")
                self.form_vars['phoneNumber'].set(user_data[5] or "")
                self.form_vars['computerName'].set(user_data[6] or "")
                self.form_vars['company'].set(user_data[7] or "")
                self.form_vars['department'].set(user_data[8] or "")
                self.form_vars['jobTitle'].set(user_data[9] or "")
                self.form_vars['status'].set(user_data[10] or "")
                self.form_vars['password'].set(user_data[11] or "")
                self.form_vars['userCity'].set(user_data[12] or "")
                self.form_vars['userState'].set(user_data[13] or "")
                
                # Update permissions display if department is selected
                if user_data[8]:
                    self.update_permissions(None)
                
                # Switch to User Entry tab
                self.root.nametowidget(self.root.winfo_children()[0].winfo_children()[0]).select(0)
                
                messagebox.showinfo("Edit Mode", f"Loaded user '{user_data[3]}' for editing.\nUse 'Update User' button to save changes.")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load user for editing: {str(e)}")
    
    def view_user_readonly(self, event):
        """Open selected user in read-only mode (double-click handler)"""
        selection = self.user_tree.selection()
        if not selection:
            return
        
        try:
            item = self.user_tree.item(selection[0])
            user_id = item['values'][0]
            
            # Fetch user data from database
            self.cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            user_data = self.cursor.fetchone()
            
            if user_data:
                self.create_readonly_window(user_data)
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load user details: {str(e)}")
    
    def create_readonly_window(self, user_data):
        """Create a read-only window to display user details"""
        # Create new window
        readonly_window = ttk_bootstrap.Toplevel(self.root)
        readonly_window.title(f"User Details - {user_data[3]}")  # username in title
        readonly_window.geometry("600x700")
        readonly_window.transient(self.root)
        readonly_window.grab_set()
        
        # Create main frame for the window
        main_outer_frame = ttk_bootstrap.Frame(readonly_window)
        main_outer_frame.pack(fill=BOTH, expand=True)
        
        # Create canvas and scrollbar for scrolling
        canvas = tk.Canvas(main_outer_frame)
        scrollbar = ttk_bootstrap.Scrollbar(main_outer_frame, orient="vertical", command=canvas.yview)
        main_frame = ttk_bootstrap.Frame(canvas, padding="20")
        
        main_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=main_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Enable mouse wheel scrolling for readonly window
        def _on_mousewheel_readonly(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def _bind_to_mousewheel_readonly(event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel_readonly)
        
        def _unbind_from_mousewheel_readonly(event):
            canvas.unbind_all("<MouseWheel>")
        
        canvas.bind('<Enter>', _bind_to_mousewheel_readonly)
        canvas.bind('<Leave>', _unbind_from_mousewheel_readonly)
        
        # Clean up mouse wheel binding when window closes
        def on_window_close():
            canvas.unbind_all("<MouseWheel>")
            readonly_window.destroy()
        
        readonly_window.protocol("WM_DELETE_WINDOW", on_window_close)
        
        # Title
        title_label = ttk_bootstrap.Label(main_frame, text=f"User Details: {user_data[1]} {user_data[2]}", 
                                         font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # Create sections
        sections = [
            ("Personal Information", [
                ("First Name", user_data[1] or ""),
                ("Last Name", user_data[2] or ""),
                ("Username", user_data[3] or ""),
                ("Email Address", user_data[4] or ""),
                ("Phone Number", user_data[5] or "")
            ]),
            ("Work Information", [
                ("Computer Name", user_data[6] or ""),
                ("Company", user_data[7] or ""),
                ("Department", user_data[8] or ""),
                ("Job Title", user_data[9] or ""),
                ("Status", user_data[10] or "")
            ]),
            ("Location Information", [
                ("City", user_data[12] or ""),
                ("State", user_data[13] or "")
            ]),
            ("System Information", [
                ("Created Date", user_data[14] or ""),
                ("User ID", str(user_data[0]))
            ])
        ]
        
        # Create sections with labels
        for section_title, fields in sections:
            # Section header
            section_frame = ttk_bootstrap.LabelFrame(main_frame, text=section_title, padding="15")
            section_frame.pack(fill=X, pady=(10, 0))
            
            # Fields in section
            for i, (label, value) in enumerate(fields):
                field_frame = ttk_bootstrap.Frame(section_frame)
                field_frame.pack(fill=X, pady=2)
                
                # Label
                ttk_bootstrap.Label(field_frame, text=f"{label}:", 
                                   font=("Arial", 10, "bold"), width=15).pack(side=LEFT, anchor="w")
                
                # Value
                ttk_bootstrap.Label(field_frame, text=value, 
                                   font=("Arial", 10)).pack(side=LEFT, anchor="w", padx=(10, 0))
        
        # Active Directory Permissions section
        if user_data[8]:  # if department exists
            permissions_frame = ttk_bootstrap.LabelFrame(main_frame, text="Active Directory Permissions", padding="15")
            permissions_frame.pack(fill=X, pady=(10, 0))
            
            dept_permissions = self.get_permissions_text(user_data[8])
            permissions_label = ttk_bootstrap.Label(permissions_frame, text=dept_permissions,
                                                   font=("Arial", 10), wraplength=500)
            permissions_label.pack(anchor="w")
        
        # Button frame
        button_frame = ttk_bootstrap.Frame(main_frame)
        button_frame.pack(fill=X, pady=(20, 0))
        
        # Buttons
        ttk_bootstrap.Button(button_frame, text="Edit User", bootstyle=INFO, 
                            command=lambda: self.edit_from_readonly(user_data[0], readonly_window)).pack(side=LEFT, padx=5)
        ttk_bootstrap.Button(button_frame, text="Generate Files", bootstyle=SUCCESS,
                            command=lambda: self.generate_files_for_user(user_data)).pack(side=LEFT, padx=5)
        ttk_bootstrap.Button(button_frame, text="Close", bootstyle=SECONDARY,
                            command=on_window_close).pack(side=RIGHT, padx=5)
        
        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Center the window
        readonly_window.update_idletasks()
        x = (readonly_window.winfo_screenwidth() // 2) - (readonly_window.winfo_width() // 2)
        y = (readonly_window.winfo_screenheight() // 2) - (readonly_window.winfo_height() // 2)
        readonly_window.geometry(f"+{x}+{y}")
    
    def edit_from_readonly(self, user_id, readonly_window):
        """Edit user from read-only window"""
        readonly_window.destroy()
        
        # Find and select the user in the tree
        for item in self.user_tree.get_children():
            if self.user_tree.item(item)['values'][0] == user_id:
                self.user_tree.selection_set(item)
                break
        
        # Call edit function
        self.edit_selected_user()
    
    def generate_files_for_user(self, user_data):
        """Generate files for a specific user from read-only view"""
        try:
            user_dict = {
                'firstName': user_data[1],
                'lastName': user_data[2],
                'userName': user_data[3],
                'emailAddress': user_data[4],
                'phoneNumber': user_data[5],
                'computerName': user_data[6],
                'company': user_data[7],
                'department': user_data[8],
                'jobTitle': user_data[9],
                'status': user_data[10],
                'userCity': user_data[12],
                'userState': user_data[13],
                'created_date': user_data[14]
            }
            
            # Generate INI file
            self.create_ini_file(user_dict, from_db=True)
            
            # Generate PDF or text document
            if REPORTLAB_AVAILABLE:
                self.create_pdf_document(user_dict, from_db=True)
            else:
                self.create_text_document(user_dict, from_db=True)
            
            messagebox.showinfo("Success", f"Files generated successfully for user '{user_data[3]}'!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate files: {str(e)}")
    
    def create_default_checklist(self, user_id):
        """Create default checklist items for a new user"""
        try:
            for item in self.default_checklist_items:
                self.cursor.execute('''
                    INSERT INTO user_checklist (user_id, checklist_item, completed)
                    VALUES (?, ?, 0)
                ''', (user_id, item))
            self.conn.commit()
        except Exception as e:
            print(f"Error creating default checklist: {e}")
    
    def refresh_user_dropdown(self):
        """Refresh the user dropdown in checklist tab"""
        try:
            self.cursor.execute("SELECT id, firstName, lastName, userName FROM users ORDER BY firstName, lastName")
            users = self.cursor.fetchall()
            
            user_list = [f"{user[1]} {user[2]} ({user[3]})" for user in users]
            self.user_combo['values'] = user_list
            
            # Store user data for reference
            self.user_dropdown_data = {f"{user[1]} {user[2]} ({user[3]})": user[0] for user in users}
            
        except Exception as e:
            print(f"Error refreshing user dropdown: {e}")
    
    def load_user_checklist(self, event=None):
        """Load checklist for selected user"""
        selected_user = self.selected_user_var.get()
        if not selected_user or selected_user not in self.user_dropdown_data:
            self.show_no_user_selected()
            return
        
        user_id = self.user_dropdown_data[selected_user]
        self.current_checklist_user_id = user_id
        
        try:
            # Get user's checklist items
            self.cursor.execute('''
                SELECT id, checklist_item, completed, completed_date, notes
                FROM user_checklist 
                WHERE user_id = ? 
                ORDER BY id
            ''', (user_id,))
            
            checklist_data = self.cursor.fetchall()
            
            # If no checklist exists, create default one
            if not checklist_data:
                self.create_default_checklist(user_id)
                self.load_user_checklist()  # Reload after creating
                return
            
            # Clear existing checklist display
            for widget in self.checklist_scrollable_frame.winfo_children():
                widget.destroy()
            
            self.checklist_vars = {}
            
            # Create checklist items
            for i, (item_id, item_text, completed, completed_date, notes) in enumerate(checklist_data):
                item_frame = ttk_bootstrap.Frame(self.checklist_scrollable_frame)
                item_frame.pack(fill=X, pady=2, padx=5)
                
                # Checkbox
                self.checklist_vars[item_id] = tk.BooleanVar(value=bool(completed))
                checkbox = ttk_bootstrap.Checkbutton(
                    item_frame, 
                    text=item_text,
                    variable=self.checklist_vars[item_id],
                    bootstyle=SUCCESS,
                    command=lambda iid=item_id: self.update_checklist_item(iid)
                )
                checkbox.pack(side=LEFT, anchor="w")
                
                # Show completion date if completed
                if completed and completed_date:
                    date_label = ttk_bootstrap.Label(
                        item_frame, 
                        text=f"(Completed: {completed_date})",
                        font=("Arial", 8),
                        foreground="green"
                    )
                    date_label.pack(side=RIGHT, anchor="e")
            
            # Add progress summary
            self.show_checklist_progress(checklist_data)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load user checklist: {str(e)}")
    
    def show_no_user_selected(self):
        """Show message when no user is selected"""
        # Clear existing checklist display
        for widget in self.checklist_scrollable_frame.winfo_children():
            widget.destroy()
        
        ttk_bootstrap.Label(
            self.checklist_scrollable_frame,
            text="Please select a user to view their setup checklist",
            font=("Arial", 12),
            foreground="gray"
        ).pack(pady=50)
    
    def show_checklist_progress(self, checklist_data):
        """Show progress summary at the top of checklist"""
        completed_count = sum(1 for item in checklist_data if item[2])  # item[2] is completed status
        total_count = len(checklist_data)
        progress_percentage = (completed_count / total_count * 100) if total_count > 0 else 0
        
        # Progress frame at top
        progress_frame = ttk_bootstrap.Frame(self.checklist_scrollable_frame)
        progress_frame.pack(fill=X, pady=(0, 15), padx=5)
        
        # Progress text
        progress_text = f"Progress: {completed_count}/{total_count} ({progress_percentage:.1f}%)"
        ttk_bootstrap.Label(
            progress_frame,
            text=progress_text,
            font=("Arial", 12, "bold"),
            foreground="navy"
        ).pack(side=LEFT)
        
        # Save progress button
        ttk_bootstrap.Button(
            progress_frame,
            text="Reset Checklist",
            bootstyle=WARNING,
            command=self.reset_user_checklist
        ).pack(side=RIGHT)
        
        # Separator
        ttk_bootstrap.Separator(self.checklist_scrollable_frame, orient='horizontal').pack(fill=X, pady=(0, 10))
    
    def update_checklist_item(self, item_id):
        """Update checklist item completion status"""
        try:
            completed = self.checklist_vars[item_id].get()
            completed_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S') if completed else None
            
            self.cursor.execute('''
                UPDATE user_checklist 
                SET completed = ?, completed_date = ?
                WHERE id = ?
            ''', (completed, completed_date, item_id))
            
            self.conn.commit()
            
            # Reload checklist to show updated progress
            self.load_user_checklist()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update checklist item: {str(e)}")
    
    def reset_user_checklist(self):
        """Reset all checklist items for current user"""
        if not self.current_checklist_user_id:
            return
        
        if messagebox.askyesno("Confirm Reset", "Are you sure you want to reset all checklist items for this user?"):
            try:
                self.cursor.execute('''
                    UPDATE user_checklist 
                    SET completed = 0, completed_date = NULL, notes = NULL
                    WHERE user_id = ?
                ''', (self.current_checklist_user_id,))
                
                self.conn.commit()
                messagebox.showinfo("Success", "Checklist reset successfully!")
                
                # Reload checklist
                self.load_user_checklist()
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to reset checklist: {str(e)}")
    
    def clear_form(self):
        """Clear all form fields and reset editing mode"""
        for var in self.form_vars.values():
            var.set("")
        self.permissions_text.config(state="normal")
        self.permissions_text.delete(1.0, tk.END)
        self.permissions_text.config(state="disabled")
        
        # Reset editing mode
        self.current_user_id = None
    
    def refresh_user_list(self):
        """Refresh the user list in the treeview"""
        # Clear existing items
        for item in self.user_tree.get_children():
            self.user_tree.delete(item)
        
        # Fetch and display users
        self.cursor.execute('''
            SELECT id, firstName, lastName, userName, emailAddress, company, department, status
            FROM users ORDER BY created_date DESC
        ''')
        
        for i, row in enumerate(self.cursor.fetchall()):
            name = f"{row[1]} {row[2]}"
            # Apply alternating row colors
            tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            self.user_tree.insert("", "end", values=(row[0], name, row[3], row[4], row[5], row[6], row[7]), tags=(tag,))
    
    def delete_selected_user(self):
        """Delete selected user from database"""
        selection = self.user_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a user to delete.")
            return
        
        if messagebox.askyesno("Confirm", "Are you sure you want to delete this user?"):
            item = self.user_tree.item(selection[0])
            user_id = item['values'][0]
            
            self.cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
            self.conn.commit()
            
            messagebox.showinfo("Success", "User deleted successfully!")
            self.refresh_user_list()
            self.refresh_user_dropdown()  # Refresh checklist dropdown
    
    def generate_files(self):
        """Generate both INI and PDF/Text files for current form data"""
        if not self.form_vars['userName'].get():
            messagebox.showwarning("Warning", "Please fill in user information first.")
            return
        
        self.generate_ini_files()
        if REPORTLAB_AVAILABLE:
            self.generate_pdf_documents()
        else:
            self.generate_text_documents()
    
    def generate_text_documents(self):
        """Generate text documents as alternative to PDF"""
        try:
            if self.form_vars['userName'].get():  # Generate for current form
                self.create_text_document(self.form_vars)
            else:  # Generate for all users
                self.cursor.execute("SELECT * FROM users")
                users = self.cursor.fetchall()
                
                for user in users:
                    user_dict = {
                        'firstName': user[1],
                        'lastName': user[2],
                        'userName': user[3],
                        'emailAddress': user[4],
                        'phoneNumber': user[5],
                        'computerName': user[6],
                        'company': user[7],
                        'department': user[8],
                        'jobTitle': user[9],
                        'status': user[10],
                        'userCity': user[12],
                        'userState': user[13],
                        'created_date': user[14]
                    }
                    self.create_text_document(user_dict, from_db=True)
            
            messagebox.showinfo("Success", "Text documents generated successfully!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate text documents: {str(e)}")
    
    def generate_ini_files(self):
        """Generate INI configuration files"""
        try:
            # Create ini_files directory if it doesn't exist
            os.makedirs("ini_files", exist_ok=True)
            
            if self.form_vars['userName'].get():  # Generate for current form
                self.create_ini_file(self.form_vars)
            else:  # Generate for all users
                self.cursor.execute("SELECT * FROM users")
                users = self.cursor.fetchall()
                
                for user in users:
                    user_dict = {
                        'userName': user[3],
                        'company': user[7],
                        'department': user[8],
                        'jobTitle': user[9],
                        'status': user[10],
                        'created_date': user[14]
                    }
                    self.create_ini_file(user_dict, from_db=True)
            
            messagebox.showinfo("Success", "INI files generated successfully!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate INI files: {str(e)}")
    
    def create_ini_file(self, user_data, from_db=False):
        """Create an INI file for a specific user"""
        if from_db:
            company_name = user_data['company']
            user_name = user_data['userName']
            department = user_data['department']
            job_title = user_data['jobTitle']
            status = user_data['status']
            created_date = user_data['created_date']
        else:
            company_name = user_data['company'].get()
            user_name = user_data['userName'].get()
            department = user_data['department'].get()
            job_title = user_data['jobTitle'].get()
            status = user_data['status'].get()
            created_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Create company code from company name
        company_code = company_name.replace(" ", "_").upper()
        
        # Fill template
        ini_content = self.ini_template.format(
            company_name=company_name,
            user_name=user_name,
            department=department,
            job_title=job_title,
            status=status,
            created_date=created_date,
            company_code=company_code
        )
        
        # Save to file
        filename = f"ini_files/{user_name}_{company_code}.ini"
        with open(filename, 'w') as f:
            f.write(ini_content)
    
    def generate_pdf_documents(self):
        """Generate PDF documents for users"""
        if not REPORTLAB_AVAILABLE:
            messagebox.showerror("Error", "ReportLab is not installed. PDF generation is disabled.\n\nTo enable PDF generation, install reportlab:\npip install reportlab")
            return
            
        try:
            # Create pdf_files directory if it doesn't exist
            os.makedirs("pdf_files", exist_ok=True)
            
            if self.form_vars['userName'].get():  # Generate for current form
                self.create_pdf_document(self.form_vars)
            else:  # Generate for all users
                self.cursor.execute("SELECT * FROM users")
                users = self.cursor.fetchall()
                
                for user in users:
                    user_dict = {
                        'firstName': user[1],
                        'lastName': user[2],
                        'userName': user[3],
                        'emailAddress': user[4],
                        'phoneNumber': user[5],
                        'computerName': user[6],
                        'company': user[7],
                        'department': user[8],
                        'jobTitle': user[9],
                        'status': user[10],
                        'userCity': user[12],
                        'userState': user[13],
                        'created_date': user[14]
                    }
                    self.create_pdf_document(user_dict, from_db=True)
            
            messagebox.showinfo("Success", "PDF documents generated successfully!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate PDF documents: {str(e)}")
    
    def create_pdf_document(self, user_data, from_db=False):
        """Create a PDF document for a specific user"""
        if not REPORTLAB_AVAILABLE:
            return
            
        if from_db:
            first_name = user_data['firstName']
            last_name = user_data['lastName']
            user_name = user_data['userName']
            email = user_data['emailAddress']
            phone = user_data['phoneNumber']
            computer = user_data['computerName']
            company = user_data['company']
            department = user_data['department']
            job_title = user_data['jobTitle']
            status = user_data['status']
            city = user_data['userCity']
            state = user_data['userState']
            created = user_data['created_date']
        else:
            first_name = user_data['firstName'].get()
            last_name = user_data['lastName'].get()
            user_name = user_data['userName'].get()
            email = user_data['emailAddress'].get()
            phone = user_data['phoneNumber'].get()
            computer = user_data['computerName'].get()
            company = user_data['company'].get()
            department = user_data['department'].get()
            job_title = user_data['jobTitle'].get()
            status = user_data['status'].get()
            city = user_data['userCity'].get()
            state = user_data['userState'].get()
            created = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        filename = f"pdf_files/{user_name}_setup_document.pdf"
        
        # Create PDF
        doc = SimpleDocTemplate(filename, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title = Paragraph("MBS User Setup Document", styles['Title'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # User Information
        content = f"""
        <b>User Information</b><br/>
        Name: {first_name} {last_name}<br/>
        Username: {user_name}<br/>
        Email: {email}<br/>
        Phone: {phone}<br/>
        Computer: {computer}<br/>
        <br/>
        <b>Work Information</b><br/>
        Company: {company}<br/>
        Department: {department}<br/>
        Job Title: {job_title}<br/>
        Status: {status}<br/>
        <br/>
        <b>Location</b><br/>
        City: {city}<br/>
        State: {state}<br/>
        <br/>
        <b>Setup Details</b><br/>
        Created Date: {created}<br/>
        Setup Status: In Progress<br/>
        <br/>
        <b>Active Directory Permissions</b><br/>
        Department Permissions: {self.get_permissions_text(department)}<br/>
        <br/>
        <b>Setup Checklist</b><br/>
        □ Verify user information is complete<br/>
        □ Check if username is available in Active Directory<br/>
        □ Create user account in Active Directory<br/>
        □ Add user to appropriate security groups<br/>
        □ Create MBS database user account<br/>
        □ Generate user configuration files<br/>
        □ Set up user's workstation<br/>
        □ Install MBS software on user's computer<br/>
        □ Configure MBS connection settings<br/>
        □ Test user login and permissions<br/>
        □ Provide user training materials<br/>
        □ Send welcome email with login instructions<br/>
        """
        
        content_paragraph = Paragraph(content, styles['Normal'])
        story.append(content_paragraph)
        
        # Build PDF
        doc.build(story)
    
    def create_text_document(self, user_data, from_db=False):
        """Create a text document as alternative to PDF"""
        if from_db:
            first_name = user_data['firstName']
            last_name = user_data['lastName']
            user_name = user_data['userName']
            email = user_data['emailAddress']
            phone = user_data['phoneNumber']
            computer = user_data['computerName']
            company = user_data['company']
            department = user_data['department']
            job_title = user_data['jobTitle']
            status = user_data['status']
            city = user_data['userCity']
            state = user_data['userState']
            created = user_data['created_date']
        else:
            first_name = user_data['firstName'].get()
            last_name = user_data['lastName'].get()
            user_name = user_data['userName'].get()
            email = user_data['emailAddress'].get()
            phone = user_data['phoneNumber'].get()
            computer = user_data['computerName'].get()
            company = user_data['company'].get()
            department = user_data['department'].get()
            job_title = user_data['jobTitle'].get()
            status = user_data['status'].get()
            city = user_data['userCity'].get()
            state = user_data['userState'].get()
            created = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Create text_files directory if it doesn't exist
        os.makedirs("text_files", exist_ok=True)
        
        filename = f"text_files/{user_name}_setup_document.txt"
        
        content = f"""
MBS USER SETUP DOCUMENT
{'='*50}

USER INFORMATION
{'-'*20}
Name: {first_name} {last_name}
Username: {user_name}
Email: {email}
Phone: {phone}
Computer: {computer}

WORK INFORMATION
{'-'*20}
Company: {company}
Department: {department}
Job Title: {job_title}
Status: {status}

LOCATION
{'-'*20}
City: {city}
State: {state}

SETUP DETAILS
{'-'*20}
Created Date: {created}
Setup Status: In Progress

ACTIVE DIRECTORY PERMISSIONS
{'-'*20}
Department Permissions: {self.get_permissions_text(department)}

SETUP CHECKLIST
{'-'*20}
□ Verify user information is complete
□ Check if username is available in Active Directory
□ Create user account in Active Directory
□ Add user to appropriate security groups
□ Create MBS database user account
□ Generate user configuration files
□ Set up user's workstation
□ Install MBS software on user's computer
□ Configure MBS connection settings
□ Test user login and permissions
□ Provide user training materials
□ Send welcome email with login instructions

{'='*50}
Document generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        
        with open(filename, 'w') as f:
            f.write(content.strip())
    
    def get_permissions_text(self, department):
        """Get permissions text for a department"""
        if department in self.dept_permissions:
            return ", ".join(self.dept_permissions[department])
        return "No specific permissions defined"
    
    def run(self):
        """Run the application"""
        self.root.mainloop()
        
    def __del__(self):
        """Close database connection when object is destroyed"""
        if hasattr(self, 'conn'):
            self.conn.close()

# Additional utility functions and classes can be added here

class DatabaseManager:
    """Utility class for database operations"""
    
    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
    
    def backup_database(self, backup_path):
        """Create a backup of the database"""
        try:
            backup_conn = sqlite3.connect(backup_path)
            self.conn.backup(backup_conn)
            backup_conn.close()
            return True
        except Exception as e:
            print(f"Backup failed: {e}")
            return False
    
    def export_to_csv(self, output_file):
        """Export user data to CSV"""
        import csv
        
        self.cursor.execute("SELECT * FROM users")
        users = self.cursor.fetchall()
        
        # Get column names
        self.cursor.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in self.cursor.fetchall()]
        
        with open(output_file, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(columns)
            writer.writerows(users)

class ConfigManager:
    """Utility class for managing application configuration"""
    
    def __init__(self, config_file='app_config.json'):
        self.config_file = config_file
        self.config = self.load_config()
    
    def load_config(self):
        """Load configuration from file"""
        default_config = {
            "companies": ["Company A", "Company B", "Company C"],
            "departments": ["IT", "HR", "Finance", "Engineering", "Sales"],
            "job_titles": ["Manager", "Developer", "Analyst", "Specialist", "Director"],
            "statuses": ["Active", "Inactive", "Pending", "Suspended"],
            "dept_permissions": {
                "IT": ["Domain Admins", "IT Support", "Server Access", "Network Admin"],
                "HR": ["HR Staff", "Employee Records", "Payroll Access"],
                "Finance": ["Finance Team", "Accounting Access", "Budget Management"],
                "Engineering": ["Engineering Team", "CAD Access", "Project Management"],
                "Sales": ["Sales Team", "CRM Access", "Customer Data"]
            }
        }
        
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
                # Merge with defaults to ensure all keys exist
                for key, value in default_config.items():
                    if key not in config:
                        config[key] = value
                return config
        except FileNotFoundError:
            self.save_config(default_config)
            return default_config
    
    def save_config(self, config=None):
        """Save configuration to file"""
        if config is None:
            config = self.config
        
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
    
    def update_config(self, key, value):
        """Update a configuration value"""
        self.config[key] = value
        self.save_config()

# Main execution
if __name__ == "__main__":
    try:
        # Create and run the application
        app = MBSUserSetupApp()
        app.run()
    except Exception as e:
        print(f"Application error: {e}")
        messagebox.showerror("Critical Error", f"Application failed to start: {str(e)}")

# Requirements:
# pip install ttkbootstrap
# pip install reportlab  (optional - for PDF generation)
#
# If reportlab is not installed, the application will still work
# but will generate text documents instead of PDFs